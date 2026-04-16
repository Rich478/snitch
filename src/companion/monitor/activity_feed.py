"""Activity feed widget — real-time filesystem and Claude event stream."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from rich.style import Style
from rich.text import Text
from textual.widgets import RichLog

from ..constants import CLAUDE_DEFAULT_ICON, CLAUDE_TOOL_ICONS, EVENT_ICONS


class ActivityFeed(RichLog):
    """Shows real-time filesystem events."""

    def log_event(self, event_type: str, rel_path: str) -> None:
        icon, color = EVENT_ICONS.get(event_type, ("\u2753", "white"))
        now = datetime.now().strftime("%H:%M:%S")

        text = Text()
        text.append(f" {now}  ", style="dim")
        text.append(f"{icon}  ")
        text.append(f"{event_type:<10}", style=Style(color=color, bold=True))
        text.append(str(rel_path), style=Style(color=color))
        self.write(text)

    def log_claude_action(self, tool_name: str, rel_path: str) -> None:
        icon = CLAUDE_TOOL_ICONS.get(tool_name, CLAUDE_DEFAULT_ICON)
        now = datetime.now().strftime("%H:%M:%S")

        display_path = rel_path
        if rel_path.startswith("/") or rel_path.startswith("\\"):
            display_path = Path(rel_path).name

        text = Text()
        text.append(f" {now}  ", style="dim")
        text.append(f"\U0001f916 {icon} ")
        text.append(f"{tool_name:<10}", style=Style(color="bright_magenta", bold=True))
        text.append(display_path, style=Style(color="bright_magenta"))
        self.write(text)
