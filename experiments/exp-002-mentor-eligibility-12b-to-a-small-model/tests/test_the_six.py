"""This experiment's own tests. ./start.sh check runs them with the rest.

Everything here runs on programs of the lab, with this experiment's files. So these tests prove the files: the rules,
the graphs, the vocabulary and the checks, each held against the owner's reviewed answers. No model is used. The final
test is read here only to prove that the files fit it. Nothing is tuned on it.
"""

import json

import pytest

from lab import framework, store, trials
from lab.usecases import task_for

KEY = "EXP-002"
SIX = ["semantic-parsing", "knowledge-graph", "multi-hop", "rule-reasoning", "verification", "counterfactual"]


def six():
    """{what it is: the capability}, whatever the owner calls it."""
    kinds = dict(semantic_parsing="semantic-parsing", knowledge_graph="knowledge-graph", multi_hop="multi-hop",
                 symbolic_executor="rule-reasoning", verification="verification", counterfactual="counterfactual")  # fmt: skip
    return {kinds[c.kind]: c for c in store.load(KEY).capabilities if c.kind in kinds}


def test_all_six_are_ready_and_run_on_programs_every_experiment_has():
    e, found = store.load(KEY), six()
    assert sorted(found) == sorted(SIX)
    cards = framework.cards(e)
    for c in found.values():
        assert cards[c.id]["state"] in ("ready", "tested"), (c.name, cards[c.id]["why"])
        assert cards[c.id]["about"]["provider"]["scope"] == "shared", c.name


@pytest.mark.parametrize("split", ["test", "development", "demo"])
@pytest.mark.parametrize("what", SIX)
def test_the_part_that_code_does_is_right_on_every_reviewed_question(split, what):
    task = task_for(KEY).for_set(split)
    cases = task.cases(split, allow_draft=True)
    part = next(t for t in task.techniques() if t.id == six()[what].id)
    found = trials.measured(part, cases)
    if found is None:
        assert what in ("counterfactual", "semantic-parsing"), f"{what} measured nothing on {split}"
        pytest.skip(f"{split} has nothing to measure {what} with")
    hits, of, text = found
    assert of and hits == of, f"{what} on {split}: {hits} of {of}. {text}"


def test_the_checker_passes_the_owners_own_exam():
    """A checker nobody checked proves nothing about a model, so it sits the exam first."""
    found = trials.exam(KEY, six()["verification"].id)
    assert (found["accepted"], found["good"], found["stopped"], found["broken"], found["named"]) == (4, 4, 28, 28, 28)


@pytest.mark.parametrize("said", ['{"criteria": {}, "decision": "eligible", "reason": "match", "evidence": []}', "I think so.", "null", ""])
def test_nothing_a_model_says_can_stop_the_marking(said):
    task = task_for(KEY).for_set("development")
    case = task.cases("development", allow_draft=True)[0]
    result = case.judge(said, [c.id for c in six().values()])
    assert all({"name", "ok", "detail"} <= set(c) for c in result["checks"])


def test_the_work_of_another_member_is_not_supplied():
    task = task_for(KEY).for_set("development")
    graph = next(t for t in task.techniques() if t.id == six()["knowledge-graph"].id)
    for case in task.cases("development", allow_draft=True):
        me, given = case.records["member"]["ref"], graph.supplied(case)
        others = {n["id"] for n in graph.graph(case)["nodes"] if n["kind"] == "Member" and n["id"] != me}
        assert me in given and not others & given, case.id


def test_the_reviewed_answers_are_not_among_the_records_a_program_reads():
    for r in store.load(KEY).of("questions"):
        assert r.records, f"{r.name} has no records behind it"
        assert r.records.field == "input"
        for case in task_for(KEY).for_set(r.id).cases(r.id, allow_draft=True):
            assert "gold" not in json.dumps(case.records), case.id


def test_one_training_run_teaches_all_six():
    e, found = store.load(KEY), six()
    plan = framework.shared_training(e, [c.id for c in found.values()])
    assert len(plan["ids"]) == 6 and not plan["disagree"]
    for stage in e.stages:
        assert not framework.conflicts(e, stage.capabilities, (), [c.pipeline for c in stage.changes]), stage.name
