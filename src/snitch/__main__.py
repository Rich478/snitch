"""Unified CLI entry point for the Snitch TUI."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .config import SnitchConfig


def install_hooks() -> None:
    """Register the PostToolUse hook in Claude Code settings."""
    settings_path = Path.home() / ".claude" / "settings.json"
    hook_command = f"{sys.executable} -m snitch.hooks.post_write_snitch"

    settings: dict = {}
    if settings_path.exists():
        settings = json.loads(settings_path.read_text(encoding="utf-8"))

    hooks = settings.setdefault("hooks", {})
    post_tool = hooks.setdefault("PostToolUse", [])

    for entry in post_tool:
        if entry.get("matcher") == "Write":
            for h in entry.get("hooks", []):
                if "post_write_snitch" in h.get("command", ""):
                    print("PostToolUse hook already installed.")
                    return

    post_tool.append(
        {
            "matcher": "Write",
            "hooks": [
                {
                    "type": "command",
                    "command": hook_command,
                    "timeout": 5,
                }
            ],
        }
    )

    settings_path.write_text(json.dumps(settings, indent=2), encoding="utf-8")
    print(f"PostToolUse hook installed in {settings_path}")


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="snitch",
        description="A second-screen TUI for Claude Code. Tells you what it's doing, catches what it writes.",
    )
    sub = parser.add_subparsers(dest="command")

    # snitch monitor [dir]
    monitor_cmd = sub.add_parser("monitor", help="Launch in monitor mode")
    monitor_cmd.add_argument(
        "dir", nargs="?", default=".",
        help="Directory to monitor (default: current directory)",
    )

    # snitch docs [file]
    docs_cmd = sub.add_parser("docs", help="Launch in documents mode")
    docs_cmd.add_argument(
        "file", nargs="?",
        help="Open a specific markdown file",
    )

    # Top-level flags
    parser.add_argument(
        "--install-hooks", action="store_true",
        help="Register PostToolUse hook in Claude Code settings",
    )
    parser.add_argument(
        "--status", action="store_true",
        help="Check if snitch is running",
    )
    parser.add_argument(
        "--stop", action="store_true",
        help="Stop running snitch instance",
    )
    parser.add_argument(
        "--auto-start", action="store_true",
        help="Enable auto-start on Claude Code session start",
    )

    args = parser.parse_args()

    # Handle utility commands
    if args.install_hooks:
        install_hooks()
        sys.exit(0)

    if args.status:
        from .scripts.launch import check_status
        running = check_status()
        sys.exit(0 if running else 1)

    if args.stop:
        from .scripts.launch import stop_snitch
        stop_snitch()
        sys.exit(0)

    if args.auto_start:
        from .scripts.launch import install_auto_start
        install_auto_start()
        sys.exit(0)

    # Build config based on subcommand
    config = SnitchConfig()
    initial_file = None

    if args.command == "monitor":
        config.default_screen = "monitor"
        config.project_dir = Path(args.dir).resolve()
    elif args.command == "docs":
        config.default_screen = "documents"
        if args.file:
            initial_file = Path(args.file).resolve()
    else:
        # No subcommand: default to monitor mode in cwd
        config.default_screen = "monitor"
        config.project_dir = Path.cwd()

    config.ensure_dirs()

    from .app import SnitchApp

    app = SnitchApp(config, initial_file=initial_file)
    app.run()


if __name__ == "__main__":
    main()
