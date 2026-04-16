#!/usr/bin/env python3
"""Companion TUI launcher — setup, launch, stop, and auto-start management."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

COMPANION_DIR = Path.home() / ".claude" / "companion"
PID_FILE = COMPANION_DIR / "companion.pid"
SETTINGS_PATH = Path.home() / ".claude" / "settings.json"
LAUNCH_SCRIPT = Path(__file__).resolve()

IS_WINDOWS = sys.platform == "win32"


# ── Process management ──


def is_process_alive(pid: int) -> bool:
    """Check if a process with the given PID exists."""
    if IS_WINDOWS:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if handle:
            kernel32.CloseHandle(handle)
            return True
        return False
    else:
        try:
            os.kill(pid, 0)
            return True
        except ProcessLookupError:
            return False
        except PermissionError:
            return True


def read_pid() -> int | None:
    """Read the PID file. Returns None if missing or invalid."""
    if not PID_FILE.exists():
        return None
    try:
        return int(PID_FILE.read_text(encoding="utf-8").strip())
    except (ValueError, OSError):
        return None


# ── Commands ──


def check_status() -> bool:
    """Print status and return True if running."""
    pid = read_pid()
    if pid is None:
        print("Companion: not running")
        return False
    if is_process_alive(pid):
        print(f"Companion: running (PID {pid})")
        return True
    PID_FILE.unlink(missing_ok=True)
    print("Companion: not running (stale PID cleaned)")
    return False


def stop_companion() -> None:
    """Stop a running companion instance."""
    pid = read_pid()
    if pid is None:
        print("Companion is not running.")
        return
    if not is_process_alive(pid):
        PID_FILE.unlink(missing_ok=True)
        print("Companion was not running (stale PID cleaned).")
        return

    if IS_WINDOWS:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        PROCESS_TERMINATE = 0x0001
        handle = kernel32.OpenProcess(PROCESS_TERMINATE, False, pid)
        if handle:
            kernel32.TerminateProcess(handle, 0)
            kernel32.CloseHandle(handle)
    else:
        import signal

        os.kill(pid, signal.SIGTERM)

    PID_FILE.unlink(missing_ok=True)
    print(f"Companion stopped (PID {pid}).")


def launch_companion(project_dir: str | None = None) -> None:
    """Spawn the companion TUI in a new terminal window."""
    pid = read_pid()
    if pid is not None and is_process_alive(pid):
        print(f"Companion is already running (PID {pid}).")
        return

    if pid is not None:
        PID_FILE.unlink(missing_ok=True)

    COMPANION_DIR.mkdir(parents=True, exist_ok=True)

    # Build the command — pass project dir to monitor screen if provided
    base_cmd = ["python", "-m", "companion"]
    if project_dir:
        base_cmd.extend(["monitor", project_dir])

    if IS_WINDOWS:
        wt = shutil.which("wt")
        if wt:
            cmd = [wt, "new-tab", "--title", "Companion"] + base_cmd
        else:
            cmd = ["cmd", "/c", "start", "Companion"] + base_cmd
        subprocess.Popen(
            cmd,
            creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
            close_fds=True,
        )
    elif sys.platform == "darwin":
        run_cmd = " ".join(base_cmd)
        subprocess.Popen(
            [
                "osascript",
                "-e",
                f'tell app "Terminal" to do script "{run_cmd}"',
            ],
            start_new_session=True,
        )
    else:
        for term in ["gnome-terminal", "konsole", "xterm"]:
            if shutil.which(term):
                subprocess.Popen(
                    [term, "--"] + base_cmd,
                    start_new_session=True,
                )
                break
        else:
            print("No terminal emulator found. Run 'python -m companion' manually.")
            return

    print("Companion launched in new terminal.")


def install_auto_start() -> None:
    """Register a SessionStart hook to auto-launch the companion."""
    settings: dict = {}
    if SETTINGS_PATH.exists():
        settings = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))

    hooks = settings.setdefault("hooks", {})
    session_start = hooks.setdefault("SessionStart", [])

    for entry in session_start:
        for h in entry.get("hooks", []):
            if "launch.py" in h.get("command", ""):
                print("Auto-start already enabled.")
                return

    session_start.append(
        {
            "hooks": [
                {
                    "type": "command",
                    "command": f"python {LAUNCH_SCRIPT.as_posix()}",
                    "timeout": 10,
                }
            ]
        }
    )

    SETTINGS_PATH.write_text(json.dumps(settings, indent=2), encoding="utf-8")
    print("Auto-start enabled. Companion will launch on every new Claude Code session.")


# ── CLI ──


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="launch",
        description="Companion TUI launcher",
    )
    parser.add_argument("--check", action="store_true", help="Check if companion is running")
    parser.add_argument("--stop", action="store_true", help="Stop the companion")
    parser.add_argument("--auto-start", action="store_true", help="Enable auto-start on session start")
    parser.add_argument("--project-dir", type=str, default=None, help="Project directory for monitor screen")
    args = parser.parse_args()

    if args.check:
        running = check_status()
        sys.exit(0 if running else 1)
    elif args.stop:
        stop_companion()
    elif args.auto_start:
        install_auto_start()
    else:
        launch_companion(project_dir=args.project_dir)


if __name__ == "__main__":
    main()
