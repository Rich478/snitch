"""Shared tab bar widget — clickable navigation between Monitor and Documents."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.events import Click
from textual.widgets import Static


class TabButton(Static):
    """A clickable tab in the header bar."""

    DEFAULT_CLASSES = "tab-button"

    def __init__(self, label: str, screen_name: str, **kwargs) -> None:
        super().__init__(label, **kwargs)
        self.screen_name = screen_name

    def on_click(self, event: Click) -> None:
        # Defer to the App-level action so screen state stays consistent
        self.app.action_switch_to(self.screen_name)


class TabBar(Horizontal):
    """Header tab bar that appears at the top of each screen.

    Pass the active screen name when constructing so the active tab
    highlights immediately.
    """

    DEFAULT_CLASSES = "app-tab-bar"

    def __init__(self, active: str = "monitor", **kwargs) -> None:
        super().__init__(**kwargs)
        self._active = active

    def compose(self) -> ComposeResult:
        yield Static("  COMPANION ", classes="tab-logo")
        monitor = TabButton(" \U0001f441 Monitor ", "monitor", id="tab-monitor")
        docs = TabButton(" \U0001f4c4 Docs ", "documents", id="tab-docs")
        if self._active == "monitor":
            monitor.add_class("active")
        else:
            docs.add_class("active")
        yield monitor
        yield docs
        yield Static(" [dim #64748b]q Quit[/]", classes="tab-quit-hint")
