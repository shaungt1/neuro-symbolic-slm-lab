import json
import threading

import networkx as nx
import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from lab import graph, launch, models, runs
from lab.api import app
from lab.experiment import cases, scores

client = TestClient(app)


def test_graph_is_reproducible():
    original = nx.read_graphml(graph.OUTPUT)
    original.graph.clear()  # Newer NetworkX versions add empty GraphML defaults here.
    assert nx.utils.graphs_equal(original, graph.build())
    assert graph.query()["digest"] == graph.query()["digest"]
    assert any(
        "Maya Chen -> participates in -> Board" in f
        for f in graph.evidence(graph.query("atlas", "maya"))
    )
    assert "voting" not in {n["id"] for n in graph.query("atlas")["nodes"]}
    assert client.get("/api/graph?node=maya&association=nova").status_code == 422
    assert client.get("/api/graph?hops=10").status_code == 422


def test_ontology(monkeypatch):
    rows = graph.rows
    monkeypatch.setattr(
        graph,
        "rows",
        lambda name: (
            rows(name)
            if name == "entities"
            else [{"source": "maya", "relation": "hosts", "target": "leo"}]
        ),
    )
    with pytest.raises(ValueError, match="Invalid edge"):
        graph.build()


def test_registry(monkeypatch, tmp_path):
    monkeypatch.setattr(models, "MODELS", tmp_path)
    monkeypatch.setattr(models, "ADAPTERS", tmp_path / "adapters")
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
    selection = None

    def prepare(self, target):
        self.selection = target

    def generate(self, target, messages, limit, seed, temperature, stop, emit):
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
                "graph": True,
                "expected": "120 USD",
            }
        )
        events = []
        while (e := ws.receive_json())["type"] != "done":
            events.append(e)
    assert (
        "".join(e["text"] for e in events if e["type"] == "delta") == "120 USD120 USD"
    )
    pair = client.get("/api/runs").json()
    assert len(pair) == 2
    assert pair[0]["graph_digest"] == pair[1]["graph_digest"]
    assert all(r["status"] == "complete" and r["metrics"]["exact"] for r in pair)
    assert json.loads((fake / (pair[0]["id"] + ".json")).read_bytes()) == pair[0]


def test_stop_and_busy(fake):
    with client.websocket_connect("/api/ws") as ws:
        ws.send_json({"prompt": "wait", "graph": True})
        while (e := ws.receive_json())["type"] != "delta":
            assert e["type"] in ("start", "trace")
        errors = []
        runs.execute(runs.Request(prompt="Busy"), threading.Event(), errors.append)
        assert "in use" in errors[0]["message"]
        ws.send_json({"op": "cancel"})
        while (e := ws.receive_json())["type"] != "done":
            if e["type"] == "result":
                assert e["run"]["status"] == "cancelled"
    assert not runs.lock.locked()


def test_dataset_and_scoring(tmp_path):
    f = tmp_path / "cases.jsonl"
    f.write_text('{"prompt":"Hi"}')
    with pytest.raises(ValueError):
        cases(f)
    assert cases(f, False)[0].prompt == "Hi"
    assert scores(["yes", "no"], ["yes", "yes"])["accuracy"] == 0.5


def test_launcher_builds_commands_only():
    jobs = launch.commands("all", False)
    assert set(jobs) == {8000, 5173}
    assert "--open" not in jobs[5173][0]
    assert "127.0.0.1" in jobs[8000][0]
    assert set(launch.commands("api")) == {8000}
    assert "--open" in launch.commands("ui")[5173][0]
