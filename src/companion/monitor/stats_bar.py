"""Stats bar widget — displays project statistics."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Optional

from textual.widgets import Static


class StatsBar(Static):
    """Displays project statistics in a compact bar."""

    def __init__(self, watch_path: Path, **kwargs) -> None:
        super().__init__(**kwargs)
        self.watch_path = watch_path

    def refresh_stats(
        self,
        file_count: int,
        dir_count: int,
        event_count: int,
        active_count: int,
    ) -> None:
        branch = self._get_git_branch()
        parts = [
            f"\U0001f4c4 {file_count} files",
            f"\U0001f4c1 {dir_count} dirs",
            f"\u26a1 {event_count} events",
            f"\U0001f525 {active_count} active",
        ]
        if branch:
            parts.append(f"\U0001f33f {branch}")
        self.update(" \u2502 ".join(parts))

    def _get_git_branch(self) -> Optional[str]:
        try:
            result = subprocess.run(
                ["git", "branch", "--show-current"],
                capture_output=True, text=True,
                cwd=self.watch_path, timeout=2,
            )
            branch = result.stdout.strip()
            return branch if branch else None
        except Exception:
            return None
