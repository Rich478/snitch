"""File preview widget — syntax-highlighted code/markdown preview."""

from __future__ import annotations

from pathlib import Path

from rich.text import Text
from rich.syntax import Syntax
from textual.widgets import RichLog

from ..constants import BINARY_EXTENSIONS, LEXER_MAP, PREVIEW_CHUNK_LINES, PREVIEW_MAX_BYTES
from ..helpers import human_size


class FilePreview(RichLog):
    """Shows a syntax-highlighted preview of the selected file.

    For .md files, renders with markdown syntax highlighting.
    For other files, uses language-appropriate syntax highlighting.
    """

    def show_file(self, path: Path) -> None:
        self.clear()

        if not path.exists():
            self.write(Text("  File no longer exists", style="dim italic"))
            return

        if path.is_symlink():
            self.write(Text("  Symlink — skipped for security", style="dim italic"))
            return

        if path.suffix.lower() in BINARY_EXTENSIONS:
            try:
                size = path.stat().st_size
            except OSError:
                size = 0
            self.write(Text(
                f"  Binary file ({human_size(size)})",
                style="dim italic",
            ))
            return

        try:
            size = path.stat().st_size
            if size > PREVIEW_MAX_BYTES:
                self.write(Text(
                    f"  File too large to preview ({human_size(size)})",
                    style="dim italic",
                ))
                return
            content = path.read_text(errors="replace")
        except Exception as e:
            self.write(Text(f"  Cannot read: {e}", style="red"))
            return

        if not content.strip():
            self.write(Text("  (empty file)", style="dim italic"))
            return

        lines = content.splitlines()
        lexer = LEXER_MAP.get(path.suffix.lower(), "text")

        for i in range(0, len(lines), PREVIEW_CHUNK_LINES):
            chunk = "\n".join(lines[i : i + PREVIEW_CHUNK_LINES])
            try:
                syntax = Syntax(
                    chunk,
                    lexer=lexer,
                    theme="monokai",
                    line_numbers=True,
                    word_wrap=True,
                    start_line=i + 1,
                )
                self.write(syntax)
            except Exception:
                self.write(Text(chunk))

    def show_placeholder(self) -> None:
        self.clear()
        self.write(Text(
            "  Select a file in the tree to preview",
            style="dim italic",
        ))
