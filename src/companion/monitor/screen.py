"""Monitor screen — real-time filesystem and Claude activity monitoring (Argus)."""

from __future__ import annotations

import time
import concurrent.futures
from pathlib import Path
from typing import Optional

from rich.style import Style
from rich.text import Text
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.app import ComposeResult
from textual.widgets import Tree

from ..constants import (
    ACTIVITY_MAX_LINES,
    CLAUDE_DISPLAY_SECONDS,
    COALESCE_WINDOW,
    GHOST_DURATION,
    MAINTENANCE_INTERVAL,
    SESSION_RECHECK_INTERVAL,
    TICK_INTERVAL,
)
from ..helpers import get_git_status
from ..core.events import ClaudeToolEvent, FileSystemEvent
from ..core.transcript import TranscriptTailer, find_session_dir
from ..tab_bar import TabBar
from .activity_feed import ActivityFeed
from .file_preview import FilePreview
from .legend import Legend
from .project_tree import ProjectTree
from .stats_bar import StatsBar


class MonitorScreen(Screen):
    """Full-screen monitor view — project tree, activity feed, file preview."""

    BINDINGS = [
        ("c", "clear_feed", "Clear"),
    ]

    def __init__(self, watch_path: Path, **kwargs) -> None:
        super().__init__(**kwargs)
        self.watch_path = watch_path
        self.total_events = 0
        self._pending: dict[str, tuple[str, float, bool]] = {}
        self._previewed_path: Optional[Path] = None
        self._tailer: Optional[TranscriptTailer] = None
        self._executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
        self._git_future: Optional[concurrent.futures.Future] = None
        self._last_session_check = 0.0
        self._tick_timer = None
        self._maintenance_timer = None

    def compose(self) -> ComposeResult:
        yield TabBar(active="monitor")
        with Horizontal(id="monitor-main"):
            with Vertical(id="monitor-tree-panel"):
                yield ProjectTree(self.watch_path, id="monitor-project-tree")
            with Vertical(id="monitor-right-panel"):
                yield StatsBar(self.watch_path, id="monitor-stats-bar")
                yield Legend(id="monitor-legend")
                yield FilePreview(id="monitor-file-preview", auto_scroll=False)
                yield ActivityFeed(
                    id="monitor-activity-feed",
                    max_lines=ACTIVITY_MAX_LINES,
                    auto_scroll=True,
                )

    def on_screen_resume(self) -> None:
        """Start timers when this screen becomes active."""
        if self._tick_timer is None:
            self._tick_timer = self.set_interval(TICK_INTERVAL, self._tick)
        if self._maintenance_timer is None:
            self._maintenance_timer = self.set_interval(MAINTENANCE_INTERVAL, self._maintenance)

    def on_screen_suspend(self) -> None:
        """Pause timers when switching away from this screen."""
        if self._tick_timer is not None:
            self._tick_timer.stop()
            self._tick_timer = None
        if self._maintenance_timer is not None:
            self._maintenance_timer.stop()
            self._maintenance_timer = None

    def on_mount(self) -> None:
        self.query_one("#monitor-tree-panel").border_title = "\U0001f4c2 Project"
        self.query_one("#monitor-stats-bar").border_title = "\U0001f4ca Stats"
        self.query_one("#monitor-file-preview").border_title = "\U0001f441 Preview"
        self.query_one("#monitor-activity-feed").border_title = "\U0001f4e1 Activity"

        tree = self.query_one("#monitor-project-tree", ProjectTree)
        tree.git_statuses = get_git_status(self.watch_path)
        self._update_stats()

        preview = self.query_one("#monitor-file-preview", FilePreview)
        preview.show_placeholder()

        self._start_transcript_tailer()

        # Start timers
        self._tick_timer = self.set_interval(TICK_INTERVAL, self._tick)
        self._maintenance_timer = self.set_interval(MAINTENANCE_INTERVAL, self._maintenance)

        feed = self.query_one("#monitor-activity-feed", ActivityFeed)
        welcome = Text()
        welcome.append(
            " \U0001f441  Companion is watching ",
            style=Style(bold=True, color="bright_cyan"),
        )
        welcome.append(str(self.watch_path), style=Style(color="cyan", dim=True))
        feed.write(welcome)

    def _start_transcript_tailer(self) -> None:
        session_dir = find_session_dir(self.watch_path)
        if session_dir:
            self._tailer = TranscriptTailer(session_dir)
            feed = self.query_one("#monitor-activity-feed", ActivityFeed)
            msg = Text()
            msg.append(
                " \U0001f916 Tracking Claude Code session ",
                style=Style(bold=True, color="bright_magenta"),
            )
            msg.append(
                str(session_dir.name)[:12] + "...",
                style=Style(color="magenta", dim=True),
            )
            feed.write(msg)

    # ── Event handlers (receive messages from root app) ──

    def on_file_system_event(self, event: FileSystemEvent) -> None:
        """Receive filesystem events from the unified watcher via the root app."""
        tree = self.query_one("#monitor-project-tree", ProjectTree)
        now = time.time()

        tree.file_events[event.path] = (event.kind, now)

        if event.kind in ("created", "deleted"):
            self._needs_rebuild = True
        elif event.kind == "edited" and event.path not in tree._node_index:
            self._needs_rebuild = True

        if event.kind == "deleted" and not event.is_dir:
            tree.ghost_files[event.path] = now
        elif event.kind in ("created", "edited") and event.path in tree.ghost_files:
            del tree.ghost_files[event.path]

        # Coalesce for the activity feed
        if event.path in self._pending:
            prev_type, _, _ = self._pending[event.path]
            if event.kind == "deleted" and prev_type == "created":
                del self._pending[event.path]
                return
            if event.kind == "modified" and prev_type == "created":
                self._pending[event.path] = ("created", now, event.is_dir)
                return
            if event.kind == "created" and prev_type == "deleted":
                self._pending[event.path] = ("edited", now, event.is_dir)
                return
            if event.kind in ("modified", "created") and prev_type == "edited":
                self._pending[event.path] = ("edited", now, event.is_dir)
                return
        self._pending[event.path] = (event.kind, now, event.is_dir)

    # ── Tick / Maintenance ──

    def _tick(self) -> None:
        """Fast tick: poll Claude, prune icons, flush feed, refresh tree."""
        tree = self.query_one("#monitor-project-tree", ProjectTree)
        feed = self.query_one("#monitor-activity-feed", ActivityFeed)
        now = time.time()
        needs_rebuild = False
        needs_refresh = bool(tree.file_events) or bool(tree.claude_active) or bool(tree.ghost_files)

        # Check for structural changes from pending events
        for path, (evt, ts, is_d) in self._pending.items():
            if evt in ("created", "deleted"):
                needs_rebuild = True
                break

        # Poll Claude transcript
        if self._tailer:
            actions = self._tailer.poll()
            if actions:
                for tool_name, file_path in actions:
                    try:
                        resolved = Path(file_path).resolve()
                        if not resolved.is_relative_to(self.watch_path):
                            feed.log_claude_action(tool_name, resolved.name)
                            continue
                        rel = str(resolved.relative_to(self.watch_path))
                    except (ValueError, OSError):
                        feed.log_claude_action(tool_name, Path(file_path).name)
                        continue
                    file_path_str = str(resolved)
                    tree.claude_active[file_path_str] = now
                    tree.claude_tools[file_path_str] = tool_name
                    tree.auto_expand_to(file_path_str)
                    feed.log_claude_action(tool_name, rel)
                needs_refresh = True

        # Prune stale Claude icons
        stale = [k for k, ts in tree.claude_active.items()
                 if now - ts > CLAUDE_DISPLAY_SECONDS]
        if stale:
            for k in stale:
                del tree.claude_active[k]
                tree.claude_tools.pop(k, None)
            needs_refresh = True

        # Flush coalesced activity feed entries
        flushed = []
        for path, (evt, ts, is_d) in list(self._pending.items()):
            if now - ts >= COALESCE_WINDOW:
                flushed.append(path)
                self.total_events += 1
                try:
                    rel = str(Path(path).relative_to(self.watch_path))
                except ValueError:
                    rel = path
                if is_d:
                    rel += "/"
                feed.log_event(evt, rel)
        for path in flushed:
            del self._pending[path]

        # Auto-refresh preview if the displayed file was touched
        if self._previewed_path and str(self._previewed_path) in tree.file_events:
            last_evt_time = tree.file_events[str(self._previewed_path)][1]
            if now - last_evt_time < TICK_INTERVAL * 2:
                preview = self.query_one("#monitor-file-preview", FilePreview)
                preview.show_file(self._previewed_path)

        # Collect async git results
        if self._git_future and self._git_future.done():
            try:
                tree.git_statuses = self._git_future.result()
            except Exception:
                pass
            self._git_future = None
            needs_refresh = True

        # Rebuild or refresh tree
        if needs_rebuild:
            self._request_git_refresh()
            tree.rebuild()
            self._update_stats()
        elif needs_refresh:
            tree._updates += 1
            tree.refresh()

    def _request_git_refresh(self) -> None:
        if self._git_future is None or self._git_future.done():
            self._git_future = self._executor.submit(
                get_git_status, self.watch_path
            )

    def _maintenance(self) -> None:
        """Slow tick: git refresh, prune old events, prune ghosts, auto-collapse."""
        tree = self.query_one("#monitor-project-tree", ProjectTree)
        now = time.time()

        self._request_git_refresh()

        # Re-check for Claude session
        if now - self._last_session_check > SESSION_RECHECK_INTERVAL:
            self._last_session_check = now
            session_dir = find_session_dir(self.watch_path)
            if session_dir:
                if self._tailer is None or self._tailer.session_dir != session_dir:
                    self._tailer = TranscriptTailer(session_dir)
                    feed = self.query_one("#monitor-activity-feed", ActivityFeed)
                    msg = Text()
                    msg.append(
                        " \U0001f916 Tracking Claude Code session ",
                        style=Style(bold=True, color="bright_magenta"),
                    )
                    msg.append(
                        str(session_dir.name)[:12] + "...",
                        style=Style(color="magenta", dim=True),
                    )
                    feed.write(msg)

        # Prune old file events (> 15 min)
        cutoff = now - 900
        stale = [k for k, (_, ts) in tree.file_events.items() if ts < cutoff]
        for k in stale:
            del tree.file_events[k]

        # Prune expired ghosts
        ghost_cutoff = now - GHOST_DURATION
        stale_ghosts = [k for k, ts in tree.ghost_files.items() if ts < ghost_cutoff]
        for k in stale_ghosts:
            del tree.ghost_files[k]
        if stale_ghosts:
            tree.rebuild()

        tree.auto_collapse_stale()
        self._update_stats()

    def _update_stats(self) -> None:
        tree = self.query_one("#monitor-project-tree", ProjectTree)
        stats = self.query_one("#monitor-stats-bar", StatsBar)
        now = time.time()
        active = sum(
            1 for _, (_, ts) in tree.file_events.items() if now - ts < 60
        )
        stats.refresh_stats(
            file_count=tree.file_count,
            dir_count=tree.dir_count,
            event_count=self.total_events,
            active_count=active,
        )

    # ── Tree selection → file preview ──

    def on_tree_node_selected(self, event: Tree.NodeSelected) -> None:
        data = event.node.data
        if not data:
            return
        path: Path = data["path"]
        if data["is_dir"]:
            return
        self._previewed_path = path
        preview = self.query_one("#monitor-file-preview", FilePreview)
        preview.show_file(path)
        self.query_one("#monitor-file-preview").border_title = (
            f"\U0001f441 {path.name}"
        )

    # ── Actions ──

    def action_clear_feed(self) -> None:
        feed = self.query_one("#monitor-activity-feed", ActivityFeed)
        feed.clear()
        feed.write(Text(
            " \U0001f9f9 Feed cleared",
            style=Style(color="bright_cyan"),
        ))

    def on_unmount(self) -> None:
        self._executor.shutdown(wait=False)
