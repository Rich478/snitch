"""Editor screen — modal overlay for inline text editing."""

from __future__ import annotations

from pathlib import Path

import pyperclip
from textual.binding import Binding
from textual.screen import Screen
from textual.widgets import Static, TextArea


class EditorScreen(Screen):
    """Full-screen text editor for tweaking documents before copying."""

    BINDINGS = [
        Binding("ctrl+s", "save", "Save & Copy", priority=True),
        Binding("escape", "cancel", "Cancel"),
    ]

    def __init__(
        self, filepath: Path, content: str, edited_dir: Path
    ) -> None:
        super().__init__()
        self.filepath = filepath
        self.original_content = content
        self.edited_dir = edited_dir

    def compose(self):
        yield Static(f"  Editing: {self.filepath.name}", id="editor-header")
        yield TextArea(self.original_content, id="editor-area")
        yield Static(
            " [bold #38bdf8]Ctrl+S[/] Save & Copy to Clipboard  |  [bold #38bdf8]Esc[/] Cancel",
            id="editor-footer",
        )

    def action_save(self) -> None:
        text_area = self.query_one("#editor-area", TextArea)
        edited = text_area.text
        self.edited_dir.mkdir(parents=True, exist_ok=True)
        save_path = self.edited_dir / self.filepath.name
        save_path.write_text(edited, encoding="utf-8")
        pyperclip.copy(edited)
        self.app.notify(f"Saved & copied: {self.filepath.name}", severity="information")
        self.app.pop_screen()

    def action_cancel(self) -> None:
        self.app.pop_screen()
