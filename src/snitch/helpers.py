"""Shared helper functions."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

from .constants import TEMP_PREFIXES, TEMP_SUFFIXES


def is_temp_file(name: str) -> bool:
    """Check if a filename looks like a temporary/transient file."""
    if name.endswith("~"):
        return True
    if name.startswith("#") and name.endswith("#"):
        return True
    if name == "4913":  # vim existence check
        return True
    # Claude Code atomic writes: file.py.tmp.28752.1773786165833
    if re.search(r'\.tmp\.\d+\.\d+$', name):
        return True
    for prefix in TEMP_PREFIXES:
        if name.startswith(prefix):
            return True
    suffix = Path(name).suffix.lower()
    return suffix in TEMP_SUFFIXES


def human_size(size: int) -> str:
    """Format bytes as human-readable string."""
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024:
            return f"{size:.0f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"


def get_git_status(root: Path) -> dict[str, str]:
    """Get git status for files in the given directory."""
    try:
        result = subprocess.run(
            ["git", "status", "--porcelain", "-u"],
            capture_output=True, text=True,
            cwd=root, timeout=5,
        )
        statuses = {}
        for line in result.stdout.strip().splitlines():
            if len(line) >= 4:
                status = line[:2].strip()
                filepath = line[3:].strip()
                if " -> " in filepath:
                    filepath = filepath.split(" -> ")[1]
                statuses[filepath] = status
        return statuses
    except Exception:
        return {}
