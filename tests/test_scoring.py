"""Marking answers, comparing tests and judges. The expected values are worked out by hand or by another library."""

import json

import pytest
from fastapi.testclient import TestClient

from lab import grading, store, tasks
from lab.api import app

client = TestClient(app)


@pytest.mark.parametrize(
    ("answer", "right", "method", "more", "result"),
    [
        ("Paris.", "paris", "exact", {}, "right"),
        ("It is Paris", "Paris", "exact", {}, "wrong"),
        ("It is Paris", "Paris", "contains", {}, "right"),
        ("Rome", "Paris", "exact", dict(accept=["Rome"]), "right"),
        ("First 3, then 1,200 euros.", 1200, "number", {}, "right"),
        ("About 99", 100, "number", {}, "wrong"),
        ("About 99", 100, "number", dict(tolerance=1), "right"),
        ("No idea", 100, "number", {}, "wrong"),
        ("The answer is yes", "yes", "label", dict(labels=["yes", "no"]), "right"),
        ("yes or no", "yes", "label", dict(labels=["yes", "no"]), "wrong"),
        ('{"a": 1, "b": [2, 1]}', {"a": 1, "b": [1, 2]}, "json", {}, "right"),
        ('{"a": 1, "b": 2}', {"a": 1, "b": 3}, "json", dict(fields=["a"]), "right"),
        ("a: 1", {"a": 1}, "json", {}, "wrong"),
        ("The capital of France", "Paris", "meaning", {}, "unclear"),
        ("Paris", "Paris", "meaning", {}, "right"),
        ("", "Paris", "meaning", {}, "wrong"),
        ("Anything", "Paris", "manual", {}, "unclear"),
        ("Anything", None, "exact", {}, "unclear"),
        # Only what follows the thinking is the answer.
        ("<think>Rome? No.</think>\nParis", "Paris", "exact", {}, "right"),
        ("<think>Paris</think>\nRome", "Paris", "contains", {}, "wrong"),
        ("<think>Paris, because", "Paris", "contains", {}, "wrong"),
        ("a</think><think>b</think>Paris", "Paris", "exact", {}, "right"),
    ],
)
def test_marking(answer, right, method, more, result):
    found = client.post("/api/grade", json=dict(answer=answer, right=right, method=method, **more)).json()
    assert found["result"] == result and found["why"]


def test_an_unknown_way_of_marking_is_refused():
    r = client.post("/api/grade", json=dict(answer="x", right="x", method="luck"))
    assert r.status_code == 422 and "luck" in r.json()["detail"]


def test_a_test_marks_the_answer_and_not_the_thinking(fresh):
    e = store.load(fresh)
    e.task.scoring = "contains"
    q = tasks.Question(dict(id="1", prompt="Capital of France?", answer="Paris"), tasks.ExperimentTask(e))
    good = grading.settle(q, "<think>Rome?</think>Paris", [])
    assert good["score"]["total"] and good["said"] == "Paris"
    cut = grading.settle(q, "<think>Paris is", [])
    assert cut["score"]["total"] is False and cut["unfinished"] and "thinking" in cut["error"]
    e.task.scoring = "meaning"
    assert grading.settle(q, "The city on the Seine", [])["score"] is None
    assert json.dumps(good)
