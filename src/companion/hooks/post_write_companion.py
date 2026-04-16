#!/usr/bin/env python3
"""PostToolUse hook — copies .md files written by Claude Code to the companion outputs directory."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

OUTPUTS_DIR = Path.home() / ".claude" / "companion" / "outputs"


def main() -> None:
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)

    try:
        data = json.loads(sys.stdin.read())
    except (json.JSONDecodeError, EOFError):
        sys.exit(0)

    tool_input = data.get("tool_input", {})
    file_path_str = tool_input.get("file_path", "")
    if not file_path_str:
        sys.exit(0)

    src = Path(file_path_str)
    if src.suffix.lower() != ".md":
        sys.exit(0)
    if not src.exists():
        sys.exit(0)

    dest = OUTPUTS_DIR / src.name
    shutil.copy2(str(src), str(dest))


if __name__ == "__main__":
    main()
