"""News for the pages, background work, and what happens when something breaks."""

import asyncio
import json
import os
import sys
import threading
import time
import uuid

import pytest
from fastapi.testclient import TestClient

from lab import bulk, events, jobs, models, runs, store
from lab.api import app, end_all

client = TestClient(app)


def until(check, seconds=15):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if found := check():
            return found
        time.sleep(0.03)
    raise AssertionError("It did not happen in time")


def status(ident):
    return next(j for j in client.get("/api/jobs").json() if j["id"] == ident)["status"]


@pytest.fixture
def scripts(monkeypatch):
    """Jobs that run a line of Python. The pipeline's name chooses the lane, the value `code` is the line."""
    monkeypatch.setattr(jobs.runs.engine, "clear", lambda: None)

    def command(name, values, experiment=None, promised=None):
        spec = dict(id=name, name=name, module="hub" if name == "download" else "operations")
        return spec, [sys.executable, "-u", "-c", values["code"]]

    monkeypatch.setattr(jobs, "command", command)
    return lambda name, code, **more: jobs.start(name, dict(code=code, **more))["id"]


def test_a_slow_page_keeps_only_the_newest_of_each():
    async def page():
        listener = events.listen(asyncio.get_running_loop())
        try:
            for n in range(5000):
                events.publish("jobs", "a", n=n)
            events.publish("jobs", "b", n=1)
            return await asyncio.wait_for(listener.take(), 5)
        finally:
            events.close(listener)

    assert asyncio.run(page()) == [dict(type="jobs", key="a", n=4999), dict(type="jobs", key="b", n=1)]
    events.publish("jobs", "a")  # Nobody listens. That is fine.


def test_a_page_hears_about_a_job_and_its_log(scripts):
    with client.websocket_connect("/api/events", headers={"origin": "http://127.0.0.1:5173"}) as ws:
        assert ws.receive_json()["type"] == "hello"
        job = scripts("prune", "import time\nfor i in range(1, 4): print(f'{i}/3 words', flush=True); time.sleep(1)")
        ws.send_json(dict(op="log", job=job))
        seen, text, end = [], "", time.monotonic() + 20
        while "complete" not in seen and time.monotonic() < end:
            event = ws.receive_json()
            if event["type"] == "jobs" and event["key"] == job:
                seen.append(event["job"]["status"])
            if event["type"] == "log":
                text = event["text"]
    assert seen[0] == "queued" and "running" in seen and seen[-1] == "complete"
    assert "1/3 words" in text


def test_other_websites_hear_nothing():
    with pytest.raises(Exception):
        with client.websocket_connect("/api/events", headers={"origin": "https://outside.invalid"}) as ws:
            ws.receive_json()


def test_reading_files_does_not_wait_for_the_graphics_card(scripts):
    slow = scripts("prune", "import time; time.sleep(30)")
    until(lambda: status(slow) == "running")
    checks = [scripts("protect", "print('ok')", model=str(n)) for n in range(3)]
    until(lambda: all(status(c) == "complete" for c in checks))
    assert status(slow) == "running"
    jobs.stop(slow)
    until(lambda: status(slow) == "stopped" and not runs.lock.locked())


def test_the_same_check_is_not_queued_twice_and_a_move_waits(scripts):
    wait = "import time; time.sleep(30)"
    first = scripts("protect", wait, model="m")
    with pytest.raises(ValueError, match="already waiting"):
        scripts("protect", wait, model="m")
    until(lambda: status(first) == "running")
    move = scripts("move", "print(1)", model="m")
    time.sleep(0.4)
    assert status(move) == "queued"  # The files are being read right now.
    jobs.stop(first)
    until(lambda: status(move) == "complete")


def test_a_job_that_broke_can_start_again(scripts, tmp_path):
    flag = tmp_path / "ready"
    job = scripts("prune", f"import pathlib, sys; sys.exit(0 if pathlib.Path({str(flag)!r}).exists() else 3)")
    until(lambda: status(job) == "failed")
    flag.touch()
    second = client.post(f"/api/jobs/{job}/again").json()["id"]
    until(lambda: status(second) == "complete")
    assert client.post(f"/api/jobs/{second}/again").status_code == 422
    assert client.post(f"/api/jobs/{'a' * 32}/again").status_code == 404


def test_the_queue_survives_a_program_that_cannot_start(scripts, monkeypatch):
    real = jobs.command
    monkeypatch.setattr(jobs, "command", lambda name, values, *a: (real(name, values)[0], ["no-such-program-here"]))
    bad = jobs.start("prune", dict(code=""))["id"]
    until(lambda: status(bad) == "failed")
    monkeypatch.setattr(jobs, "command", real)
    assert until(lambda: status(scripts("prune", "print(1)")) and True)
    until(lambda: not runs.lock.locked())


def test_tidies_up_after_a_crash(monkeypatch, tmp_path):
    monkeypatch.setattr(jobs, "JOBS", tmp_path / "jobs")
    monkeypatch.setattr(jobs, "MODELS", tmp_path / "models")
    dead = 2**22 + 3  # No process has this number.
    lost = dict(id="b" * 32, name="Prune", status="running", created="2026-01-01", values={}, experiment=None, lab=dead)
    store.write(tmp_path / f"jobs/{lost['id']}.json", json.dumps(lost))
    store.write(tmp_path / f"jobs/{'c' * 32}.json", '{"id": "cut o')
    names = [f".{'a' * 32}.{dead}", f".{'a' * 32}.{dead}-work", f".{'a' * 32}.{os.getpid()}", ".cache", "finished"]
    for name in names:
        store.write(tmp_path / "models" / name / "part.bin", "x")
    jobs.recover()
    assert sorted(p.name for p in (tmp_path / "models").iterdir()) == sorted(names[2:])
    [row] = jobs.listing()  # The damaged file does not hide the other one.
    assert row["status"] == "interrupted" and "closed" in row["error"]


def test_questions_are_asked_without_an_open_page(monkeypatch):
    gate, seen = threading.Event(), []

    def run_one(req, group, index, target, facts, messages, stop, send, case=None, save=True, **_):
        seen.append(messages[-1]["content"])
        gate.wait(10)
        return dict(status="complete", answer="yes", trace=[], metrics=dict(latency_ms=5, output_tokens=4, tokens_s=8.0))

    monkeypatch.setattr(runs, "run_one", run_one)
    table = "question,answer\n" + "".join(f"Number {n}?,yes\n" for n in range(8))
    run = client.post("/api/bulk?name=many.csv", content=table.encode()).json()["id"]
    body = dict(op="bulk", bulk=run, targets=[dict(model="m", precision="gguf", optimizations=["four_places"])])
    assert client.post(f"/api/bulk/{'0' * 16}/run", json=body).status_code == 422
    assert client.post(f"/api/bulk/{run}/run", json=body).status_code == 200
    until(lambda: len(seen) == 4)  # Side by side, and never more than four.
    time.sleep(0.2)
    assert len(seen) == 4
    assert client.get(f"/api/bulk/{run}").json()["running"] == dict(done=0, total=8)
    assert client.post(f"/api/bulk/{run}/run", json=body).status_code == 409
    assert client.delete(f"/api/bulk/{run}").status_code == 409
    gate.set()
    view = until(lambda: (v := client.get(f"/api/bulk/{run}").json())["running"] is None and v)
    assert view["error"] is None and view["summary"][0]["right"] == 8 and len(seen) == 8
    assert client.delete(f"/api/bulk/{run}/run").status_code == 404


def test_an_early_end_is_explained(monkeypatch):
    broken = dict(status="failed", answer="", metrics={}, trace=[dict(detail="Out of memory")])
    monkeypatch.setattr(runs, "run_one", lambda *a, **k: broken)
    table = "question\n" + "".join(f"Number {n}?\n" for n in range(9))
    run = client.post("/api/bulk?name=bad.csv", content=table.encode()).json()["id"]
    bulk.begin(runs.Request(op="bulk", bulk=run, targets=[dict(model="m", precision="bf16")]))
    view = until(lambda: (v := bulk.view(run))["running"] is None and v)
    assert "three failures" in view["error"] and len(view["answers"]) == 3


def test_work_that_cannot_be_saved_is_refused_before_it_starts(tmp_path):
    from lab import operations

    operations.check_space(tmp_path / "models" / "new", 1000)
    with pytest.raises(ValueError, match="must stay free"):
        operations.check_space(tmp_path / "models" / "new", 2**60)


def test_a_model_for_four_questions_needs_more_room():
    from lab import llama, optimizations

    assert llama.room(0, 4) > llama.room(0)
    assert optimizations.places(["four_places"]) == 4 and optimizations.places([]) == 1
    assert models.Selection(model="m", precision="gguf", optimizations=["four_places"]).optimizations


def test_a_cancelled_connection_says_who_cancelled_it():
    """The server recognizes its own cancellation by this message. Otherwise closing a page looks like a crash."""

    async def main():
        helper = asyncio.create_task(asyncio.sleep(10))
        await asyncio.sleep(0)
        closing = asyncio.create_task(end_all(helper))
        await asyncio.sleep(0)  # The helper is told to stop, but has not woken up yet.
        closing.cancel("the server")
        with pytest.raises(asyncio.CancelledError) as found:
            await closing
        return found.value.args

    assert asyncio.run(main()) == ("the server",)


def test_the_training_curve_is_read_from_the_log():
    jobs.JOBS.mkdir(parents=True, exist_ok=True)
    ident = "c" * 32
    lines = [f"epoch {e}/2 example {n}/400 loss {1 / (e * n):.4f}" for e in (1, 2) for n in range(1, 401)]
    lines.insert(400, "validation loss 0.5000")
    lines += ["epoch 2/2 example 400/400 loss 0.2500", "validation loss 0.4000", "Saved x"]
    (jobs.JOBS / f"{ident}.log").write_text("\n".join(lines), encoding="utf8")
    found = client.get(f"/api/jobs/{ident}/curve").json()
    assert len(found["train"]) <= 160 and found["averaged"] == 5
    assert found["train"][0]["x"] == 5 and found["train"][-1]["x"] == 800
    assert found["validation"] == [dict(x=400, loss=0.5), dict(x=800, loss=0.4)]
    assert found["train"][-1]["loss"] == pytest.approx((0.25 + sum(1 / (2 * n) for n in range(396, 400))) / 5, abs=1e-3)
    assert client.get("/api/jobs/nothing/curve").status_code == 404


def test_a_finished_training_keeps_its_best_validation_loss(monkeypatch):
    lines = ["epoch 1/2 example 1/1 loss 0.9", "validation loss 0.5000", "epoch 2/2 example 1/1 loss 0.1", "validation loss 0.7000"]
    code = f"print({chr(10).join(lines)!r})"
    monkeypatch.setattr(jobs.runs.engine, "clear", lambda: None)
    for text, loss in ((code, 0.5), ("print('nothing')", None)):
        job = dict(id=uuid.uuid4().hex, pipeline="qlora", name="QLoRA", values={}, status="queued", created="2026")
        jobs.JOBS.mkdir(parents=True, exist_ok=True)
        jobs.live[job["id"]] = dict(job=job, process=None)
        try:
            jobs.run("model", job, [sys.executable, "-c", text])
        finally:
            jobs.live.pop(job["id"])
        assert jobs.read(job["id"])["status"] == "complete"
        assert jobs.read(job["id"]).get("loss") == loss
        assert runs.lock.acquire(False)  # The next job may start.
        runs.lock.release()


def test_guessing_ahead_is_for_gguf_only():
    from lab import optimizations

    assert optimizations.server_flags(["text_drafts"]) == ["--spec-type", "ngram-simple"]
    with pytest.raises(ValueError, match="not available"):
        optimizations.check(["text_drafts"], "torch")
