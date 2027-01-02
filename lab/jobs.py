"""Background work. Model jobs wait in a queue and run one at a time, each in its own process so
its memory is always returned. Downloads and work that only reads files have their own queues, so they
never hold up a model. Producers call `batch`, one worker thread per place in a lane takes the jobs.
"""

import json
import os
import re
import shutil
import subprocess
import threading
import time
import uuid
from collections import Counter, deque
from datetime import UTC, datetime

import psutil

from . import cloud, events, folders, guard, runs, savepoints, store
from .models import ADAPTERS, MODELS, registry
from .paths import ROOT, STATE
from .pipelines import command, promise

JOBS = STATE / "jobs"
LIVE = ("queued", "running", "stopping")
state = threading.Condition()
# How many jobs of each kind run at once. One needs the graphics card, the others only read and write files, or
# wait for a rented computer.
LANES = dict(model=1, download=2, files=2, cloud=4)
# How many may wait in one lane. A queue with no end is not a queue: a script or an agent that
# asks for too much would fill the disk with plans nobody reads and push the real work behind
# them. Refusing the thousandth is honest and recoverable; accepting it quietly is neither.
WAITING = 500
queues = {lane: deque() for lane in LANES}
live = {}  # job ID -> dict(job, process), for jobs a worker has taken
workers = {}  # lane -> its threads


def save(job):
    store.write(JOBS / (job["id"] + ".json"), json.dumps(job, indent=2))
    events.publish("jobs", job["id"], job=dict(job))


def read(job_id):
    if not re.fullmatch(r"[a-f0-9]{32}", job_id):
        raise KeyError(job_id)
    try:
        job = json.loads((JOBS / (job_id + ".json")).read_bytes())
    except FileNotFoundError:
        raise KeyError(job_id) from None
    with state:
        if job["status"] in LIVE and job_id not in busy_ids():
            job["status"] = "interrupted"
    return job


def recover():
    """After a restart: say which jobs were cut off, and remove what they left half-finished."""
    for file in JOBS.glob("*.json") if JOBS.is_dir() else []:
        try:
            job = json.loads(file.read_bytes())
        except ValueError:
            continue
        if job.get("status") in LIVE and not (job.get("lab") and psutil.pid_exists(job["lab"])):
            job.update(status="interrupted", error="The lab was closed before this finished" + (
                ". It may still run in the cloud. Start again finds it and brings the result back" if job.get("cloud") else ""))
            store.write(file, json.dumps(job, indent=2))
    removed = []
    for root in [MODELS, ADAPTERS, *(home / kind for home in store.folders().values() for kind in ("models", "adapters"))]:
        for folder in root.glob(".*"):
            # The name ends with the process that was writing it. A process that still runs keeps its folder.
            found = re.fullmatch(r"\.[a-f0-9]{32}\.(\d+)(-work)?", folder.name)
            if found and folder.is_dir() and not psutil.pid_exists(int(found[1])):
                if folders.waiting(folder):
                    continue  # A finished model. It gets its name, or keeps waiting for it.
                shutil.rmtree(folder, ignore_errors=True)
                removed.append(str(folder))
    savepoints.clean()
    return removed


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


def busy_ids():
    """Jobs that are not finished. Call it while holding `state`."""
    return {i["job"]["id"] for lane in queues.values() for i in lane} | live.keys()


def batch(items, experiment=None):
    """Check every request first, so a mistake in one cannot leave half of them queued."""
    ready = planned(items, experiment)
    for item in items:
        if item.get("cloud") is not None:
            cloud.allow(item, experiment)
    names = [i["values"]["out"] for i in items if i["values"].get("out")]
    out, entries = [], []
    for item, spec, args, after in ready:
        job = dict(id=uuid.uuid4().hex, pipeline=spec["id"], name=spec["name"], values=item["values"],
                   experiment=experiment, command=args[2:], after=[out[i]["id"] for i in after],
                   status="queued", created=datetime.now(UTC).isoformat(), lab=os.getpid(),
                   lane=lane_of(spec))  # fmt: skip
        if item.get("cloud") is not None:
            args = [*args[:2], "-m", "lab.cloud", "run", f"--job={job['id']}"]
            job.update(lane="cloud", cloud=item["cloud"], command=args[2:])
        entries.append(dict(job=job, args=args))
        out.append(dict(job))
    with state:
        open_ = [i["job"] for lane in queues.values() for i in lane] + [c["job"] for c in live.values()]
        if len(set(names)) < len(names) or set(names) & {j["values"].get("out") for j in open_}:
            raise ValueError("Two jobs would save under the same name")
        for job in out:
            if job["lane"] != "model" and any(j["pipeline"] == job["pipeline"] and j["values"] == job["values"] for j in open_):
                raise ValueError(f"{job['name']} is already waiting or running for this model")
        # Checked before anything is written, so a plan that is too big leaves nothing behind.
        for lane, n in Counter(e["job"]["lane"] for e in entries).items():
            if len(queues[lane]) + n > WAITING:
                raise ValueError(
                    f"{len(queues[lane])} jobs are already waiting to use the {lane} lane, and {WAITING} is as many "
                    "as it holds. Let some finish, or stop the ones you no longer want, and ask again")  # fmt: skip
        for entry in entries:
            save(entry["job"])  # All of them first. A full disk must not leave half a plan in the queue.
        for entry in entries:
            lane = entry["job"]["lane"]
            queues[lane].append(entry)
            crew = workers.setdefault(lane, [])
            while len(crew) < LANES[lane]:
                crew.append(threading.Thread(target=work, args=(lane,), daemon=True, name=f"lab-{lane}-{len(crew)}"))
                crew[-1].start()
        state.notify_all()
    return out


def again(job_id):
    """Start a job that did not finish once more, with the same settings. They are checked again first."""
    job = read(job_id)
    if job["status"] not in ("failed", "stopped", "skipped", "interrupted"):
        raise ValueError("Only a job that did not finish can be started again")
    return batch([dict(pipeline=job["pipeline"], values=job["values"], cloud=job.get("cloud"))], job.get("experiment"))[0]


def lane_of(spec):
    if spec["module"] == "hub" or spec["id"] == "install":
        return "download"
    return "files" if spec["id"] in ("protect", "copy", "handover") else "model"


def pick(lane):
    """The first waiting job that may start now. It waits for the jobs it builds on, also in another lane, and
    for a move of the same model."""
    open_ = busy_ids()
    touched = [(c["job"]["values"].get("model"), c["job"]["pipeline"]) for c in live.values()]
    for item in queues[lane]:
        job = item["job"]
        mine = job["values"].get("model")
        if open_ & set(job.get("after") or []):
            continue
        if any(mine == m and "move" in (p, job["pipeline"]) for m, p in touched if m):
            continue
        return item
    return None


def work(lane):
    while True:
        with state:
            state.wait_for(lambda: pick(lane))
            item = pick(lane)
            queues[lane].remove(item)
            live[item["job"]["id"]] = dict(job=item["job"], process=None)
        try:
            run(lane, item["job"], item["args"])
        except Exception as e:  # The queue must survive anything one job does.
            item["job"].update(status="failed", error=str(e)[:400])
            try:
                save(item["job"])
            except OSError as full:  # For example no space left. The next job may still work.
                print("jobs:", full, flush=True)
        finally:
            with state:
                live.pop(item["job"]["id"], None)
                state.notify_all()
            events.publish("models")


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
    held = False
    # A chat that is answering finishes first.
    while lane == "model" and not held and job["status"] != "stopping":
        held = runs.lock.acquire(timeout=0.5)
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
            guard.tie(process)  # Work that nobody watches any more must not keep the graphics card.
            with state:
                live[job["id"]]["process"] = process
                late = job["status"] == "stopping"
                if not late:
                    job.update(status="running", started=datetime.now(UTC).isoformat())
            save(job)
            if late:
                end(process)
            code = process.wait()
        job["seconds"], job["exit_code"] = round(time.monotonic() - began), code
        job["status"] = "stopped" if job["status"] == "stopping" else "complete" if code == 0 else "failed"
        if job["status"] == "complete" and (checks := curve(job["id"])["validation"]):
            job["loss"] = min(p["loss"] for p in checks)  # So that several runs can be compared at a glance.
        save(job)
    finally:
        if held:
            runs.lock.release()


def end(process):
    """Stop a program and everything it started."""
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
    late = psutil.wait_procs(family[:-1], timeout=5)[1]
    try:
        # Not with psutil: on Linux whoever waits first takes the exit code, and the job would record 0.
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        late.append(parent)
    for p in late:  # It ignored the polite request.
        try:
            p.kill()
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
                    state.notify_all()  # Jobs that waited for this one can be skipped now.
                    return
        if job_id not in live:
            raise KeyError(job_id)
        job, process = live[job_id]["job"], live[job_id]["process"]
    if job["lane"] == "cloud":
        cloud.stop(job_id)  # First, and only then forget it. A rented computer that nobody watches costs money.
    with state:
        if job_id not in live:
            return  # It ended by itself in the meantime.
        job["status"] = "stopping"
    events.publish("jobs", job_id, job=dict(job))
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


def curve(job_id, points=160):
    """The training loss as a line to draw, read from the log. `x` counts examples over all epochs.

    Long runs are averaged into `points` steps. The checks after each epoch are kept one by one.
    """
    path, train, held, at = JOBS / (job_id + ".log"), {}, [], 0
    if path.exists():
        with path.open(encoding="utf8", errors="replace") as log:
            for line in log:
                if m := re.match(r"epoch (\d+)/\d+ example (\d+)/(\d+) loss ([\d.]+)", line):
                    at = (int(m[1]) - 1) * int(m[3]) + int(m[2])
                    train[at] = float(m[4])  # A continued run repeats a few steps. The later one counts.
                elif m := re.match(r"validation loss ([\d.]+)", line):
                    held.append(dict(x=at, loss=float(m[1])))
    rows = sorted(train.items())
    size = max(1, -(-len(rows) // points))
    groups = [rows[i : i + size] for i in range(0, len(rows), size)]
    return dict(train=[dict(x=g[-1][0], loss=round(sum(v for _, v in g) / len(g), 4)) for g in groups],
                validation=held, averaged=size)  # fmt: skip


def log_size(job_id):
    try:
        return (JOBS / (job_id + ".log")).stat().st_size
    except OSError:
        return 0


def running():
    """The jobs at work right now, with how far they are and how long they have been silent."""
    with state:
        now = [dict(c["job"]) for c in live.values()]
    return [measured(j) for j in now if j["status"] in ("running", "stopping")]


def measured(job):
    try:
        quiet = max(0, round(time.time() - (JOBS / (job["id"] + ".log")).stat().st_mtime))
    except OSError:
        quiet = 0
    return dict(job, progress=progress(job["id"]), quiet=quiet)


def progress(job_id):
    """The last 'n/total' a job printed."""
    found = re.findall(r"(?:^|\s)(\d+)/(\d+)(?=\s|$)", tail(job_id, 3000), re.M)
    done, total = map(int, found[-1]) if found else (0, 0)
    return round(done / total, 3) if total and done <= total else None


def listing(experiment=None, everywhere=True, limit=60):
    if not JOBS.is_dir():
        return []
    with state:
        now = {k: dict(c["job"]) for k, c in live.items()}
        now |= {i["job"]["id"]: dict(i["job"]) for lane in queues.values() for i in lane}
    files = [f for f in JOBS.glob("*.json") if re.fullmatch(r"[a-f0-9]{32}", f.stem)]
    rows = []
    for f in sorted(files, key=lambda p: p.stat().st_mtime_ns, reverse=True):
        try:
            row = now.get(f.stem) or json.loads(f.read_bytes())
        except ValueError:
            continue  # Damaged by a crash or a full disk. The others are still readable.
        if not everywhere and row.get("experiment") != experiment:
            continue
        if row["status"] in LIVE and row["id"] not in now:
            row["status"] = "interrupted"  # The lab was closed while this was waiting or running.
        if row["status"] == "running":
            row = measured(row)
        if row["status"] == "failed":
            lines = [x for x in tail(row["id"], 3000).splitlines() if x.strip()]
            row["error"] = (row.get("error") or (lines[-1] if lines else "No output"))[:300]
        rows.append(row)
        if len(rows) >= limit:
            break
    return sorted(rows, key=lambda r: r["created"], reverse=True)
