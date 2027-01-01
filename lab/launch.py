"""Keep both local processes attached to one terminal, with no reload workers."""

import argparse
import os
import shutil
import socket
import subprocess
import sys
import time

from .models import registry
from .paths import ROOT

API, UI = int(os.environ.get("LAB_API_PORT", 8000)), int(os.environ.get("LAB_UI_PORT", 5173))


def commands(mode, open_browser=True):
    jobs = {}
    if mode in ("api", "all"):
        jobs[API] = (
            [
                sys.executable,
                "-m",
                "uvicorn",
                "lab.api:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(API),
                "--ws-max-size",
                "1048576",
                # One line per request buries everything worth reading. The pages ask for news
                # every few seconds, so the terminal fills with 200 OK and a real error scrolls
                # away before anybody sees it. Warnings, errors and the startup lines stay.
                "--no-access-log",
            ],
            ROOT,
        )
    if mode in ("ui", "all"):
        node = shutil.which("node")
        script = ROOT / "web/node_modules/vite/bin/vite.js"
        if not node or not script.exists():
            raise SystemExit("Install Node and run ./start.sh setup")
        jobs[UI] = (
            [node, str(script)] + (["--open"] if open_browser else []),
            ROOT / "web",
        )
    return jobs


def ready(port, child, seconds=40):
    """Wait until something answers on a port, or the thing that should be answering has stopped."""
    until = time.time() + seconds
    while time.time() < until:
        if child.poll() is not None:
            return False
        with socket.socket() as s:
            s.settimeout(0.3)
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return True
        time.sleep(0.15)
    return False


def launch(mode, open_browser):
    jobs = commands(mode, open_browser)
    for port in jobs:
        with socket.socket() as s:
            s.settimeout(0.4)
            if s.connect_ex(("127.0.0.1", port)) == 0:
                raise SystemExit(
                    f"Port {port} is in use. Choose only the missing service."
                )
    children = []
    try:
        # The API first, and then wait until it actually answers. Started together, the page is
        # served before the API is listening, the first requests it makes are refused, and the
        # terminal fills with proxy errors that look like a broken lab and are only a race.
        for port in sorted(jobs, key=lambda p: p != API):
            args, cwd = jobs[port]
            children.append(subprocess.Popen(args, cwd=cwd))
            if port == API and len(jobs) > 1:
                ready(port, children[-1])
        while all(p.poll() is None for p in children):
            time.sleep(0.35)
        return next(p.returncode for p in children if p.returncode is not None)
    except KeyboardInterrupt:
        return 0
    finally:
        for proc in children:
            if proc.poll() is None:
                proc.terminate()
        for proc in children:
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["api", "ui", "all", "status"])
    parser.add_argument("--no-open", action="store_true")
    args = parser.parse_args()
    if args.mode == "status":
        for item in registry():
            print(
                item["id"],
                item["kind"],
                "ready" if item["ready"] else "missing",
                item["revision"],
            )
    else:
        sys.exit(launch(args.mode, not args.no_open))
