"""Legend widget — color coding reference."""

from __future__ import annotations

from rich.style import Style
from rich.text import Text
from textual.widgets import Static


class Legend(Static):
    """Displays a color coding legend."""

    def on_mount(self) -> None:
        text = Text()
        # Line 1 — Recency
        text.append("  Recency  ", style="bold dim")
        text.append("\u25cf", style=Style(color="bright_green", bold=True))
        text.append(" <3s  ", style="dim")
        text.append("\u25cf", style=Style(color="green", bold=True))
        text.append(" <15s  ", style="dim")
        text.append("\u25cf", style=Style(color="yellow"))
        text.append(" <1m  ", style="dim")
        text.append("\u25cf", style=Style(color="dark_orange"))
        text.append(" <5m", style="dim")
        text.append("\n")
        # Line 2 — Git
        text.append("  Git      ", style="bold dim")
        text.append("[M]", style=Style(color="yellow", dim=True))
        text.append(" modified  ", style="dim")
        text.append("[??]", style=Style(color="bright_black", dim=True))
        text.append(" untracked  ", style="dim")
        text.append("[A]", style=Style(color="green", dim=True))
        text.append(" staged", style="dim")
        text.append("\n")
        # Line 3 — Claude
        text.append("  Claude   ", style="bold dim")
        text.append("\U0001f916\U0001f50d", style=Style(color="bright_magenta"))
        text.append(" reading  ", style="dim")
        text.append("\U0001f916\u270f\ufe0f", style=Style(color="bright_magenta"))
        text.append(" writing  ", style="dim")
        text.append("\U0001f916\U0001f4bb", style=Style(color="bright_magenta"))
        text.append(" shell", style="dim")
        self.update(text)
