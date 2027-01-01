"""Keep both local processes attached to one terminal, with no reload workers."""

import argparse
import os
import shutil
import socket
import subprocess
import sys
import time

import psutil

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


def holding(port):
    """(pid, how it was started) for whatever is listening on a port, or None."""
    for proc in psutil.process_iter(["pid", "name"]):
        try:
            for conn in proc.net_connections(kind="inet"):
                if conn.status == psutil.CONN_LISTEN and conn.laddr.port == port:
                    return proc.pid, " ".join(proc.cmdline()[:4])
        except (psutil.AccessDenied, psutil.NoSuchProcess, psutil.ZombieProcess):
            continue
    return None


def stop(ports=(API, UI)):
    """Stop the lab. Asks first, waits, and only then insists.

    A lab left listening is the usual reason the next start refuses, and until now the only way
    out was to find the process yourself. It stops what it started and nothing else: a port is
    only acted on when something is actually listening on it.
    """
    stopped = []
    for port in ports:
        found = holding(port)
        if not found:
            print(f"Port {port}: nothing is listening")
            continue
        pid, how = found
        try:
            proc = psutil.Process(pid)
            proc.terminate()
            try:
                proc.wait(timeout=8)
            except psutil.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)
            print(f"Port {port}: stopped {pid} ({how})")
            stopped.append(port)
        except psutil.NoSuchProcess:
            print(f"Port {port}: {pid} had already gone")
        except psutil.AccessDenied:
            print(f"Port {port}: {pid} belongs to somebody else and was left alone", file=sys.stderr)
    for port in ports:
        if holding(port):
            print(f"Port {port} is still held. Close whatever owns it and try again.", file=sys.stderr)
            return 1
    return 0


def launch(mode, open_browser):
    jobs = commands(mode, open_browser)
    for port in jobs:
        with socket.socket() as s:
            s.settimeout(0.4)
            if s.connect_ex(("127.0.0.1", port)) == 0:
                raise SystemExit(
                    f"Port {port} is already in use. Run ./start.sh stop to stop the lab, "
                    "or choose only the part that is missing."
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
    parser.add_argument("mode", choices=["api", "ui", "all", "status", "stop"])
    parser.add_argument("--no-open", action="store_true")
    args = parser.parse_args()
    if args.mode == "stop":
        sys.exit(stop())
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
