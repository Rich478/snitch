"""Project tree widget — directory tree with recency coloring, git status, and Claude activity."""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Optional

from rich.style import Style
from rich.text import Text
from textual.widgets import Tree

from ..constants import (
    CLAUDE_DEFAULT_ICON,
    CLAUDE_TOOL_ICONS,
    DIR_ICON,
    FILE_ICON,
    GIT_COLORS,
    GHOST_DURATION,
    IGNORE_NAMES,
    RECENCY_TIERS,
)
from ..helpers import is_temp_file


class ProjectTree(Tree[dict]):
    """Directory tree with recency-based color coding and git status."""

    def __init__(self, watch_path: Path, **kwargs) -> None:
        super().__init__(
            f"\U0001f4c2 {watch_path.name}",
            data={"path": watch_path, "is_dir": True},
            **kwargs,
        )
        self.watch_path = watch_path
        self.file_events: dict[str, tuple[str, float]] = {}
        self.git_statuses: dict[str, str] = {}
        self.claude_active: dict[str, float] = {}
        self.claude_tools: dict[str, str] = {}
        self.ghost_files: dict[str, float] = {}
        self._auto_expanded: set[str] = set()
        self._node_index: dict[str, object] = {}
        self.file_count = 0
        self.dir_count = 0

    def on_mount(self) -> None:
        self.root.expand()
        self.rebuild()

    def rebuild(self) -> tuple[int, int]:
        """Rebuild tree from filesystem, preserving expansion state."""
        expanded = self._get_expanded_paths()
        self.root.remove_children()
        self.file_count = 0
        self.dir_count = 0
        self._build_subtree(self.root, self.watch_path)
        self._restore_expanded(expanded)
        self._build_node_index()
        return self.file_count, self.dir_count

    def _build_subtree(self, parent_node, dir_path: Path) -> None:
        try:
            entries = sorted(
                dir_path.iterdir(),
                key=lambda p: (not p.is_dir(), p.name.lower()),
            )
        except (PermissionError, OSError):
            return

        for entry in entries:
            if entry.is_symlink():
                continue
            if self._should_ignore(entry):
                continue
            try:
                rel = str(entry.relative_to(self.watch_path))
            except ValueError:
                rel = str(entry)
            if entry.is_dir():
                self.dir_count += 1
                node = parent_node.add(
                    entry.name,
                    data={"path": entry, "is_dir": True, "rel": rel},
                )
                self._build_subtree(node, entry)
            else:
                self.file_count += 1
                parent_node.add_leaf(
                    entry.name,
                    data={"path": entry, "is_dir": False, "rel": rel},
                )

        # Add ghost nodes for recently deleted files
        dir_str = str(dir_path)
        for ghost_path, ts in self.ghost_files.items():
            ghost = Path(ghost_path)
            if str(ghost.parent) == dir_str and not ghost.exists():
                parent_node.add_leaf(
                    ghost.name,
                    data={"path": ghost, "is_dir": False, "is_ghost": True},
                )

    def render_label(self, node, base_style, style):
        data = node.data
        if data is None:
            return Text(str(node.label), style=style)

        path_obj: Path = data["path"]
        is_dir: bool = data["is_dir"]
        is_ghost: bool = data.get("is_ghost", False)
        label = Text()

        if is_ghost:
            age = time.time() - self.ghost_files.get(str(path_obj), 0)
            if age < 3:
                ghost_style = Style(color="bright_red", bold=True, strike=True)
            elif age < 7:
                ghost_style = Style(color="red", strike=True)
            else:
                ghost_style = Style(color="bright_black", dim=True, strike=True)
            label.append("\U0001f5d1\ufe0f ", style=ghost_style)
            label.append(str(node.label), style=ghost_style)
            return label

        if is_dir:
            icon = DIR_ICON + " "
        else:
            icon = FILE_ICON + " "

        path_str = str(path_obj)
        recency = self._get_recency(path_str)

        if recency:
            color, bold = recency
            indicator_style = Style(color=color, bold=True)
            text_style = Style(color=color, bold=bold)
            label.append("\u25cf ", style=indicator_style)
            label.append(icon)
            label.append(str(node.label), style=text_style)
        else:
            label.append(icon)
            label.append(str(node.label), style=style)

        rel = data.get("rel") or str(path_obj)
        git_st = self.git_statuses.get(rel)
        if git_st:
            git_color = GIT_COLORS.get(git_st, "white")
            label.append(f" [{git_st}]", style=Style(color=git_color, dim=True))

        if path_str in self.claude_active:
            tool = self.claude_tools.get(path_str, "")
            ci = CLAUDE_TOOL_ICONS.get(tool, CLAUDE_DEFAULT_ICON)
            label.append(f" \U0001f916{ci}", style=Style(color="bright_magenta", bold=True))

        return label

    def _get_recency(self, path: str) -> Optional[tuple[str, bool]]:
        if path not in self.file_events:
            return None
        _, ts = self.file_events[path]
        age = time.time() - ts
        for max_age, color, bold in RECENCY_TIERS:
            if age < max_age:
                if color:
                    return (color, bold)
                return None
        return None

    def _should_ignore(self, path: Path) -> bool:
        name = path.name
        if name in IGNORE_NAMES:
            return True
        if name.endswith(".pyc") or name.endswith(".pyo"):
            return True
        return is_temp_file(name)

    def _get_expanded_paths(self) -> set[str]:
        expanded = set()

        def walk(node):
            if node.is_expanded and node.data:
                expanded.add(str(node.data["path"]))
            for child in node.children:
                walk(child)

        walk(self.root)
        return expanded

    def _restore_expanded(self, expanded: set[str]) -> None:
        def walk(node):
            if node.data and str(node.data["path"]) in expanded:
                node.expand()
            for child in node.children:
                walk(child)

        walk(self.root)

    def _build_node_index(self) -> None:
        self._node_index = {}

        def walk(node):
            if node.data:
                self._node_index[str(node.data["path"])] = node
            for child in node.children:
                walk(child)

        walk(self.root)

    def auto_expand_to(self, file_path: str) -> None:
        """Expand ancestor directories so a file Claude is touching is visible."""
        p = Path(file_path).parent
        while True:
            ps = str(p)
            node = self._node_index.get(ps)
            if node is not None and not node.is_expanded:
                node.expand()
                self._auto_expanded.add(ps)
            if p == self.watch_path or p == p.parent:
                break
            p = p.parent

    def auto_collapse_stale(self) -> None:
        """Collapse dirs we auto-expanded once no Claude activity and no recent file events."""
        now = time.time()
        recency_cutoff = 300
        to_remove = []
        for dir_path in list(self._auto_expanded):
            prefix = dir_path + os.sep
            has_claude = any(
                fp.startswith(prefix) for fp in self.claude_active
            )
            has_recent_files = any(
                fp.startswith(prefix) and now - ts < recency_cutoff
                for fp, (_, ts) in self.file_events.items()
            )
            if not has_claude and not has_recent_files:
                to_remove.append(dir_path)
        for dir_path in to_remove:
            self._auto_expanded.discard(dir_path)
            node = self._node_index.get(dir_path)
            if node is not None and node.is_expanded:
                node.collapse()
