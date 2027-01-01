"""An answer survives a page that goes away, and conversations are put together from the saved answers."""

import json
import threading
import time

import pytest
from fastapi.testclient import TestClient

from lab import chats, live, runs, store
from lab.api import app

client = TestClient(app)
A, B = "a" * 16, "b" * 16


class Slow:
    """Says one word, waits until the test lets it go on, and says another."""

    loaded = ()

    def __init__(self):
        self.go, self.said = threading.Event(), threading.Event()

    def prepare(self, target, keep=()):
        self.loaded = [target]

    def together(self, targets):
        return [[i] for i in range(len(targets))]

    def generate(self, target, messages, sampling, stop, emit):
        emit("one ")
        self.said.set()
        while not self.go.wait(0.02) and not stop.is_set():
            pass
        emit("two")
        return {"input_tokens": 3, "output_tokens": 2, "device_map": {}}


@pytest.fixture
def slow(monkeypatch, tmp_path):
    engine = Slow()
    monkeypatch.setattr(runs, "RUNS", tmp_path)
    monkeypatch.setattr(runs, "resolve", lambda target: {"revision": "stub"})
    monkeypatch.setattr(runs, "engine", engine)
    monkeypatch.setattr(live, "_current", None)
    return engine


@pytest.fixture(autouse=True)
def tidy():
    """The test experiment is shared with other tests, so nothing stays behind in it."""
    yield
    home = store.folder("EXP-001")
    for place in (home / "runs", home / "trash"):
        for f in place.glob("*.json"):
            f.unlink()


def until(ready, what, seconds=10):
    end = time.time() + seconds
    while not ready():
        assert time.time() < end, what
        time.sleep(0.02)


def everything(ws):
    out = []
    while not out or out[-1]["type"] not in ("done", "error"):
        out.append(ws.receive_json())
    return out


def words(events):
    return "".join(e["text"] for e in events if e["type"] == "delta")


def saved(name, turn, prompt, at, answer="Yes", number=None, model="e4b", index=0):
    group = (number or format(abs(hash((name, turn, at))) % 16**12, "012x")).rjust(32, "0")
    run = dict(id=f"{group}-{index}", index=index, created=f"2026-01-01T00:00:{at:02d}+00:00", answer=answer, status="complete",
               trace=[], metrics={}, target=dict(model=model), request=dict(prompt=prompt, conversation=name, turn=turn))  # fmt: skip
    store.write(store.folder("EXP-001") / "runs" / f"{run['id']}.json", json.dumps(run))
    return group


def test_an_answer_goes_on_without_its_page_and_can_be_followed_again(slow):
    ask = dict(op="chat", experiment="EXP-001", prompt="Count", conversation=A, turn=0)
    with client.websocket_connect("/api/ws") as ws:
        ws.send_json(ask)
        while ws.receive_json()["type"] != "delta":
            pass
    now = client.get("/api/chats/writing?experiment=EXP-001").json()["writing"]
    assert now["request"]["prompt"] == "Count" and now["request"]["conversation"] == A
    assert client.get("/api/chats/writing").json()["writing"] is None, "another place must not see it"
    opened = client.get(f"/api/chats/{A}?experiment=EXP-001").json()
    assert opened["turns"] == [] and opened["writing"]["id"] == now["id"]
    with client.websocket_connect("/api/ws") as ws:
        ws.send_json(dict(op="follow", id=now["id"]))
        first = ws.receive_json()
        assert first["type"] == "start"
        slow.go.set()
        events = [first, *everything(ws)]
    assert words(events) == "one two" and events[-1]["type"] == "done"
    assert client.get("/api/chats/writing?experiment=EXP-001").json()["writing"] is None
    turns = client.get(f"/api/chats/{A}?experiment=EXP-001").json()["turns"]
    assert [t["prompt"] for t in turns] == ["Count"] and turns[0]["results"][0]["answer"] == "one two"


def test_a_page_that_comes_back_after_the_end_still_gets_the_whole_answer(slow):
    slow.go.set()
    work = live.start(runs.Request(op="chat", prompt="Count", conversation=A, turn=0))
    until(lambda: work.done, "the answer never ended")
    with client.websocket_connect("/api/ws") as ws:
        ws.send_json(dict(op="follow", id=work.id))
        events = everything(ws)
    assert words(events) == "one two" and len([e for e in events if e["type"] == "delta"]) == 1, "pieces are joined"


def test_a_page_that_came_back_can_stop_the_answer(slow):
    work = live.start(runs.Request(op="chat", prompt="Count", conversation=A, turn=0))
    assert slow.said.wait(10)
    with client.websocket_connect("/api/ws") as ws:
        ws.send_json(dict(op="follow", id=work.id))
        ws.send_json(dict(op="cancel"))
        events = everything(ws)
    assert next(e for e in events if e["type"] == "result")["run"]["status"] == "cancelled"


def test_only_one_answer_is_written_at_a_time(slow):
    work = live.start(runs.Request(op="chat", prompt="Count"))
    with client.websocket_connect("/api/ws") as ws:
        ws.send_json(dict(op="chat", prompt="Another"))
        assert "busy" in everything(ws)[-1]["message"]
    slow.go.set()
    until(lambda: work.done, "the answer never ended")
    with client.websocket_connect("/api/ws") as ws:
        ws.send_json(dict(op="follow", id="nothing"))
        assert "has ended" in everything(ws)[-1]["message"]


def test_work_without_a_place_to_come_back_to_ends_with_its_page(monkeypatch):
    ended = threading.Event()

    def execute(req, stop, send):
        send(dict(type="progress", done=0, total=1, label="Measuring"))
        if stop.wait(10):
            ended.set()

    monkeypatch.setattr(runs, "execute", execute)
    monkeypatch.setattr(live, "_current", None)
    with client.websocket_connect("/api/ws") as ws:
        ws.send_json(dict(op="scan"))
        assert ws.receive_json()["type"] == "progress"
    assert ended.wait(5), "a measurement nobody waits for must stop"


def test_a_conversation_is_put_together_from_its_answers():
    first = saved(A, 0, "First", 1)
    saved(A, 1, "Second", 2)
    saved(A, 2, "Third", 3)
    saved(A, 1, "Second, better", 4)  # Edited and asked again: the old second and third leave the screen.
    saved(B, 0, "Elsewhere", 5)
    turns = chats.read(A, "EXP-001")["turns"]
    assert [t["prompt"] for t in turns] == ["First", "Second, better"]
    rows = {c["id"]: c for c in chats.listing("EXP-001")}
    assert rows[A]["title"] == "First" and rows[A]["questions"] == 4 and rows[B]["questions"] == 1
    assert [c["id"] for c in chats.listing("EXP-001")][0] == B, "newest first"
    assert client.get("/api/chats").json() == [] or A not in {c["id"] for c in client.get("/api/chats").json()}
    with pytest.raises(KeyError):
        chats.read(A, "EXP-000")
    assert client.delete(f"/api/chats/{A}?experiment=EXP-001").json() == dict(removed=4)
    assert client.get(f"/api/chats/{A}?experiment=EXP-001").status_code == 404
    assert (store.folder("EXP-001") / "runs").parent.joinpath("trash", f"{first}-0.json").is_file()


def test_two_models_are_one_question_and_older_chats_can_be_opened_and_continued():
    group = saved(None, None, "Asked before chats had names", 1, number="c" * 32)
    saved(None, None, "Asked before chats had names", 1, number="c" * 32, model="12b", index=1)
    row = next(c for c in chats.listing("EXP-001") if c["id"] == group)
    assert row["questions"] == 1 and sorted(row["models"]) == ["12b", "e4b"]
    saved(group, 1, "And now?", 2)
    turns = chats.read(group, "EXP-001")["turns"]
    assert [len(t["results"]) for t in turns] == [2, 1] and turns[1]["prompt"] == "And now?"
