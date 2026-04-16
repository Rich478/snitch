"""Shared constants for the Companion TUI."""

# ── Filesystem ignore patterns ──

IGNORE_NAMES = {
    ".git", "__pycache__", "node_modules", ".venv", "venv",
    ".tox", ".mypy_cache", ".pytest_cache", ".ruff_cache",
    "dist", "build", ".eggs", ".egg-info", ".DS_Store",
    "Thumbs.db", ".claude", ".idea", ".vscode",
}

TEMP_SUFFIXES = {
    ".swp", ".swo", ".swn", ".swx",      # vim swap
    ".tmp", ".temp", ".bak", ".orig",     # generic temp/backup
    ".part", ".crdownload",               # partial downloads
    ".kate-swp",                          # kate
}

TEMP_PREFIXES = (".#", ".goutputstream-", ".fuse_hidden")

# ── Icons ──

DIR_ICON = "\U0001f4c1"   # 📁
FILE_ICON = "\U0001f4c4"  # 📄

EVENT_ICONS = {
    "created":  ("\u2728", "bright_green"),
    "modified": ("\U0001f4dd", "yellow"),
    "edited":   ("\u270f\ufe0f", "bright_yellow"),
    "deleted":  ("\U0001f5d1\ufe0f", "red"),
    "moved":    ("\U0001f4e6", "cyan"),
}

CLAUDE_TOOL_ICONS = {
    "Read":  "\U0001f50d",   # magnifier
    "Grep":  "\U0001f50d",
    "Glob":  "\U0001f50d",
    "Edit":  "\u270f\ufe0f", # pencil
    "Write": "\u270f\ufe0f",
    "Bash":  "\U0001f4bb",   # laptop
    "Agent": "\U0001f916",   # robot
}
CLAUDE_DEFAULT_ICON = "\U0001f916"

# ── Color tiers ──

# (max_age_seconds, color, bold)
RECENCY_TIERS = [
    (3,    "bright_green", True),
    (15,   "green",        True),
    (60,   "yellow",       False),
    (300,  "dark_orange",  False),
    (900,  None,           False),
]

GIT_COLORS = {
    "M":  "yellow",
    "A":  "green",
    "D":  "red",
    "R":  "cyan",
    "C":  "cyan",
    "??": "bright_black",
    "!!": "bright_black",
    "MM": "yellow",
    "AM": "green",
    "UU": "bright_red",
}

# ── Lexer map for file previews ──

LEXER_MAP = {
    ".py": "python", ".pyi": "python",
    ".js": "javascript", ".mjs": "javascript", ".cjs": "javascript",
    ".ts": "typescript", ".tsx": "typescript", ".jsx": "javascript",
    ".json": "json", ".jsonl": "json",
    ".yaml": "yaml", ".yml": "yaml", ".toml": "toml",
    ".md": "markdown", ".rst": "rst",
    ".sh": "bash", ".bash": "bash", ".zsh": "bash",
    ".css": "css", ".scss": "scss", ".less": "css",
    ".html": "html", ".htm": "html", ".xml": "xml", ".svg": "xml",
    ".sql": "sql",
    ".go": "go", ".rs": "rust", ".rb": "ruby",
    ".java": "java", ".c": "c", ".cpp": "cpp",
    ".h": "c", ".hpp": "cpp",
    ".r": "r", ".R": "r",
    ".ini": "ini", ".cfg": "ini",
    ".env": "bash", ".txt": "text", ".csv": "text",
}

BINARY_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".ico",
    ".mp3", ".mp4", ".avi", ".mov", ".wav", ".flac", ".ogg",
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
    ".zip", ".tar", ".gz", ".bz2", ".7z", ".rar", ".xz",
    ".exe", ".dll", ".so", ".dylib", ".o", ".a",
    ".whl", ".egg", ".pyc", ".pyo",
    ".db", ".sqlite", ".parquet", ".arrow",
}

# ── Timing ──

CLAUDE_DISPLAY_SECONDS = 8   # Claude icons persist ~8s after last action
GHOST_DURATION = 10           # deleted files stay visible (struck through) for 10s
TICK_INTERVAL = 0.5
COALESCE_WINDOW = 1.5         # seconds before flushing events to feed
MAINTENANCE_INTERVAL = 5.0
ACTIVITY_MAX_LINES = 500
PREVIEW_MAX_BYTES = 1_000_000
PREVIEW_CHUNK_LINES = 50
SEEN_TOOL_IDS_MAX = 5000
SESSION_RECHECK_INTERVAL = 30
