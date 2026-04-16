"""File sidebar widget — lists markdown files in the watch directory."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from textual.containers import Vertical
from textual.message import Message
from textual.widgets import Label, ListItem, ListView, Static


class FileEntry(ListItem):
    """A single file entry in the sidebar."""

    def __init__(self, filepath: Path) -> None:
        self.filepath = filepath
        super().__init__()

    def compose(self):
        name = self.filepath.stem
        try:
            mtime = datetime.fromtimestamp(self.filepath.stat().st_mtime)
            time_str = mtime.strftime("%b %d  %H:%M")
        except OSError:
            time_str = ""
        yield Label(f"  {name}", classes="file-name")
        yield Label(f"  {time_str}", classes="file-time")


class FileSidebar(Vertical):
    """Sidebar showing available markdown files."""

    class FileSelected(Message):
        """Posted when a file is selected in the sidebar."""

        def __init__(self, filepath: Path) -> None:
            super().__init__()
            self.filepath = filepath

    def compose(self):
        yield Static(" FILES", id="docs-sidebar-title")
        yield ListView(id="docs-file-list")

    def add_file(self, filepath: Path) -> None:
        file_list = self.query_one("#docs-file-list", ListView)
        for item in file_list.children:
            if isinstance(item, FileEntry) and item.filepath == filepath:
                return
        file_list.append(FileEntry(filepath))

    def upsert_file(self, filepath: Path) -> bool:
        """Add or update a file. Returns True if it was newly added."""
        file_list = self.query_one("#docs-file-list", ListView)
        for item in file_list.children:
            if isinstance(item, FileEntry) and item.filepath == filepath:
                try:
                    mtime = datetime.fromtimestamp(filepath.stat().st_mtime)
                    time_label = item.query(".file-time")
                    if time_label:
                        time_label.first().update(f"  {mtime.strftime('%b %d  %H:%M')}")
                except (OSError, Exception):
                    pass
                return False
        file_list.append(FileEntry(filepath))
        return True

    def remove_file(self, filepath: Path) -> None:
        file_list = self.query_one("#docs-file-list", ListView)
        for item in list(file_list.children):
            if isinstance(item, FileEntry) and item.filepath == filepath:
                item.remove()
                break

    def select_file(self, filepath: Path) -> None:
        file_list = self.query_one("#docs-file-list", ListView)
        for i, item in enumerate(file_list.children):
            if isinstance(item, FileEntry) and item.filepath == filepath:
                file_list.index = i
                break

    @property
    def file_count(self) -> int:
        file_list = self.query_one("#docs-file-list", ListView)
        return len([c for c in file_list.children if isinstance(c, FileEntry)])

    def on_list_view_highlighted(self, event: ListView.Highlighted) -> None:
        if event.item is not None and isinstance(event.item, FileEntry):
            self.post_message(self.FileSelected(event.item.filepath))

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        if event.item is not None and isinstance(event.item, FileEntry):
            self.post_message(self.FileSelected(event.item.filepath))
