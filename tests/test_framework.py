"""The construction kit around capabilities: what is offered, what runs it, the pool, limits, graphs and trials.

The use case here is made up for these tests, a small transport firm, so nothing leans on a real experiment.
"""

import json

import pytest
from fastapi.testclient import TestClient

from lab import (
    assistant,
    capabilities,
    framework,
    graph,
    pipelines,
    pool,
    stages,
    store,
    workspace,
)
from lab.api import app

client = TestClient(app, base_url="http://127.0.0.1:8000")


def ok(answer):
    assert answer.status_code == 200, answer.text
    return answer.json()


DRIVERS = {
    "q1": dict(driver=dict(ref="anna", name="Anna", years=5, licence=True), trips=[dict(ref="t1", driver="anna", town="ly")], towns=[dict(ref="ly", name="Lyon")]),
    "q2": dict(driver=dict(ref="ben", name="Ben", years=1, licence=True), trips=[dict(ref="t2", driver="ben", town="pa")], towns=[dict(ref="pa", name="Paris")]),
}
RULES = dict(cite_as="because", rules=[
    dict(id="years", when=[{"field": "driver.years", "is": "<", "value": 2}], then=dict(may="no"), cite=["driver.ref"], text="Less than two years"),
], otherwise=dict(may="yes"), otherwise_cite=["driver.ref"])  # fmt: skip
GOLD = {"q1": dict(may="yes", because=["anna"]), "q2": dict(may="no", because=["ben"])}


@pytest.fixture
def key():
    e = workspace.create(name="Transport", goal="capability", task=dict(scoring="json", fields=["may", "because"], label_field="may"))
    rows = [dict(id=i, prompt=f"May {d['driver']['name']} drive to Lyon?", answer=GOLD[i], pair="p", pair_expects="change") for i, d in DRIVERS.items()]
    add = lambda name, text, kind, **more: workspace.attach(e.id, name, text.encode(), kind, **more).id  # noqa: E731
    add("practice.jsonl", "\n".join(map(json.dumps, rows)), "questions", split="development")
    add("behind.jsonl", "\n".join(json.dumps(dict(id=i, facts=d, gold=GOLD[i])) for i, d in DRIVERS.items()), "other")
    add("rules.json", json.dumps(RULES), "rules")
    workspace.change(e.id, "practice", dict(reviewed_by="A test", records=dict(file="behind", field="facts")))
    return e.id


# --- The registry describes what is there, and nothing else


def test_every_word_in_the_registry_points_at_something_real():
    data = framework.data()
    ids = {part: {x["id"] for x in data[part]} for part in ("families", "approaches", "templates", "methods", "places")}
    for name, k in data["kinds"].items():
        assert name in capabilities.KINDS, name
        assert set(k["families"]) <= ids["families"] and k["template"] in ids["templates"]
        assert k["method"] in ids["methods"] and k["approach"] in ids["approaches"]
        assert k["explain"]["idea"] and len(k["explain"]["picture"]) >= 3, name
        for limit in k["limits"]:
            if limit["about"] == "capability":
                assert set(limit["values"]) <= set(capabilities.KINDS)
    assert all(m["where"] in ids["places"] and m["template"] in ids["templates"] for m in data["methods"])
    assert set(capabilities.KINDS) == set(data["kinds"]), "a shared kind has no explanation"


def test_a_kind_names_the_class_that_really_runs_it():
    for k in framework.listing():
        cls = capabilities.CLASSES.get(k["kind"])
        if k["provider"]["type"] == "class":
            assert k["provider"]["name"] == cls.__name__ and k["provider"]["scope"] == "shared"
        elif k["provider"]["type"] == "none":
            assert cls is None and not k["provider"]["runs"]


def test_a_recommendation_always_has_a_reason_and_can_run():
    found = framework.recommend(words="check the answer against our records")
    assert found[0]["kind"] == "verification"
    assert all(r["why"] and r["provider"]["runs"] for r in found)
    assert framework.recommend() == []


def test_the_page_gets_the_whole_registry(key):
    data = ok(client.get(f"/api/framework?experiment={key}"))
    assert {"families", "templates", "methods", "kinds", "trains", "shapes"} <= set(data)
    assert {t["id"] for t in data["trains"]} <= set(pipelines.BY_ID)


# --- Adding, changing and removing one capability


def add(key, **body):
    return ok(client.post(f"/api/experiments/{key}/capabilities/new", json=body))["added"]


def test_a_whole_capability_is_added_at_once_and_says_what_it_lacks(key):
    ident = add(key, kind="symbolic_executor", name="May they drive", settings=dict(under=""), uses=dict(rules="rules"),
                extras=[dict(id="a", type="rule", name="Night", value="Nobody drives at night", to="model")])  # fmt: skip
    card = ok(client.get(f"/api/experiments/{key}/cards"))["cards"][ident]
    assert card["state"] == "ready" and card["about"]["provider"]["name"] == "SymbolicExecutor"
    assert card["files"][0]["id"] == "rules"
    other = add(key, kind="knowledge_graph", name="Facts")
    card = ok(client.get(f"/api/experiments/{key}/cards"))["cards"][other]
    assert card["state"] == "blocked" and "graph" in card["why"][0].lower()


def test_one_capability_changes_without_touching_the_others(key):
    a, b = add(key, kind="instructions", name="A"), add(key, kind="instructions", name="B")
    ok(client.patch(f"/api/experiments/{key}/capabilities/{a}", json=dict(name="A2")))
    assert [c.name for c in store.load(key).capabilities] == ["A2", "B"]
    assert client.patch(f"/api/experiments/{key}/capabilities/{b}", json=dict(kind="rules")).status_code == 422
    ok(client.delete(f"/api/experiments/{key}/capabilities/{a}"))
    assert [c.id for c in store.load(key).capabilities] == [b]


@pytest.mark.parametrize("wrong", [
    dict(extras=[dict(id="x", type="resource", name="Gone", value="nothing-here", to="model")]),
    dict(extras=[dict(id="x", type="rule", name="A"), dict(id="x", type="rule", name="B")]),
    dict(families=["no-such-family"]),
    dict(limits=[dict(about="training", values=["no-such-training"])]),
    dict(limits=[dict(about="capability", values=["nobody"])]),
    dict(limits=[dict(about="model", says="only")]),
    dict(limits=[dict(about="model", says="needs", values=["a"])]),
    dict(training=dict(pipeline="lora", values={}), limits=[dict(about="training", says="never", values=["lora"])]),
    dict(training=dict(pipeline="lora", values={}), limits=[dict(about="training", says="only", values=["qlora"])]),
    dict(training=dict(pipeline="quantize", values={})),
    dict(training=dict(pipeline="lora", values=dict(data="rules"))),
    dict(uses=dict(nothing="rules")),
])  # fmt: skip
def test_a_capability_cannot_point_at_something_that_is_not_there(key, wrong):
    assert client.post(f"/api/experiments/{key}/capabilities/new", json=dict(kind="instructions", name="X", **wrong)).status_code == 422
    assert not store.load(key).capabilities


def test_a_method_of_its_own_starts_from_a_template_and_stays_private(key):
    ident = add(key, template="context", name="Port opening times", description="Adds the opening times")
    c = store.load(key).capabilities[0]
    assert c.id == ident and c.kind in capabilities.specs(store.load(key)) and c.kind not in capabilities.KINDS
    wrong = client.post(f"/api/experiments/{key}/capabilities/new", json=dict(template="reasoning", name="Other", families=["nope"]))
    assert wrong.status_code == 422 and len(store.load(key).designs) == 1  # Nothing half-made stays.
    add(key, template="reasoning", name="Solver")
    cards = ok(client.get(f"/api/experiments/{key}/cards"))["cards"]
    assert [x["state"] for x in cards.values()] == ["ready", "code"]


def test_what_the_owner_adds_reaches_the_model_only_when_they_say_so(key):
    add(key, kind="instructions", name="Mine", settings=dict(text="Be brief."), extras=[
        dict(id="a", type="field", name="Depot", value="Nantes", to="model"), dict(id="b", type="field", name="Owner", value="secret note", to="note")])  # fmt: skip
    sent = ok(client.get(f"/api/experiments/{key}/trial/practice"))["sent"][-1]["content"]
    assert "Depot: Nantes" in sent and "secret note" not in sent


# --- Records behind a question set


def test_records_may_never_hold_the_answer(key):
    bad = client.patch(f"/api/experiments/{key}/files/practice", json=dict(records=dict(file="behind", field="gold")))
    assert bad.status_code == 422 and "answer" in bad.json()["detail"]
    assert client.delete(f"/api/experiments/{key}/files/behind").status_code == 422  # It is in use.


def test_rules_reach_the_reviewed_answer_from_the_records_alone(key):
    ident = add(key, kind="symbolic_executor", name="Rules", uses=dict(rules="rules"))
    found = ok(client.get(f"/api/experiments/{key}/trial/practice"))["capabilities"][0]
    assert (found["alone"]["hits"], found["alone"]["of"]) == (2, 2)
    what = lambda value: ok(client.post(f"/api/experiments/{key}/capabilities/{ident}/what-if",  # noqa: E731
                                        json=dict(questions="practice", number=0, changes=[dict(path="driver.years", value=value)])))  # fmt: skip
    assert what(1)["changed"] and not what(2)["changed"]  # Exactly the limit is enough.
    wrong = client.post(f"/api/experiments/{key}/capabilities/{ident}/what-if", json=dict(questions="practice", changes=[dict(path="driver.age", value=1)]))
    assert wrong.status_code == 422


def test_the_checker_sits_an_exam(key):
    checks = dict(checks=[dict(name="decision", type="follows_rules", value=["may"]), dict(name="proof", type="evidence", field="because")])
    exam = [dict(id="q1", response=json.dumps(GOLD["q1"]), expected="pass"), dict(id="q1", response=json.dumps(dict(may="no", because=["anna"])), expected="decision"),
            dict(id="q2", response=json.dumps(dict(may="no", because=["zoe"])), expected="proof")]  # fmt: skip
    workspace.attach(key, "checks.json", json.dumps(checks).encode(), "checks")
    workspace.attach(key, "exam.jsonl", "\n".join(map(json.dumps, exam)).encode(), "other")
    ident = add(key, kind="verification", name="Checker", uses=dict(checks="checks", rules="rules", exam="exam"))
    found = ok(client.get(f"/api/experiments/{key}/capabilities/{ident}/exam"))
    assert (found["accepted"], found["good"], found["stopped"], found["broken"], found["named"]) == (1, 1, 2, 2, 2), found["rows"]


# --- Limits


def test_limits_stop_a_stage_before_it_starts_and_say_why(key):
    workspace.attach(key, "examples.jsonl", b'{"prompt":"May Carl drive?","answer":"yes"}', "training")
    train = dict(pipeline="lora", values=dict(data="examples"))
    a = add(key, kind="instructions", name="A", training=train, limits=[dict(about="training", says="only", values=["lora"], why="One small add-on.")])
    b = add(key, kind="instructions", name="B", training=train | dict(values=dict(data="examples", rank=32)))
    e = store.load(key)
    assert framework.conflicts(e, [a, b], [], ["qlora"]) == ["A must not be used with Fine-tune (QLoRA). One small add-on."]
    assert framework.conflicts(e, [a, b], [], ["lora"]) == []
    shared = framework.shared_training(e, [a, b])
    assert shared["ids"] == [a, b] and shared["disagree"] == ["B has another value for rank"]
    votes, tries = add(key, kind="self_consistency", name="Votes"), add(key, kind="answer_repair", name="Tries")
    found = framework.conflicts(store.load(key), [votes, tries])
    assert any("cannot be used together" in x for x in found) and any("needs Answer checking" in x for x in found)
    s = stages.add(key, "train")
    stages.edit(key, s.id, dict(capabilities=[a, votes, tries], changes=[dict(pipeline="qlora", values=dict(data="examples"))]))
    row = next(x for x in stages.board(key)["stages"] if x["id"] == s.id)
    assert len(row["conflicts"]) >= 3 and row["training"]["pipeline"] == "Fine-tune (LoRA)"
    assert set(row["conflicts"]) <= set(stages.plan(key, s.id, "make")["stops"]) | {"Tries needs Answer checking."}


def test_what_code_does_while_the_model_answers_cannot_be_taught(key):
    body = dict(kind="self_consistency", name="Votes", training=dict(pipeline="lora", values={}))
    answer = client.post(f"/api/experiments/{key}/capabilities/new", json=body)
    assert answer.status_code == 422 and "cannot be taught" in answer.json()["detail"]


def test_used_only_together_with_is_kept_and_what_is_needed_cannot_be_removed(key):
    a, b, c = (add(key, kind="instructions", name=n) for n in "ABC")
    workspace.adjust(key, a, dict(limits=[dict(about="capability", says="only", values=[b], why="They share one text.")]))
    assert framework.conflicts(store.load(key), [a, b]) == []
    assert framework.conflicts(store.load(key), [a, b, c]) == ["A may only be used together with B, and C is here too. They share one text."]
    workspace.adjust(key, c, dict(limits=[dict(about="capability", says="never", values=[a]), dict(about="written", why="Mine")]))
    with pytest.raises(ValueError, match="A can only work with it"):
        workspace.discard(key, b)
    workspace.discard(key, a)
    left = next(x for x in store.load(key).capabilities if x.id == c)
    assert [x.about for x in left.limits] == ["written"]


# --- The pool


def test_the_switch_shares_how_a_capability_is_set_up_but_never_a_file(key):
    workspace.attach(key, "examples.jsonl", b'{"prompt":"May Carl drive?","answer":"yes"}', "training")
    ident = add(key, kind="symbolic_executor", name="Shared rules", uses=dict(rules="rules"), training=dict(pipeline="lora", values=dict(data="examples", rank=4)),
                extras=[dict(id="a", type="resource", name="List", value="rules", to="note")])  # fmt: skip
    found = ok(client.put(f"/api/experiments/{key}/capabilities/{ident}/shared", json=dict(on=True)))
    entry = next(x for x in found["pool"] if x["capability"] == ident)
    assert found["cards"][ident]["shared"] and entry["extras"][0]["value"] == "" and entry["training"]["values"] == dict(rank=4)
    other = workspace.create(name="Second").id
    got = ok(client.post(f"/api/experiments/{other}/pool/{entry['id']}"))
    taken = got["experiment"]["capabilities"][0]
    assert taken["name"] == "Shared rules" and taken["uses"] == {} and not got["experiment"]["resources"]
    ok(client.patch(f"/api/experiments/{key}/capabilities/{ident}", json=dict(name="Renamed")))
    assert pool.find(entry["id"]).name == "Renamed"  # The pool follows its owner.
    assert store.load(other).capabilities[0].name == "Shared rules"  # A copy stays as it was taken.
    ok(client.put(f"/api/experiments/{key}/capabilities/{ident}/shared", json=dict(on=False)))
    assert not pool.held_by(key)


def test_what_must_stay_on_this_computer_goes_where_git_does_not_look():
    e = workspace.create(name="Quiet", local_only=True)
    c = workspace.extend(e.id, "instructions", "Mine")
    pool.switch(e.id, c.id, True)
    everywhere, local = pool.folders()
    assert pool.held_by(e.id)[c.id].local and list(local.glob(f"{e.id.lower()}*")) and not list(everywhere.glob(f"{e.id.lower()}*"))
    pool.switch(e.id, c.id, False)


def test_a_program_of_one_experiment_is_not_shared_by_a_switch(key):
    ident = add(key, template="reasoning", name="Solver")
    answer = client.put(f"/api/experiments/{key}/capabilities/{ident}/shared", json=dict(on=True))
    assert answer.status_code == 422 and "program" in answer.json()["detail"]


# --- Graphs


def test_a_graph_is_made_changed_and_checked_in_the_lab(key):
    nodes = [dict(id="anna", label="Anna", kind="Driver"), dict(id="t1", label="Trip 1", kind="Trip")]
    edges = [dict(source="anna", relation="DROVE", target="t1")]
    rid = ok(client.put(f"/api/experiments/{key}/graphs", json=dict(name="Trips", nodes=nodes, edges=edges)))["saved"]
    nodes[1]["label"] = "Trip one"
    ok(client.put(f"/api/experiments/{key}/graphs", json=dict(id=rid, nodes=nodes, edges=edges)))
    assert ok(client.get(f"/api/experiments/{key}/graphs/{rid}/edit"))["nodes"][1]["label"] == "Trip one"
    assert list((store.folder(key) / "trash").glob("*"))  # The version before is kept.
    loose = client.put(f"/api/experiments/{key}/graphs", json=dict(id=rid, nodes=nodes, edges=[dict(source="anna", relation="DROVE", target="gone")]))
    assert loose.status_code == 422 and "gone is not a node" in loose.json()["detail"]
    ontology = dict(kinds=dict(Driver={}, Trip={}), relations=dict(DROVE=["Trip", "Driver"]))
    workspace.attach(key, "words.json", json.dumps(ontology).encode(), "ontology")
    against = client.put(f"/api/experiments/{key}/graphs", json=dict(id=rid, nodes=nodes, edges=edges, ontology="words"))
    assert against.status_code == 422 and "ontology" in against.json()["detail"]


def test_records_become_a_graph_for_every_question(key):
    found = ok(client.get(f"/api/experiments/{key}/files/practice/graph-map"))
    assert {t["kind"] for t in found["things"]} == {"Driver", "Trip", "Town"}
    assert {(x["source"], x["target"]) for x in found["links"]} == {("Trip", "Driver"), ("Trip", "Town")}
    made = ok(client.post(f"/api/experiments/{key}/graphs/generate", json=dict(questions=["practice"], things=found["things"], links=found["links"], name="Each")))
    assert made["graphs_made"] == 2
    one = graph.query(key, made["saved"], "q2")
    assert {n["id"] for n in one["nodes"]} == {"ben", "t2", "pa"} and len(one["edges"]) == 2


# --- Drafts by an assistant


def test_a_draft_is_checked_and_never_saved(key, monkeypatch):
    monkeypatch.setattr(assistant, "ready", lambda e: {})
    monkeypatch.setattr(assistant, "reply", lambda *a: (json.dumps(said), False))
    said = dict(kind="self_consistency", name="Votes", description="Asks often", settings=dict(answers=3, made_up=1), extras=[dict(type="rule", name="R", value="v"), dict(type="evil")])
    got = ok(client.post(f"/api/experiments/{key}/draft", json=dict(what="capability", words="ask it several times")))
    assert got["kind"] == "self_consistency" and got["settings"] == dict(answers=3) and got["dropped"] == ["made_up"] and len(got["extras"]) == 1
    said = dict(nodes=[dict(id="a", label="A", kind="X")], edges=[dict(source="a", relation="R", target="ghost")])
    got = ok(client.post(f"/api/experiments/{key}/draft", json=dict(what="graph", words="A knows a ghost")))
    assert got["edges"] == [] and "ghost" in got["problems"][0]
    assert not store.load(key).capabilities and not store.load(key).of("graph")


def test_private_data_is_not_sent_to_a_service(monkeypatch):
    e = workspace.create(name="Quiet too", local_only=True)
    monkeypatch.setitem(assistant.session, "provider", "claude")
    monkeypatch.setitem(assistant.session, "leaves", True)
    answer = client.post(f"/api/experiments/{e.id}/draft", json=dict(what="graph", words="Anna drove"))
    assert answer.status_code == 422 and "stay on this computer" in answer.json()["detail"]


# --- What the reference for agents promises


def test_the_examples_in_the_reference_work(key):
    """An agent copies these. Each one is sent exactly as it is written there."""
    from lab import apiguide

    forms, at = apiguide.schema()["components"]["schemas"], f"/api/experiments/{key}"
    send = lambda method, path, form: ok(client.request(method, at + path, json=forms[form]["example"]))  # noqa: E731
    made = send("POST", "/capabilities/new", "Added")["added"]
    found = send("POST", f"/capabilities/{made}/what-if", "WhatIf")
    assert found["changed"] and found["after"]["outcome"]["may"] == "no"
    assert send("PUT", "/graphs", "Drawn")["saved"]
    assert {e["relation"] for e in send("POST", "/graphs/generate", "Generate")["edges"]} == {"WENT_TO"}
    assert send("POST", "/designs", "Start")["experiment"]["designs"][-1]["name"] == "House style"

    # The experiment, its stages, its record, and setting one up the way another one is. Each of
    # these examples is what an agent will paste, so each is sent here exactly as it is written.
    whole = lambda method, path, form: ok(client.request(method, path, json=forms[form]["example"]))  # noqa: E731
    mine = whole("POST", "/api/experiments", "New")["experiment"]["id"]
    assert store.load(mine).local_only is True
    stage = ok(client.post(f"/api/experiments/{mine}/stages", json=forms["NewStage"]["example"]))
    assert stage["stages"][-1]["name"] == "Stage 1"
    written = ok(client.post(f"/api/experiments/{mine}/notes", json=forms["Writing"]["example"]))
    assert written["about"] == ["stage:two"] and written["at"]
    # The two that copy a design name EXP-001 in their example, which every lab has.
    again = whole("POST", "/api/experiments/from", "StartedFrom")["experiment"]["id"]
    assert store.load(again).question == store.load("EXP-001").question
    ok(client.post(f"/api/experiments/{mine}/from", json=forms["Brought"]["example"]))

    documented = {n for n, f in forms.items() if "example" in f}
    # A new example belongs in this test too: an example nobody sends is an example nobody checked.
    assert documented == {"Added", "WhatIf", "Drawn", "Generate", "Start",
                          "New", "NewStage", "Writing", "StartedFrom", "Brought"}


def test_a_change_holds_only_what_may_be_changed(key):
    made = ok(client.post(f"/api/experiments/{key}/designs", json=dict(shape="context-provider", name="Notes")))["experiment"]["designs"][-1]["id"]
    for wrong in (dict(shared=True), dict(id="other"), dict(nmae="x")):  # Sharing has its own address, and a slip is never lost.
        assert client.patch(f"/api/experiments/{key}/designs/{made}", json=wrong).status_code == 422
    after = ok(client.patch(f"/api/experiments/{key}/designs/{made}", json=dict(name="Our notes")))["experiment"]["designs"][-1]
    assert after["name"] == "Our notes" and after["shape"] == "context-provider" and not after["shared"]
