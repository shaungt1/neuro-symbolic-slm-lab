import csv
import json
import threading

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from lab import graph, launch, models, runs, store
from lab.api import app
from lab.operations import cases

client = TestClient(app)


def test_atlas_graph_matches_its_tables():
    home = store.folder("EXP-001")
    found = graph.query("EXP-001", "atlas-graph")
    things = csv.DictReader((home / "data/entities.csv").open(encoding="utf8", newline=""))
    joins = json.loads((home / "knowledge/ontology.json").read_bytes())["relations"]
    kinds = {n["id"]: n["kind"] for n in found["nodes"]}
    assert kinds == {r["id"]: r["kind"] for r in things}
    assert all(joins[e["relation"]] == [kinds[e["source"]], kinds[e["target"]]] for e in found["edges"])
    assert any("Maya Chen -> participates in -> Board" in f for f in graph.evidence("EXP-001", "atlas-graph"))


def test_an_experiment_sees_only_its_own_graphs():
    def names(key):
        return {g["id"] for g in client.get(f"/api/experiments/{key}").json()["graphs"]}

    assert names("EXP-000") == {"org-itla", "org-guild"} and names("EXP-001") == {"atlas-graph"}
    assert len(client.get("/api/experiments/EXP-000/graphs/org-itla").json()["nodes"]) == 19
    assert client.get("/api/experiments/EXP-000/graphs/atlas-graph").status_code == 422
    assert client.get("/api/experiments/EXP-001/graphs/org-itla").status_code == 422


def test_registry(monkeypatch, tmp_path):
    monkeypatch.setattr(models, "MODELS", tmp_path)
    monkeypatch.setattr(models, "ADAPTERS", tmp_path / "adapters")
    monkeypatch.setattr(store, "folders", dict)
    catalog = client.get("/api/models").json()["models"]
    assert [m["id"] for m in catalog] == ["e4b", "12b", "e2b"]
    assert not any(m["ready"] for m in catalog)
    assert catalog[0]["kind"] == "Baseline"
    with pytest.raises(ValueError):
        models.Selection(model="../path")
    with pytest.raises(ValueError):
        models.resolve(models.Selection())


def test_origin_rejection():
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect(
            "/api/ws", headers={"origin": "https://outside.invalid"}
        ):
            pass


def test_bad_request():
    with client.websocket_connect("/api/ws") as ws:
        ws.send_json({"limit": 0})
        assert ws.receive_json()["type"] == "error"
    events = []
    runs.execute(
        runs.Request(prompt="hi", targets=[{}, {}]), threading.Event(), events.append
    )
    assert events[-1]["type"] == "error"


class MockEngine:
    loaded = ()

    def prepare(self, target, keep=()):
        self.loaded = [target]

    def together(self, targets):
        return [list(range(len(targets)))]

    def generate(self, target, messages, sampling, stop, emit):
        assert "120 USD" in messages[-1]["content"]
        emit("120 ")
        if messages[-1]["content"].endswith("wait"):
            assert stop.wait(5)
        emit("USD")
        return {"input_tokens": 12, "output_tokens": 2, "device_map": {}}


@pytest.fixture
def fake(monkeypatch, tmp_path):
    monkeypatch.setattr(runs, "RUNS", tmp_path)
    monkeypatch.setattr(runs, "resolve", lambda target: {"revision": "stub"})
    monkeypatch.setattr(runs, "engine", MockEngine())
    return tmp_path


def test_paired_run(fake):
    with client.websocket_connect("/api/ws") as ws:
        ws.send_json(
            {
                "prompt": "Dues?",
                "targets": [{}, {"model": "12b"}],
                "experiment": "EXP-001",
                "graph": "atlas-graph",
                "expected": "120 USD",
            }
        )
        events = []
        while (e := ws.receive_json())["type"] != "done":
            events.append(e)
    for i in (0, 1):
        assert "".join(e["text"] for e in events if e["type"] == "delta" and e["index"] == i) == "120 USD"
    pair = client.get("/api/runs?experiment=EXP-001").json()
    assert len(pair) == 2 and pair[0]["messages"] == pair[1]["messages"]
    assert client.get("/api/runs").json() == [] and client.get("/api/runs?experiment=EXP-000").json() == []
    assert all(r["status"] == "complete" and r["metrics"]["exact"] for r in pair)
    saved = store.folder("EXP-001") / "runs" / (pair[0]["id"] + ".json")
    assert json.loads(saved.read_bytes())["answer"] == pair[0]["answer"]


def test_stop_and_busy(fake):
    with client.websocket_connect("/api/ws") as ws:
        ws.send_json({"prompt": "wait", "experiment": "EXP-001", "graph": "atlas-graph"})
        while (e := ws.receive_json())["type"] != "delta":
            assert e["type"] in ("start", "trace")
        errors = []
        runs.execute(runs.Request(prompt="Busy"), threading.Event(), errors.append)
        assert "busy" in errors[0]["message"]
        ws.send_json({"op": "cancel"})
        while (e := ws.receive_json())["type"] != "done":
            if e["type"] == "result":
                assert e["run"]["status"] == "cancelled"
    assert not runs.lock.locked()


def test_dataset(tmp_path):
    f = tmp_path / "cases.jsonl"
    f.write_text('{"prompt":"Hi"}')
    with pytest.raises(ValueError):
        cases(f)
    assert cases(f, False)[0].prompt == "Hi"


def test_launcher_builds_commands_only(tmp_path, monkeypatch):
    vite = tmp_path / "web/node_modules/vite/bin/vite.js"
    vite.parent.mkdir(parents=True)
    vite.touch()
    monkeypatch.setattr(launch, "ROOT", tmp_path)
    monkeypatch.setattr(launch.shutil, "which", lambda name: name)
    jobs = launch.commands("all", False)
    assert set(jobs) == {8000, 5173}
    assert "--open" not in jobs[5173][0]
    assert "127.0.0.1" in jobs[8000][0]
    assert set(launch.commands("api")) == {8000}
    assert "--open" in launch.commands("ui")[5173][0]
