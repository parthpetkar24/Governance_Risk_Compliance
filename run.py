#!/usr/bin/env python3
"""
Single-command local launcher for Annex: GRC SoA Builder.
Starts FastAPI backend on http://127.0.0.1:8000 and Vite frontend on http://127.0.0.1:5173.
"""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND_DIR = ROOT / "backend"
FRONTEND_DIR = ROOT / "frontend"


def resolve_python() -> str:
    # Prefer the currently active virtual environment (e.g. grcvenv) if one is active
    if os.environ.get("VIRTUAL_ENV") or sys.prefix != sys.base_prefix:
        return sys.executable

    venv_win = ROOT / ".venv" / "Scripts" / "python.exe"
    venv_unix = ROOT / ".venv" / "bin" / "python"
    if venv_win.exists():
        return str(venv_win)
    if venv_unix.exists():
        return str(venv_unix)
    return sys.executable


def _terminate_proc(proc: subprocess.Popen) -> None:
    if proc.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    else:
        proc.terminate()


def main() -> int:
    python_exe = resolve_python()
    npm_exe = shutil.which("npm")
    if not npm_exe:
        print("Error: npm not found on PATH. Install Node.js 20+ and run `npm install` inside frontend/.")
        return 1

    if not (FRONTEND_DIR / "node_modules").exists():
        print("Warning: frontend/node_modules is missing. Run `cd frontend && npm install` first.")
        return 1

    env = os.environ.copy()
    env.setdefault("PYTHONUNBUFFERED", "1")

    backend_cmd = [
        python_exe,
        "-m",
        "uvicorn",
        "app.main:app",
        "--host",
        "127.0.0.1",
        "--port",
        "8000",
        "--reload",
    ]
    frontend_cmd = [npm_exe, "run", "dev"]

    print("Starting Annex backend on http://127.0.0.1:8000")
    print("Starting Annex frontend on http://127.0.0.1:5173")

    p_back = subprocess.Popen(backend_cmd, cwd=str(BACKEND_DIR), env=env)
    p_front = subprocess.Popen(frontend_cmd, cwd=str(FRONTEND_DIR), env=env)

    def shutdown(*_args):
        for p in (p_front, p_back):
            _terminate_proc(p)
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    try:
        while True:
            if p_back.poll() is not None:
                print(f"Backend exited with code {p_back.returncode}")
                shutdown()
            if p_front.poll() is not None:
                print(f"Frontend exited with code {p_front.returncode}")
                shutdown()
            time.sleep(0.5)
    except KeyboardInterrupt:
        shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
