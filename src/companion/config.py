"""Unified configuration for the Companion TUI."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class CompanionConfig:
    """Configuration for both Monitor and Documents screens."""

    # Documents screen (from Companion TUI)
    watch_dir: Path = field(
        default_factory=lambda: Path.home() / ".claude" / "companion" / "outputs"
    )
    edited_dir: Path = field(
        default_factory=lambda: Path.home() / ".claude" / "companion" / "edited"
    )
    auto_scroll: bool = True
    debounce_ms: int = 300
    copy_mode: str = "raw"  # "raw" keeps markdown, "stripped" removes formatting

    # Monitor screen (from Argus)
    project_dir: Path | None = None  # directory to monitor (defaults to cwd)

    # General
    default_screen: str = "monitor"  # "monitor" or "documents"

    def ensure_dirs(self) -> None:
        self.watch_dir.mkdir(parents=True, exist_ok=True)
        self.edited_dir.mkdir(parents=True, exist_ok=True)
