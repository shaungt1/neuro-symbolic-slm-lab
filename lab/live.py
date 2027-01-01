"""The answer that is being written right now. It belongs to the lab, not to the page that asked for it.

A page can be refreshed or closed while a model answers. The work goes on, and a page that comes back hears
everything from the beginning and then follows along. The newest work is kept until the next one starts, so a page
that comes back a moment too late still gets the end.

Only one exists at a time, because one model request runs at a time (`runs.lock`). What is remembered is limited by
the longest answer a request may ask for: the pieces of text of one answer are joined into one entry.
"""

import threading
import uuid

from . import runs

KEEP_GOING = ("chat",)  # Everything else has no place to come back to, so it ends with its page.
_guard = threading.Lock()
_current = None


class Work:
    def __init__(self, req):
        self.id, self.req, self.stop = uuid.uuid4().hex, req, threading.Event()
        self.log, self.last, self.followers, self.done = [], {}, [], False
        self.guard = threading.Lock()

    def put(self, event):
        """Remember an event and hand it to every page that follows. Called from the threads of the models."""
        with self.guard:
            index = event.get("index")
            before = self.last.get(index)
            if event["type"] == "delta" and before is not None and self.log[before]["type"] == "delta":
                self.log[before] = dict(event, text=self.log[before]["text"] + event["text"])
            else:
                self.last[index] = len(self.log)
                self.log.append(event)
            self.done = self.done or event["type"] == "done"
            for follower in list(self.followers):
                loop, queue = follower
                try:
                    loop.call_soon_threadsafe(queue.put_nowait, event)
                except RuntimeError:  # That page is gone and its loop is closed.
                    self.followers.remove(follower)

    def follow(self, loop, queue):
        """Everything until now, and from here on every new event in `queue`. Nothing is missed and nothing comes twice."""
        with self.guard:
            self.followers.append((loop, queue))
            return list(self.log)

    def leave(self, queue):
        with self.guard:
            self.followers = [f for f in self.followers if f[1] is not queue]

    def run(self):
        try:
            runs.execute(self.req, self.stop, self.put)
        finally:
            self.put(dict(type="done"))


def start(req):
    global _current
    with _guard:
        if _current and not _current.done:
            raise ValueError("A model is busy. Try again when the current work ends.")
        work = _current = Work(req)
    threading.Thread(target=work.run, daemon=True, name="lab-answer").start()
    return work


def find(ident):
    with _guard:
        work = _current
    if not work or work.id != ident:
        raise ValueError("This answer has ended. Open the chat again to read it.")
    return work


def writing(experiment=None):
    """The chat answer that is being written for this experiment, if there is one."""
    with _guard:
        work = _current
    if work and not work.done and work.req.op == "chat" and work.req.experiment == experiment:
        return dict(id=work.id, request=work.req.model_dump())
    return None
