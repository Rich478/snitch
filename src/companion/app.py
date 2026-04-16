"""Root Companion application — owns watcher, routes screens."""

from __future__ import annotations

import atexit
import os
from pathlib import Path

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal
from textual.events import Click
from textual.widgets import Static

from .config import CompanionConfig
from .core.events import FileSystemEvent, MarkdownFileEvent
from .core.watcher import UnifiedWatcher
from .documents.screen import DocumentsScreen
from .monitor.screen import MonitorScreen


class _TabButton(Static):
    """A clickable tab in the header bar."""

    DEFAULT_CLASSES = "_tab-button"

    def __init__(self, label: str, screen_name: str, **kwargs) -> None:
        super().__init__(label, **kwargs)
        self.screen_name = screen_name

    def on_click(self, event: Click) -> None:
        self.app.action_switch_to(self.screen_name)


class CompanionApp(App):
    """Companion TUI — monitor, view, edit, and copy Claude Code outputs."""

    CSS_PATH = "styles/companion.tcss"
    TITLE = "COMPANION"

    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("m", "switch_monitor", "Monitor"),
        Binding("d", "switch_docs", "Docs"),
    ]

    def __init__(
        self,
        config: CompanionConfig,
        initial_file: Path | None = None,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self.config = config
        self.initial_file = initial_file
        self._watcher: UnifiedWatcher | None = None
        self._current_screen_name: str = config.default_screen

    def compose(self) -> ComposeResult:
        with Horizontal(id="app-header"):
            yield Static("  COMPANION ", id="app-logo")
            yield _TabButton(" \U0001f441 Monitor ", "monitor", id="tab-monitor")
            yield _TabButton(" \U0001f4c4 Docs ", "documents", id="tab-docs")
            yield Static(" [dim #64748b]q Quit[/]", id="app-quit-hint")

    def _update_tab_highlights(self) -> None:
        """Update tab visual state to reflect the active screen."""
        monitor_tab = self.query_one("#tab-monitor", _TabButton)
        docs_tab = self.query_one("#tab-docs", _TabButton)
        if self._current_screen_name == "monitor":
            monitor_tab.add_class("active")
            docs_tab.remove_class("active")
        else:
            monitor_tab.remove_class("active")
            docs_tab.add_class("active")

    def on_mount(self) -> None:
        self.config.ensure_dirs()

        # Start the unified watcher
        self._watcher = UnifiedWatcher(
            app=self,
            project_dir=self.config.project_dir,
            outputs_dir=self.config.watch_dir,
        )
        self._watcher.start()

        # Install named screens with their config
        watch_path = self.config.project_dir or Path.cwd()
        self.install_screen(
            MonitorScreen(watch_path=watch_path),
            name="monitor",
        )
        self.install_screen(
            DocumentsScreen(config=self.config, initial_file=self.initial_file),
            name="documents",
        )

        # Push the default screen
        self.push_screen(self._current_screen_name)
        self._update_tab_highlights()

        # PID file management
        self._write_pid_file()

    # ── Screen switching ──

    def action_switch_to(self, screen_name: str) -> None:
        """Switch to the named screen (used by both keyboard and click)."""
        if self._current_screen_name != screen_name:
            self.switch_screen(screen_name)
            self._current_screen_name = screen_name
            self._update_tab_highlights()

    def action_switch_monitor(self) -> None:
        self.action_switch_to("monitor")

    def action_switch_docs(self) -> None:
        self.action_switch_to("documents")

    # ── PID file management ──

    def _pid_path(self) -> Path:
        return Path.home() / ".claude" / "companion" / "companion.pid"

    def _write_pid_file(self) -> None:
        pid_path = self._pid_path()
        pid_path.parent.mkdir(parents=True, exist_ok=True)
        pid_path.write_text(str(os.getpid()), encoding="utf-8")
        atexit.register(self._remove_pid_file)

    def _remove_pid_file(self) -> None:
        try:
            pid_path = self._pid_path()
            if pid_path.exists():
                stored = int(pid_path.read_text(encoding="utf-8").strip())
                if stored == os.getpid():
                    pid_path.unlink()
        except (ValueError, OSError):
            pass

    # ── Cleanup ──

    def on_unmount(self) -> None:
        if self._watcher:
            self._watcher.stop()
        self._remove_pid_file()
