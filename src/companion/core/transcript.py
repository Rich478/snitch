"""Claude Code transcript tailer — reads JSONL session files for real-time tool actions."""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Optional

from ..constants import SEEN_TOOL_IDS_MAX


def find_session_dir(watch_path: Path) -> Optional[Path]:
    """Find the Claude Code project transcript directory for a watched path."""
    mangled = str(watch_path).replace("/", "-").replace("\\", "-")
    # Strip leading dash if present
    if mangled.startswith("-"):
        pass  # keep as-is, Claude Code includes it
    claude_dir = Path.home() / ".claude" / "projects" / mangled
    if claude_dir.is_dir():
        return claude_dir
    return None


class TranscriptTailer:
    """Tails Claude Code transcript JSONL files for real-time tool actions."""

    def __init__(self, session_dir: Path) -> None:
        self.session_dir = session_dir
        self._offsets: dict[str, int] = {}
        self._seen_tool_ids: list[str] = []
        self._seen_tool_set: set[str] = set()
        self._discover_files(initial=True)

    def _discover_files(self, initial: bool = False) -> None:
        """Find transcript .jsonl files and initialise read offsets."""
        cutoff = time.time() - 300
        for jsonl in self.session_dir.rglob("*.jsonl"):
            path_str = str(jsonl)
            if path_str in self._offsets:
                continue
            try:
                st = jsonl.stat()
                if initial or st.st_mtime > cutoff:
                    self._offsets[path_str] = st.st_size
            except OSError:
                pass

    def poll(self) -> list[tuple[str, str]]:
        """Read new lines from all transcripts. Returns [(tool_name, file_path), ...]."""
        self._discover_files()
        results: list[tuple[str, str]] = []

        for path_str, offset in list(self._offsets.items()):
            try:
                p = Path(path_str)
                current_size = p.stat().st_size
                if current_size <= offset:
                    continue
                if current_size < offset:
                    self._offsets[path_str] = 0
                    offset = 0

                with open(p, "r", encoding="utf-8", errors="replace") as f:
                    f.seek(offset)
                    new_data = f.read()
                    self._offsets[path_str] = f.tell()

                for line in new_data.strip().splitlines():
                    try:
                        entry = json.loads(line)
                        results.extend(self._extract_actions(entry))
                    except (json.JSONDecodeError, KeyError):
                        continue
            except Exception:
                continue

        return results

    def _extract_actions(self, entry: dict) -> list[tuple[str, str]]:
        """Extract (tool_name, file_path) pairs from a transcript entry."""
        actions: list[tuple[str, str]] = []
        msg = entry.get("message", {})
        content = msg.get("content", [])
        if not isinstance(content, list):
            return actions

        for block in content:
            if not isinstance(block, dict):
                continue
            if block.get("type") != "tool_use":
                continue

            tool_id = block.get("id", "")
            if tool_id and tool_id in self._seen_tool_set:
                continue
            if tool_id:
                self._seen_tool_ids.append(tool_id)
                self._seen_tool_set.add(tool_id)
                if len(self._seen_tool_ids) > SEEN_TOOL_IDS_MAX:
                    evict = self._seen_tool_ids[:1000]
                    self._seen_tool_ids = self._seen_tool_ids[1000:]
                    self._seen_tool_set -= set(evict)

            tool_name = block.get("name", "")
            tool_input = block.get("input", {})
            if not isinstance(tool_input, dict):
                continue

            if tool_name in ("Read", "Edit", "Write"):
                fp = tool_input.get("file_path")
                if fp:
                    actions.append((tool_name, fp))
            elif tool_name in ("Grep", "Glob"):
                p = tool_input.get("path")
                if p:
                    actions.append((tool_name, p))
            elif tool_name == "Bash":
                command = tool_input.get("command", "")
                for m in re.finditer(r'(?:^|\s)(/[^\s;|&>]+)', command):
                    p = m.group(1).strip("'\"")
                    if p != "/dev/null":
                        actions.append(("Bash", p))

        return actions
