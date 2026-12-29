"""Background work. Model jobs wait in a queue and run one at a time, each in its own process so
its memory is always returned. Downloads have their own queue, so they never hold up a model.
"""

import json
import os
import re
import subprocess
import threading
import time
import uuid
from collections import deque
from datetime import UTC, datetime

import psutil

from . import runs, store
from .models import registry
from .paths import ROOT, STATE
from .pipelines import command, promise

JOBS = STATE / "jobs"
LIVE = ("queued", "running", "stopping")
state = threading.Condition()
queues = dict(model=deque(), download=deque())
current = {}  # lane -> dict(job, process)
workers = {}


def save(job):
    store.write(JOBS / (job["id"] + ".json"), json.dumps(job, indent=2))


def start(name, values, experiment=None):
    return batch([dict(pipeline=name, values=values)], experiment)[0]


def planned(items, experiment=None):
    """Check a list of jobs in order. A later one may use what an earlier one will make."""
    ready, promised, makers = [], {}, {}
    for n, item in enumerate(items):
        values = item["values"]
        spec, args = command(item["pipeline"], values, experiment, promised)
        used = {values.get(k) for k in ("model", "adapter", "teacher", "teacher-adapter")}
        ready.append((item, spec, args, sorted({makers[u] for u in used & makers.keys()})))
        if values.get("out") and len(items) > 1:
            models = {m["id"]: m for m in registry()} | promised
            if made := promise(item["pipeline"], values, models):
                promised[made["id"]] = made
                makers[values["out"]] = n
    return ready


def batch(items, experiment=None):
    """Check every request first, so a mistake in one cannot leave half of them queued."""
    ready = planned(items, experiment)
    names = [i["values"]["out"] for i in items if i["values"].get("out")]
    waiting = [q["job"]["values"].get("out") for lane in queues.values() for q in lane]
    if len(set(names)) < len(names) or set(names) & set(waiting):
        raise ValueError("Two jobs would save under the same name")
    out = []
    for item, spec, args, after in ready:
        job = dict(id=uuid.uuid4().hex, pipeline=spec["id"], name=spec["name"], values=item["values"],
                   experiment=experiment, command=args[2:], after=[out[i]["id"] for i in after],
                   status="queued", created=datetime.now(UTC).isoformat(),
                   lane="download" if spec["module"] == "hub" else "model")  # fmt: skip
        save(job)
        with state:
            queues[job["lane"]].append(dict(job=job, args=args))
            if job["lane"] not in workers:
                workers[job["lane"]] = threading.Thread(target=work, args=(job["lane"],), daemon=True)
                workers[job["lane"]].start()
            state.notify_all()
        out.append(dict(job))
    return out


def work(lane):
    while True:
        with state:
            state.wait_for(lambda: queues[lane])
            item = queues[lane].popleft()
            current[lane] = dict(job=item["job"], process=None)
        try:
            run(lane, item["job"], item["args"])
        except Exception as e:  # The queue must survive anything one job does.
            item["job"].update(status="failed", error=str(e)[:400])
            save(item["job"])
        finally:
            with state:
                current.pop(lane, None)
                state.notify_all()


def unmet(job):
    """The first job this one waited for that did not finish."""
    for key in job.get("after") or []:
        before = json.loads((JOBS / f"{key}.json").read_bytes())
        if before["status"] != "complete":
            return before
    return None


def run(lane, job, args):
    if job["status"] != "stopping" and (before := unmet(job)):
        job.update(status="skipped", error=f"It needs the result of {before['name']}, which did not finish")
        return save(job)
    if lane == "model":
        # A chat that is answering finishes first.
        while not runs.lock.acquire(timeout=0.5):
            if job["status"] == "stopping":
                break
    held = lane == "model" and job["status"] != "stopping"
    try:
        if job["status"] == "stopping":
            job["status"] = "stopped"
            save(job)
            return
        if held:
            runs.engine.clear()
        began = time.monotonic()
        with (JOBS / (job["id"] + ".log")).open("wb") as log:
            env = {**os.environ, "PYTHONUTF8": "1", "HF_HUB_DISABLE_PROGRESS_BARS": "1"}
            process = subprocess.Popen(args, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, env=env)
            with state:
                current[lane]["process"] = process
                late = job["status"] == "stopping"
                if not late:
                    job.update(status="running", started=datetime.now(UTC).isoformat())
            save(job)
            if late:
                end(process)
            code = process.wait()
        job["seconds"], job["exit_code"] = round(time.monotonic() - began), code
        job["status"] = "stopped" if job["status"] == "stopping" else "complete" if code == 0 else "failed"
        save(job)
    finally:
        if held:
            runs.lock.release()


def end(process):
    try:
        parent = psutil.Process(process.pid)
        family = [*parent.children(recursive=True), parent]
    except psutil.NoSuchProcess:
        return
    for p in family:
        try:
            p.terminate()
        except psutil.NoSuchProcess:
            pass


def stop(job_id):
    with state:
        for lane in queues.values():
            for item in list(lane):
                if item["job"]["id"] == job_id:
                    lane.remove(item)
                    item["job"]["status"] = "stopped"
                    save(item["job"])
                    return
        live = next((c for c in current.values() if c["job"]["id"] == job_id), None)
        if not live:
            raise KeyError(job_id)
        live["job"]["status"] = "stopping"
        process = live["process"]
    if process:
        end(process)


def tail(job_id, size=12000):
    path = JOBS / (job_id + ".log")
    if not path.exists():
        return ""
    with path.open("rb") as f:
        f.seek(max(0, path.stat().st_size - size))
        text = f.read().decode("utf8", "replace")
    # Progress bars redraw one line. Keep only what a terminal would still show.
    return "\n".join(line.rsplit("\r", 1)[-1] for line in text.replace("\r\n", "\n").split("\n"))


def progress(job_id):
    """The last 'n/total' a job printed."""
    found = re.findall(r"(?:^|\s)(\d+)/(\d+)(?=\s|$)", tail(job_id, 3000), re.M)
    done, total = map(int, found[-1]) if found else (0, 0)
    return round(done / total, 3) if total and done <= total else None


def listing(experiment=None, everywhere=True, limit=60):
    if not JOBS.is_dir():
        return []
    with state:
        live = {c["job"]["id"]: dict(c["job"]) for c in current.values()}
        live |= {i["job"]["id"]: dict(i["job"]) for lane in queues.values() for i in lane}
    files = [f for f in JOBS.glob("*.json") if re.fullmatch(r"[a-f0-9]{32}", f.stem)]
    rows = []
    for f in sorted(files, key=lambda p: p.stat().st_mtime_ns, reverse=True):
        row = live.get(f.stem) or json.loads(f.read_bytes())
        if not everywhere and row.get("experiment") != experiment:
            continue
        if row["status"] in LIVE and row["id"] not in live:
            row["status"] = "interrupted"  # The lab was closed while this was waiting or running.
        if row["status"] == "running":
            row["progress"] = progress(row["id"])
        if row["status"] == "failed":
            lines = [x for x in tail(row["id"], 3000).splitlines() if x.strip()]
            row["error"] = (row.get("error") or (lines[-1] if lines else "No output"))[:300]
        rows.append(row)
        if len(rows) >= limit:
            break
    return sorted(rows, key=lambda r: r["created"], reverse=True)
