"""News from the lab to every open page, over one connection. Publish and subscribe.

Whatever changes publishes a short note: a job moved on, a model was loaded, a file of an experiment was edited.
Each open page is a listener. For every subject a listener keeps only the newest note, so a page that is slow or
asleep can never make the lab use more memory, and it still ends up with the right state.

News says what changed. It is never the only copy of anything: a page that missed some reads the state again.
"""

import asyncio
import threading
import time

from . import paths

SUBJECTS = ("jobs", "models", "experiments", "bulk", "log")
_guard = threading.Lock()
_listeners = set()
_watch = None


class Listener:
    def __init__(self, loop):
        self.loop, self.news, self.logs = loop, {}, {}
        self.wake, self.guard = asyncio.Event(), threading.Lock()

    def put(self, subject, key, data):
        with self.guard:
            self.news[(subject, key)] = dict(type=subject, key=key, **data)
        try:
            self.loop.call_soon_threadsafe(self.wake.set)
        except RuntimeError:
            close(self)  # The page is gone and its loop is closed.

    async def take(self):
        await self.wake.wait()
        self.wake.clear()
        with self.guard:
            found, self.news = list(self.news.values()), {}
        return found


def listen(loop):
    global _watch
    listener = Listener(loop)
    with _guard:
        _listeners.add(listener)
        if _watch is None or not _watch.is_alive():
            _watch = threading.Thread(target=watch, daemon=True, name="lab-news")
            _watch.start()
    return listener


def close(listener):
    with _guard:
        _listeners.discard(listener)


def publish(subject, key="", **data):
    """Tell every page. Safe from any thread, and it never waits."""
    with _guard:
        now = list(_listeners)
    for listener in now:
        listener.put(subject, key, data)


# --- What nobody announces: progress of running jobs, log files, and changes made outside the app


def fingerprints():
    """{(subject, key): stamp} of the files that an agent or a terminal command may change."""
    out = {}
    for file in paths.EXPERIMENTS.glob("exp-*/experiment.yaml"):
        out[("experiments", "EXP-" + file.parent.name.split("-")[1])] = file.stat().st_mtime_ns
        for kind in ("models", "adapters", "tests"):
            folder = file.parent / kind
            if folder.is_dir():
                subject = "experiments" if kind == "tests" else "models"
                out[(subject, f"{file.parent.name}/{kind}")] = folder.stat().st_mtime_ns
    return out


def watch(pause=1.0):
    """Runs only while a page is open."""
    global _watch
    from . import jobs

    seen, before, turn = {}, None, 0
    while True:
        with _guard:
            now = list(_listeners)
            if not now:
                _watch = None
                return
        try:
            for job in jobs.running():
                state = (job["status"], job.get("progress"), job.get("quiet", 0) // 60)
                if seen.get(job["id"]) != state:
                    seen[job["id"]] = state
                    publish("jobs", job["id"], job=job)
            for listener in now:
                for ident, size in list(listener.logs.items()):
                    if (new := jobs.log_size(ident)) != size:
                        listener.logs[ident] = new
                        listener.put("log", ident, dict(text=jobs.tail(ident)))
            if turn % 3 == 0:
                after = fingerprints()
                for (subject, key), stamp in after.items():
                    if before is not None and before.get((subject, key)) != stamp:
                        publish(subject, key.split("/")[0])
                if before is not None and before.keys() - after.keys():
                    publish("experiments")
                    publish("models")
                before = after
        except Exception as e:  # A file that is being written right now must not end the news.
            print("news:", str(e)[:200], flush=True)
        turn += 1
        time.sleep(pause)
