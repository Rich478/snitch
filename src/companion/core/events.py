"""Shared event types — Textual Messages that bridge threads to screens."""

from __future__ import annotations

from textual.message import Message


class FileSystemEvent(Message):
    """A filesystem event detected by the watcher."""

    def __init__(self, path: str, kind: str, is_dir: bool) -> None:
        super().__init__()
        self.path = path
        self.kind = kind
        self.is_dir = is_dir


class ClaudeToolEvent(Message):
    """Claude Code used a tool on a file (from transcript tailer)."""

    def __init__(self, tool_name: str, file_path: str) -> None:
        super().__init__()
        self.tool_name = tool_name
        self.file_path = file_path


class MarkdownFileEvent(Message):
    """A markdown file appeared or changed in the companion outputs directory."""

    def __init__(self, path: str, kind: str) -> None:
        super().__init__()
        self.path = path
        self.kind = kind
