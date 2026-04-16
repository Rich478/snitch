"""Root Companion application — owns watcher, routes screens."""

from __future__ import annotations

import atexit
import os
from pathlib import Path

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.widgets import Static

from .config import CompanionConfig
from .core.events import FileSystemEvent, MarkdownFileEvent
from .core.watcher import UnifiedWatcher
from .documents.screen import DocumentsScreen
from .monitor.screen import MonitorScreen


class CompanionApp(App):
    """Companion TUI — monitor, view, edit, and copy Claude Code outputs."""

    CSS_PATH = "styles/companion.tcss"
    TITLE = "COMPANION"

    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("m", "switch_monitor", "Monitor"),
        Binding("d", "switch_docs", "Docs"),
    ]

    SCREENS = {
        "monitor": MonitorScreen,
        "documents": DocumentsScreen,
    }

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
        yield Static(
            "  COMPANION   "
            "[bold #38bdf8]m[/] Monitor  "
            "[bold #a78bfa]d[/] Docs  "
            "[bold #64748b]q[/] Quit",
            id="app-header",
        )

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

        # PID file management
        self._write_pid_file()

    # ── Screen switching ──

    def action_switch_monitor(self) -> None:
        if self._current_screen_name != "monitor":
            self.switch_screen("monitor")
            self._current_screen_name = "monitor"

    def action_switch_docs(self) -> None:
        if self._current_screen_name != "documents":
            self.switch_screen("documents")
            self._current_screen_name = "documents"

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
