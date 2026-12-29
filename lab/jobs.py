"""One background pipeline at a time, in its own process so GPU memory is always returned."""

import json
import os
import re
import subprocess
import threading
import time
import uuid
from datetime import UTC, datetime

import psutil

from . import runs
from .download import ROOT
from .pipelines import command

JOBS = ROOT / "runs" / "jobs"
current = {}
guard = threading.Lock()


def save(job):
    path = JOBS / (job["id"] + ".json")
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(job, indent=2), encoding="utf8")
    os.replace(tmp, path)


def start(name, values):
    spec, args = command(name, values)
    with guard:
        if current:
            raise RuntimeError("Another job is running. Wait for it or stop it.")
        if not runs.lock.acquire(False):
            raise RuntimeError("A chat is using the model. Try again when it finishes.")
        try:
            runs.engine.clear()
            JOBS.mkdir(parents=True, exist_ok=True)
            job = dict(id=uuid.uuid4().hex, pipeline=name, name=spec["name"], values=values,
                       command=args[2:], status="running",
                       created=datetime.now(UTC).isoformat())  # fmt: skip
            log = (JOBS / (job["id"] + ".log")).open("wb")
            process = subprocess.Popen(
                args, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                env={**os.environ, "PYTHONUTF8": "1", "HF_HUB_DISABLE_PROGRESS_BARS": "1"},
            )  # fmt: skip
            save(job)
            current.update(job=job, process=process)
        except BaseException:
            runs.lock.release()
            raise
    threading.Thread(target=watch, args=(job, process, log), daemon=True).start()
    return job


def watch(job, process, log):
    began = time.monotonic()
    try:
        code = process.wait()
        log.close()
        job["seconds"] = round(time.monotonic() - began)
        if job["status"] != "stopping":
            job["status"] = "complete" if code == 0 else "failed"
        else:
            job["status"] = "stopped"
        job["exit_code"] = code
        save(job)
    finally:
        current.clear()
        runs.lock.release()


def stop(job_id):
    if not current or current["job"]["id"] != job_id:
        raise KeyError(job_id)
    current["job"]["status"] = "stopping"
    try:
        parent = psutil.Process(current["process"].pid)
        family = [*parent.children(recursive=True), parent]
    except psutil.NoSuchProcess:
        return
    for p in family:
        try:
            p.terminate()
        except psutil.NoSuchProcess:
            pass


def tail(job_id, size=12000):
    path = JOBS / (job_id + ".log")
    if not path.exists():
        return ""
    with path.open("rb") as f:
        f.seek(max(0, path.stat().st_size - size))
        text = f.read().decode("utf8", "replace")
    # Progress bars redraw one line. Keep only what a terminal would still show.
    return "\n".join(line.rsplit("\r", 1)[-1] for line in text.replace("\r\n", "\n").split("\n"))


def listing():
    if not JOBS.is_dir():
        return []
    files = [f for f in JOBS.glob("*.json") if re.fullmatch(r"[a-f0-9]{32}", f.stem)]
    files = sorted(files, key=lambda p: p.stat().st_mtime_ns, reverse=True)[:30]
    live = current.get("job", {}).get("id")
    rows = [json.loads(f.read_bytes()) for f in files]
    for row in rows:
        if row["status"] in ("running", "stopping") and row["id"] != live:
            row["status"] = "interrupted"
    return sorted(rows, key=lambda r: r["created"], reverse=True)
