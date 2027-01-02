"""The stages of an experiment: what they may use, what they would start, and what they keep."""

import json

import pytest
from fastapi.testclient import TestClient

from lab import (
    benchmark,
    capabilities,
    jobs,
    pipelines,
    resources,
    stages,
    store,
    workspace,
)
from lab.api import app

client = TestClient(app)
QUESTIONS = [
    dict(id="a", prompt="Is the sky blue?", answer="yes", group="sky"),
    dict(id="b", prompt="Is grass red?", answer="no", group="grass"),
]


def rows(items):
    return "".join(json.dumps(x) + "\n" for x in items)


@pytest.fixture
def ready(fresh, monkeypatch):
    """An experiment with practice questions, a final test, training examples and one model."""
    for name, kind, split, items in (
        ("practice", "questions", "development", QUESTIONS),
        ("final", "questions", "test", [dict(q, id=q["id"] + "2", prompt="Again: " + q["prompt"]) for q in QUESTIONS]),
        ("lessons", "training", None, [dict(id="t", prompt="Is snow white?", answer="yes")]),
    ):
        workspace.write_text(fresh, name + ".jsonl", rows(items), kind, split)
    model = dict(id="small", name="Small model", ready=True, bytes=1, adapters=[], revision="1", repo="Local", kind="Original",
                 can=["chat", "test", "train", "quantize", "prune", "remove_layers", "convert", "switch", "check"], cannot={})  # fmt: skip
    for module in (stages, jobs, pipelines):
        monkeypatch.setattr(module, "registry", lambda: [dict(model, adapters=list(model["adapters"]))])
    store.update(fresh, dict(models=["small"]))
    return fresh, model


def ids(key):
    return {r.name: r.id for r in store.load(key).resources}


def test_a_stage_starts_with_what_the_experiment_already_has(ready):
    key, _ = ready
    body = client.post(f"/api/experiments/{key}/stages", json=dict(start="baseline")).json()
    first = body["stages"][0]
    assert first["unchanged"] and first["models"] == ["small"]
    assert (first["practice"], first["final"]) == (ids(key)["practice"], ids(key)["final"])
    body = client.post(f"/api/experiments/{key}/stages", json=dict(start="train")).json()
    assert body["stages"][1]["compare"] == first["id"]  # A later stage is held against the first one.
    assert body["stages"][1]["state"] == "planned"


def test_a_stage_uses_only_what_is_in_its_experiment(ready):
    key, _ = ready
    stage = stages.add(key, "train")
    have = ids(key)
    for wrong, why in (
        (dict(practice="somewhere-else"), "not a question set"),
        (dict(practice=have["final"]), "cannot be used as the practice set"),
        (dict(final=have["practice"]), "cannot be used as the final set"),
        (dict(capabilities=["not-mine"]), "Not a capability"),
        (dict(compare="nothing"), "no stage called"),
        (dict(changes=[dict(pipeline="benchmark")]), "not something that can be done"),
        (dict(changes=[dict(pipeline="lora", values=dict(model="small"))]), "unknown setting"),
        (dict(changes=[dict(pipeline="lora", values=dict(data="somewhere-else"))]), "not a file"),
        # What a stage produced is written by the lab, not sent by a person. It is refused at the
        # edge now, by name, because the request says which fields it takes and that is not one.
        (dict(makes=[]), "makes: Extra inputs are not permitted"),
    ):
        answer = client.patch(f"/api/experiments/{key}/stages/{stage.id}", json=wrong)
        assert answer.status_code == 422 and why in answer.json()["detail"], (wrong, answer.text)


def test_a_stage_cannot_use_a_model_of_another_experiment(ready):
    key, _ = ready
    other = store.create(name="Another experiment", goal="measure").id
    (store.folder(other) / "models" / f"made-{other}".lower()).mkdir(parents=True)
    stage = stages.add(key, "baseline")
    answer = client.patch(f"/api/experiments/{key}/stages/{stage.id}", json=dict(models=[f"made-{other}".lower()]))
    assert answer.status_code == 422 and f"belongs to {other}" in answer.json()["detail"]


def test_nothing_starts_until_the_stage_says_everything(ready):
    key, _ = ready
    stage = stages.add(key, "empty")
    assert "Say what is done to the model, or that nothing is changed." in stages.plan(key, stage.id, "practice")["stops"]
    stages.edit(key, stage.id, dict(unchanged=True))
    found = stages.plan(key, stage.id, "practice")
    assert found["stops"] == [] and len(found["items"]) == 1 and found["questions"] == 2
    assert any("not confirmed" in n for n in found["notes"])
    # The final test asks for more: confirmed answers, and a scorecard written before the result is known.
    stops = " ".join(stages.plan(key, stage.id, "final")["stops"])
    assert "answers in final are right" in stops and "scorecard" in stops
    with pytest.raises(ValueError):
        stages.start(key, stage.id, "final")
    workspace.change(key, ids(key)["final"], dict(reviewed_by="The owner"))
    store.update(key, dict(scorecard=stages.suggest(key)))
    found = stages.plan(key, stage.id, "final")
    assert found["stops"] == [] and any("locked" in n for n in found["notes"])


def test_steps_follow_each_other_and_the_names_are_known_before(ready, monkeypatch):
    key, model = ready
    stage = stages.add(key, "train", "Teach it")
    stages.edit(key, stage.id, dict(changes=[
        dict(pipeline="lora", values=dict(data=ids(key)["lessons"])), dict(pipeline="quantize", values={}),
    ]))  # fmt: skip
    found = stages.plan(key, stage.id, "make")
    assert found["stops"] == []
    assert next(x for x in stages.board(key)["stages"][0]["steps"] if x["id"] == "change")["done"]
    assert [i["pipeline"] for i in found["items"]] == ["lora", "merge", "quantize"]  # The add-on is joined in between.
    first, joined, last = (i["values"] for i in found["items"])
    assert first["model"] == "small" and joined["adapter"] == first["out"] and last["model"] == joined["out"]
    assert found["makes"] == [dict(source="small", model=last["out"], adapter=None)]

    sent = []
    monkeypatch.setattr(jobs, "batch", lambda items, k: sent.append((items, k)) or [dict(id="0" * 32) for _ in items])
    stages.start(key, stage.id, "make")
    assert sent[0][1] == key and store.load(key).stages[0].makes[0].model == last["out"]
    # It is not there yet, so it cannot be tested.
    assert "Make the changed model first" in stages.plan(key, stage.id, "practice")["stops"][0]
    # Other settings make another model. The old one is not the result of this stage any more.
    stages.edit(key, stage.id, dict(changes=[dict(pipeline="quantize", values={})]))
    assert store.load(key).stages[0].makes == []


def test_a_change_without_its_file_is_not_called_filled_in(ready):
    key, _ = ready
    stage = stages.add(key, "train")
    stages.edit(key, stage.id, dict(changes=[dict(pipeline="lora")]))
    assert not next(x for x in stages.board(key)["stages"][0]["steps"] if x["id"] == "change")["done"]
    found = stages.plan(key, stage.id, "make")
    assert found["stops"] == ['Fine-tune (LoRA): fill in "Training examples" on step 3.'] and found["items"] == []


def test_the_model_is_tested_alone_and_with_help(ready):
    key, _ = ready
    workspace.extend(key, "instructions")
    cap = store.load(key).capabilities[0]
    stage = stages.add(key, "help")
    assert stage.capabilities == [cap.id]
    usable = {t.id for t in stages.task_for(key).techniques()}
    found = stages.plan(key, stage.id, "practice")
    if cap.id in usable:
        assert [i["values"].get("techniques") for i in found["items"]] == [None, [cap.id]]
    else:
        assert "not ready" in " ".join(found["stops"])


def finished(key, stage, answers, rid):
    """A finished test of a stage, with answers brought in, so no model is needed."""
    test = benchmark.bring(key, rid, "small", answers, allow_draft=True)
    file = benchmark.find(test["id"])[0] / "manifest.json"
    file.write_text(json.dumps(json.loads(file.read_bytes()) | dict(stage=stage)), "utf8")
    return test["id"]


def test_the_scorecard_reads_the_tests_of_the_stage(ready):
    key, _ = ready
    stage = stages.add(key, "baseline")
    store.update(key, dict(scorecard=[
        dict(id="right", name="Right", metric="accuracy", target=0.9),
        dict(id="sky", name="Sky", metric="group:sky", role="info"),
        dict(id="none", name="Not measured here", metric="tokens_per_second"),
    ]))  # fmt: skip
    finished(key, stage.id, [dict(id="a", answer="yes"), dict(id="b", answer="yes")], ids(key)["practice"])
    finished(key, "another", [dict(id="a", answer="no"), dict(id="b", answer="yes")], ids(key)["practice"])
    shown = stages.board(key)["stages"][0]["results"]
    assert len(shown["columns"]) == 1 and shown["columns"][0]["draft"]
    right, sky, none = (r["cells"][0] for r in shown["rows"])
    assert (right["value"], right["ok"]) == (0.5, False)
    assert (sky["value"], sky["ok"]) == (1, None)
    assert none is None  # Not measured is said as such, and is never a zero.


def test_a_finished_stage_stays_as_it_is(ready):
    key, _ = ready
    stage = stages.add(key, "baseline")
    assert client.post(f"/api/experiments/{key}/stages/{stage.id}/finish", json=dict(result=" ")).status_code == 422
    body = client.post(f"/api/experiments/{key}/stages/{stage.id}/finish", json=dict(result="It knows the sky.", failed="Nothing")).json()
    assert body["stages"][0]["state"] == "done" and body["stages"][0]["moved"] == []
    assert client.patch(f"/api/experiments/{key}/stages/{stage.id}", json=dict(goal="Other")).status_code == 422
    assert client.delete(f"/api/experiments/{key}/stages/{stage.id}").status_code == 422
    workspace.change(key, ids(key)["practice"], dict(text=rows(QUESTIONS[:1])))
    assert stages.board(key)["stages"][0]["moved"] == [ids(key)["practice"]]  # It says that the data is another one now.
    again = stages.add(key, copy=stage.id)
    assert again.id != stage.id and again.done is None and again.result == ""
    client.post(f"/api/experiments/{key}/stages/{stage.id}/reopen")
    assert client.delete(f"/api/experiments/{key}/stages/{stage.id}").status_code == 200


def test_a_file_in_a_stage_cannot_be_removed(ready):
    key, _ = ready
    stage = stages.add(key, "baseline")
    answer = client.delete(f"/api/experiments/{key}/files/{ids(key)['practice']}")
    assert answer.status_code == 422 and stage.name in answer.json()["detail"]


BROKEN = '''from lab.capabilities import Bound, add


@add("breaks", "Breaks", "around", "Fails on every question.", "Nothing.")
class Breaks(Bound):
    def prompt(self, case):
        return case.record["not there"]
'''


def test_a_preview_finds_code_that_stops_and_never_opens_the_final_test(ready):
    key, _ = ready
    place = store.folder(key) / "extensions"
    place.mkdir(exist_ok=True)
    (place / "breaks.py").write_text(BROKEN, encoding="utf8")
    try:
        workspace.extend(key, "breaks")
        found = client.get(f"/api/experiments/{key}/trial/{ids(key)['practice']}").json()
        cap = found["capabilities"][0]
        assert cap["faults"] == 2 and "KeyError" in cap["fault"] and cap["verdict"][0] == "problem"
        assert found["questions"] == 2 and found["alone"]
        closed = client.get(f"/api/experiments/{key}/trial/{ids(key)['final']}")
        assert closed.status_code == 422 and "stays closed" in closed.json()["detail"]
    finally:
        capabilities.OWNED.pop(key, None)


def test_a_file_says_what_is_in_it_and_what_uses_it(ready):
    key, _ = ready
    stage = stages.add(key, "baseline")
    found = client.get(f"/api/experiments/{key}/files/{ids(key)['practice']}/about").json()
    assert found["unchanged"] and not found["closed"]
    assert {c["name"]: c["filled"] for c in found["columns"]}["group"] == 2
    assert found["uses"] == [dict(where="Stage, practice questions", name=stage.name, tab="stages")]
    closed = client.get(f"/api/experiments/{key}/files/{ids(key)['final']}/about").json()
    assert closed["closed"] and closed["sample"] is None and not any(c["values"] for c in closed["columns"])


def test_data_the_owner_vouches_for_counts_as_right(fresh):
    held = client.post(f"/api/experiments/{fresh}/uploads?name=mine.jsonl", content=rows(QUESTIONS).encode()).json()
    file = dict(id=held["files"][0]["id"], kind="questions", split="development")
    done = client.post(f"/api/experiments/{fresh}/uploads/{held['token']}", json=dict(files=[file], vouched="The owner")).json()
    assert done["failed"] == [] and done["view"]["experiment"]["resources"][0]["reviewed_by"] == "The owner"


def test_the_history_holds_every_kind_of_event_once(ready):
    key, _ = ready
    stage = stages.add(key, "baseline")
    test = finished(key, stage.id, [dict(id="a", answer="yes"), dict(id="b", answer="no")], ids(key)["practice"])
    stages.finish(key, stage.id, "It knows both.")
    found = client.get(f"/api/experiments/{key}/history").json()
    assert [x["at"] for x in found] == sorted((x["at"] for x in found), reverse=True)
    assert [x["link"] for x in found if x["kind"] == "test"] == [test]
    assert {"experiment", "data", "test", "stage"} <= {x["kind"] for x in found}


def test_every_measure_that_is_offered_can_be_put_on_a_scorecard(ready):
    key, _ = ready
    found = client.get(f"/api/experiments/{key}/scorecard").json()
    assert {"group:sky", "group:grass", "accuracy"} <= {c["metric"] for c in found["choices"]}
    lines = [dict(id=f"n{i}", name=c["name"], metric=c["metric"]) for i, c in enumerate(found["choices"][:40])]
    assert client.patch(f"/api/experiments/{key}", json=dict(scorecard=lines)).status_code == 200
    assert client.patch(f"/api/experiments/{key}", json=dict(scorecard=found["proposal"])).status_code == 200
    assert resources.KINDS["questions"]["name"]


def test_what_a_stage_is_for_and_works_inside_really_saves(fresh):
    """A stage's objective, its constraints, its rules and anything it says to the model.

    The list of what may be changed on a stage is derived from the stage itself rather than written
    out by hand, so a new field is editable the moment it exists. This proves that for the four the
    stage form writes, because the same four on the experiment were refused by a hand-written list.
    """
    ident = stages.add(fresh, "empty").id
    stages.edit(fresh, ident, dict(
        goal="Measure the model exactly as it is.",
        constraints=[dict(name="One card", note="Nothing larger than 24 GB fits")],
        rules=[dict(name="Same questions every time", note="Otherwise the stages cannot be compared")],
        instructions="Answer in one word.",
    ))
    one = next(s for s in store.load(fresh).stages if s.id == ident)
    assert one.goal == "Measure the model exactly as it is."
    assert [c.name for c in one.constraints] == ["One card"]
    assert [r.name for r in one.rules] == ["Same questions every time"]
    assert one.instructions == "Answer in one word."
