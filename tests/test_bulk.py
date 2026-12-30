"""Question runs from Chat, with a stand-in for the model."""

import csv
import io
import json
import threading

import pytest
from fastapi.testclient import TestClient

from lab import bulk, runs, store
from lab.api import app

client = TestClient(app)
TABLE = (
    "Question,Correct answer,False answers,Intent\n"
    "What is the capital of France?,Paris,Lyon; Nice,fact\n"
    "What is the capital of Italy?,Rome,Milan,fact\n"
    "Stop my order,Cancelled,,cancel\n"
)
REPLIES = {"France": "It is Paris.", "Italy": "It is Milan.", "order": "I do not know"}


@pytest.fixture
def model(monkeypatch):
    """Answers from a list. `seen` holds every question that was really asked."""
    seen = []

    def run_one(req, group, index, target, facts, messages, stop, send, case=None, save=True, **_):
        seen.append((target.model, messages[-1]["content"]))
        said = next((v for k, v in REPLIES.items() if k in messages[-1]["content"]), "")
        if target.model == "broken":
            return dict(status="failed", answer="", metrics={}, trace=[dict(detail="Out of memory")])
        said = "It is Rome." if target.model == "better" and "Italy" in messages[-1]["content"] else said
        return dict(status="complete", answer=said, trace=[], metrics=dict(latency_ms=5, output_tokens=4, tokens_s=8.0))

    monkeypatch.setattr(runs, "run_one", run_one)
    return seen


def add(text=TABLE, name="cities.csv", experiment=None):
    r = client.post("/api/bulk", params=dict(name=name, **({"experiment": experiment} if experiment else {})), content=text.encode())
    assert r.status_code == 200, r.text
    return r.json()


def ask(ident, *models, stop=None, **more):
    events = []
    req = runs.Request(op="bulk", bulk=ident, targets=[dict(model=m, precision="bf16") for m in models], **more)
    runs.execute(req, stop or threading.Event(), events.append)
    return events


def test_reads_a_table_and_guesses_its_columns():
    v = add()
    assert v["columns"] == dict(prompt="question", answer="correct_answer", reject="false_answers", intent="intent")
    assert v["method"] == "contains" and v["count"] == 3
    assert v["rows"][0]["reject"] == ["Lyon", "Nice"]


@pytest.mark.parametrize(("answers", "method"), [
    (["12", "3.5", "1,200"], "number"), (['{"a": 1}'] * 3, "json"), (["yes", "no"] * 4, "label"),
    (["a long answer that needs more than eight words to say it"] * 2, "meaning"), ([None] * 3, "none"),
])  # fmt: skip
def test_guesses_how_to_mark(answers, method):
    table = [dict(question=f"Question {i}", answer=a) if a else dict(question=f"Question {i}") for i, a in enumerate(answers)]
    assert bulk.create("t", table)["method"] == method


def test_marks_right_false_and_unclear(model):
    v = add()
    events = ask(v["id"], "a")
    assert [e["done"] for e in events if e["type"] == "bulk"] == [0, 1, 2, 3]
    found = {a["row"]: a for a in client.get(f"/api/bulk/{v['id']}").json()["answers"]}
    assert [found[k]["result"] for k in "123"] == ["right", "wrong", "wrong"]
    both = bulk.mark(v["rows"][0], "Paris, not Lyon", v)
    assert both["result"] == "unclear" and both["scored_by"] == "person"


def test_compares_with_the_control_and_never_asks_twice(model):
    v = add()
    ask(v["id"], "a")
    ask(v["id"], "a", "better")
    assert len(model) == 6
    s = bulk.view(v["id"])["summary"]
    assert s[0]["versus"] is None and s[1]["versus"]["fixed"] == 1 and s[1]["versus"]["lost"] == 0
    assert s[1]["versus"]["verdict"] == "Too close to call with this many questions"
    ask(v["id"], "a", temperature=0.5)  # Other settings are another run.
    assert len(model) == 9


def test_continues_after_a_stop(model):
    v, stop = add(), threading.Event()
    req = runs.Request(op="bulk", bulk=v["id"], targets=[dict(model="a", precision="bf16")])
    runs.execute(req, stop, lambda e: stop.set() if e.get("done") == 1 else None)
    assert len(model) == 1
    with (bulk.home(v["id"]) / "answers.jsonl").open("a", encoding="utf8") as f:
        f.write('{"run": "cut off')  # What a crash can leave behind.
    ask(v["id"], "a")
    assert len(model) == 3 and bulk.view(v["id"])["summary"][0]["answered"] == 3


def test_stops_when_a_model_keeps_failing(model):
    v = bulk.create("many", [dict(question=f"Question {i}", answer="x") for i in range(9)])
    events = ask(v["id"], "broken")
    assert len(model) == 3 and "three failures in a row" in events[-1]["message"]


def test_a_person_can_decide_and_that_stays(model):
    v = add()
    ask(v["id"], "a")
    run = bulk.read(v["id"])["runs"][0]["id"]
    r = client.put(f"/api/bulk/{v['id']}/mark", json=dict(run=run, row="2", result="right", note="A trick"))
    assert r.json()["summary"][0]["right"] == 2
    again = client.put(f"/api/bulk/{v['id']}", json=dict(columns=v["columns"], method="exact")).json()
    found = {a["row"]: a for a in again["answers"]}
    assert found["2"]["scored_by"] == "you" and found["1"]["result"] == "wrong"
    back = client.put(f"/api/bulk/{v['id']}/mark", json=dict(run=run, row="2")).json()
    assert {a["row"]: a["scored_by"] for a in back["answers"]}["2"] == "code"


def test_questions_cannot_change_under_their_answers(model):
    v = add()
    ask(v["id"], "a")
    r = client.put(f"/api/bulk/{v['id']}", json=dict(columns=dict(prompt="intent"), method="none"))
    assert r.status_code == 422 and "questions would change" in r.json()["detail"]


def test_marks_intents(model, monkeypatch):
    v = add()
    v = bulk.setup(v["id"], bulk.Setup(columns=v["columns"], method="intent"))
    assert v["labels"] == ["fact", "cancel"]
    monkeypatch.setitem(REPLIES, "order", "Intent: cancel")
    ask(v["id"], "a")
    s = bulk.view(v["id"])["summary"][0]
    assert s["right"] == 1 and s["classes"]["labels"][0]["label"] == "cancel"


def test_export_is_safe_in_a_spreadsheet(model, monkeypatch):
    v = bulk.create("t", [dict(question="France", answer="-5")])
    monkeypatch.setitem(REPLIES, "France", "=HYPERLINK(1)")
    ask(v["id"], "a")
    text = client.get(f"/api/bulk/{v['id']}/export").content.decode("utf-8-sig")
    row = list(csv.reader(io.StringIO(text)))[1]
    assert row[2] == "-5"
    lines = client.get(f"/api/bulk/{v['id']}/export", params=dict(form="jsonl")).text.splitlines()
    assert json.loads(lines[0])["answer"] == "-5"
    assert bulk.safe("=cmd()") == "'=cmd()"


def test_belongs_to_one_experiment(model, fresh):
    v = add(experiment=fresh)
    assert store.folder(fresh) in bulk.home(v["id"]).parents
    assert [x["id"] for x in client.get("/api/bulk", params=dict(experiment=fresh)).json()] == [v["id"]]
    assert "another experiment" in ask(v["id"], "a")[-1]["message"]
    assert client.delete(f"/api/bulk/{v['id']}").status_code == 200
    assert client.get(f"/api/bulk/{v['id']}").status_code == 404


def test_refuses_bad_tables():
    assert client.post("/api/bulk", params=dict(name="x.csv"), content=b"only a header\n").status_code == 422
    assert client.post("/api/bulk", params=dict(name="x.exe"), content=b"MZ").status_code == 422
    assert client.get("/api/bulk/..%2f..").status_code == 404


def test_a_list_becomes_a_question_set_that_is_marked_the_same_way(model, fresh):
    run = add(experiment=fresh)
    kept = client.post(f"/api/bulk/{run['id']}/keep", json=dict(experiment=fresh)).json()
    e = store.load(fresh)
    r = e.resource(kept["id"])
    assert r.count == len(run["rows"]) and r.split == "development" and not r.reviewed_by
    assert e.marking(r.id).scoring == run["method"]
    again = client.post("/api/bulk/set", json=dict(experiment=fresh, set=r.id)).json()
    same = ("prompt", "answer", "accept")
    assert [[x[k] for k in same] for x in again["rows"]] == [[x[k] for k in same] for x in run["rows"]]
    # The same questions twice would count twice.
    r = client.post(f"/api/bulk/{run['id']}/keep", json=dict(experiment=fresh, split="test"))
    assert r.status_code == 422, r.text


def test_intents_become_labels(model, fresh):
    text = "question,intent\nWhere is my parcel?,delivery\nI want my money back,refund\nIs it on its way?,delivery\n"
    run = add(text, "intents.csv", fresh)
    assert run["method"] == "intent"
    kept = client.post(f"/api/bulk/{run['id']}/keep", json=dict(experiment=fresh)).json()
    task = store.load(fresh).marking(kept["id"])
    assert task.scoring == "label" and sorted(task.labels) == ["delivery", "refund"]
