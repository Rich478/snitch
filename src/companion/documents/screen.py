"""Documents screen — view, edit, and copy Claude Code markdown outputs."""

from __future__ import annotations

from functools import partial
from pathlib import Path

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import Screen
from textual.widgets import Markdown, Static

from .. import clipboard
from ..config import CompanionConfig
from ..core.events import MarkdownFileEvent
from ..tab_bar import TabBar
from .editor_screen import EditorScreen
from .file_sidebar import FileEntry, FileSidebar


class DocumentsScreen(Screen):
    """Full-screen document viewer — sidebar, markdown renderer, editor."""

    BINDINGS = [
        Binding("c", "copy_raw", "Copy"),
        Binding("C", "copy_stripped", "Plain"),
        Binding("e", "edit", "Edit"),
    ]

    def __init__(self, config: CompanionConfig, initial_file: Path | None = None, **kwargs) -> None:
        super().__init__(**kwargs)
        self.config = config
        self.initial_file = initial_file
        self.current_file: Path | None = None
        self.current_content: str = ""
        self._debounce_gen: dict[Path, int] = {}

    def compose(self) -> ComposeResult:
        yield TabBar(active="documents")
        with Horizontal(id="docs-main"):
            yield FileSidebar(id="docs-sidebar")
            with Vertical(id="docs-document-container"):
                yield Static(
                    "\n\n  Waiting for documents...\n\n"
                    "  Claude Code will send files here automatically.\n"
                    f"  Or drop .md files into:\n  {self.config.watch_dir}\n",
                    id="docs-empty-state",
                )
                with VerticalScroll(id="docs-document-scroll"):
                    yield Markdown("", id="docs-document-view")

    def on_mount(self) -> None:
        self.config.ensure_dirs()
        self.query_one("#docs-document-scroll").display = False

        # Scan existing files
        sidebar = self.query_one(FileSidebar)
        files = sorted(
            self.config.watch_dir.glob("*.md"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        for f in files:
            sidebar.add_file(f)

        if self.initial_file and self.initial_file.exists():
            self._load_file(self.initial_file)
            sidebar.select_file(self.initial_file)
        elif files:
            self._load_file(files[0])
            sidebar.select_file(files[0])

    # ── File loading ──

    def _load_file(self, filepath: Path) -> None:
        if not filepath.exists():
            return
        self.current_file = filepath
        self.current_content = filepath.read_text(encoding="utf-8", errors="replace")
        self.query_one("#docs-empty-state").display = False
        self.query_one("#docs-document-scroll").display = True
        doc = self.query_one("#docs-document-view", Markdown)
        doc.update(self.current_content)
        self.query_one("#docs-document-scroll", VerticalScroll).scroll_home(animate=False)

    # ── Sidebar events ──

    def on_file_sidebar_file_selected(self, event: FileSidebar.FileSelected) -> None:
        self._load_file(event.filepath)

    # ── Markdown file events (from unified watcher) ──

    def on_markdown_file_event(self, event: MarkdownFileEvent) -> None:
        """Receive markdown file events from the unified watcher."""
        path = Path(event.path)
        if event.kind == "deleted":
            self._on_file_deleted(path)
            return
        # Debounce
        gen = self._debounce_gen.get(path, 0) + 1
        self._debounce_gen[path] = gen
        self.set_timer(
            self.config.debounce_ms / 1000,
            partial(self._process_fs_event, event.kind, path, gen),
        )

    def _process_fs_event(self, kind: str, path: Path, gen: int) -> None:
        if self._debounce_gen.get(path) != gen:
            return
        if not path.exists():
            return
        sidebar = self.query_one(FileSidebar)
        is_new = sidebar.upsert_file(path)
        if is_new:
            sidebar.select_file(path)
            self._load_file(path)
            self.notify(f"New: {path.name}", severity="information")
        elif self.current_file and self.current_file == path:
            self._load_file(path)

    def _on_file_deleted(self, path: Path) -> None:
        sidebar = self.query_one(FileSidebar)
        sidebar.remove_file(path)
        if self.current_file == path:
            self.current_file = None
            self.current_content = ""
            self.query_one("#docs-document-view", Markdown).update("")
            self.query_one("#docs-document-scroll").display = False
            self.query_one("#docs-empty-state").display = True

    # ── Actions ──

    def action_copy_raw(self) -> None:
        if self.current_content:
            clipboard.copy_raw(self.current_content)
            self.notify("Copied to clipboard (markdown)")

    def action_copy_stripped(self) -> None:
        if self.current_content:
            clipboard.copy_stripped(self.current_content)
            self.notify("Copied to clipboard (plain text)")

    def action_edit(self) -> None:
        if self.current_file and self.current_content:
            self.app.push_screen(
                EditorScreen(
                    self.current_file,
                    self.current_content,
                    self.config.edited_dir,
                )
            )
