"""Unified filesystem watcher — bridges watchdog events to Textual messages."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from ..constants import IGNORE_NAMES
from ..helpers import is_temp_file
from .events import FileSystemEvent, MarkdownFileEvent

if TYPE_CHECKING:
    from textual.app import App


class _ProjectHandler(FileSystemEventHandler):
    """Watches the project directory for all filesystem events (Argus functionality)."""

    def __init__(self, app: App, watch_path: Path) -> None:
        self.app = app
        self.watch_path = watch_path

    def _should_ignore(self, path: str) -> bool:
        p = Path(path)
        if any(part in IGNORE_NAMES for part in p.parts):
            return True
        return is_temp_file(p.name)

    def on_created(self, event) -> None:
        if not self._should_ignore(event.src_path):
            self.app.post_message_from_thread(
                FileSystemEvent(event.src_path, "created", event.is_directory)
            )

    def on_modified(self, event) -> None:
        if event.is_directory:
            return
        if not self._should_ignore(event.src_path):
            self.app.post_message_from_thread(
                FileSystemEvent(event.src_path, "modified", event.is_directory)
            )

    def on_deleted(self, event) -> None:
        if not self._should_ignore(event.src_path):
            self.app.post_message_from_thread(
                FileSystemEvent(event.src_path, "deleted", event.is_directory)
            )

    def on_moved(self, event) -> None:
        if not self._should_ignore(event.dest_path):
            self.app.post_message_from_thread(
                FileSystemEvent(event.dest_path, "edited", event.is_directory)
            )


class _DocumentHandler(FileSystemEventHandler):
    """Watches the companion outputs directory for markdown files (Companion functionality)."""

    def __init__(self, app: App) -> None:
        self.app = app

    def _relay(self, event, kind: str) -> None:
        if event.is_directory:
            return
        path = Path(event.src_path)
        if path.suffix.lower() != ".md":
            return
        self.app.post_message_from_thread(
            MarkdownFileEvent(event.src_path, kind)
        )

    def on_created(self, event) -> None:
        self._relay(event, "created")

    def on_modified(self, event) -> None:
        self._relay(event, "modified")

    def on_deleted(self, event) -> None:
        self._relay(event, "deleted")


class UnifiedWatcher:
    """Single Watchdog observer watching both the project directory and outputs directory."""

    def __init__(
        self,
        app: App,
        project_dir: Path | None = None,
        outputs_dir: Path | None = None,
    ) -> None:
        self.app = app
        self.project_dir = project_dir
        self.outputs_dir = outputs_dir
        self._observer = Observer()
        self._observer.daemon = True

    def start(self) -> None:
        if self.project_dir and self.project_dir.is_dir():
            handler = _ProjectHandler(self.app, self.project_dir)
            self._observer.schedule(handler, str(self.project_dir), recursive=True)

        if self.outputs_dir and self.outputs_dir.is_dir():
            handler = _DocumentHandler(self.app)
            self._observer.schedule(handler, str(self.outputs_dir), recursive=False)

        self._observer.start()

    def stop(self) -> None:
        self._observer.stop()
        self._observer.join(timeout=2)
