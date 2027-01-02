"""The owner's test of this lab: can an experiment be built again by hand, exactly?

An experiment is only worth building here if nothing it holds is trapped in it. That holds when
every part of one can be made through a form, which is what these tests check. They are deliberately
mechanical: a new field on an experiment, a renamed button or a route that moves fails them, rather
than quietly becoming a thing only an agent can set.
"""

import json

import pytest

from lab import byhand, store


def test_every_part_of_an_experiment_can_be_built_from_a_form():
    """No field of an experiment or a stage is out of a person's reach.

    Each step of the guide names the fields it fills in, the addresses behind it, the pages it lives
    on and the words on the controls it tells somebody to use. All four are checked against the code.
    """
    assert byhand.gaps() == []


def test_the_guide_is_up_to_date():
    assert byhand.FILE.read_text("utf8") == byhand.document(), \
        "docs/guides/BY-HAND.md no longer matches the code. Run ./start.sh byhand"


def test_the_steps_are_numbered_plainly_and_in_order():
    """Plain nested numbers, never a letter joined to a digit. The owner banned that shape."""
    numbers = [s["number"] for s in byhand.STEPS]
    assert numbers == [str(n) for n in range(1, len(numbers) + 1)]
    for s in byhand.STEPS:
        assert s["number"].replace(".", "").isdigit()


def test_every_field_the_lab_writes_itself_says_why():
    """A field no step fills in is either explained by its own description or by one written here,
    so that nothing on the list looks like something a person cannot reach."""
    for what, model in (("experiment", store.Experiment), ("stage", store.Stage)):
        for name in byhand.AUTOMATIC[what]:
            field = model.model_fields[name]
            assert field.description or f"{what}.{name}" in byhand.BECAUSE, \
                f"{what}.{name} is filled in by the lab and nothing says why"


def test_the_tables_in_the_guide_are_read_from_the_code():
    """The kinds of file, the methods and the measures are not typed into the guide. If they were,
    the guide would be a guess the day a kind was added."""
    kinds, methods, measures = byhand.kinds_table(), byhand.capability_table(), byhand.measures_table()
    from lab import capabilities, library, resources

    assert len(kinds) == len(resources.KINDS) + 2  # Every kind, under a heading and a rule.
    assert len(methods) == len(capabilities.KINDS) + 2
    held, _ = library.cards("measures")
    assert len(measures) == len([c for c in held.values() if c.status == "ready"]) + 4


def test_a_whole_experiment_can_be_written_out_as_the_answers_to_those_steps(fresh):
    """The recipe for one experiment: the same steps, with its own answers in them.

    This is what somebody takes to an empty experiment when they want the same thing again, field
    by field, without looking anything up.
    """
    store.update(fresh, dict(
        objective="Find out what the rules are worth once the model is smaller.",
        question="Can a small model with rules match a large one?",
        expectation="It matches on decisions and loses on free text.",
        success=dict(metric="accuracy", floor=0.89, target=0.98, max_loss=0.02),
        constraints=[dict(name="One card", note="24 GB")],
        tradeoffs=[dict(name="Size over accuracy", note="A smaller model may score lower")],
        scorecard=[dict(id="one", name="Fully correct", what="", metric="accuracy", role="goal",
                        target=0.95, lower=False)],
    ))
    text, _ = byhand.recipe(fresh)
    for wanted in ("Find out what the rules are worth", "Can a small model with rules match a large one?",
                   "It matches on decisions and loses on free text", "One card", "Size over accuracy",
                   "Fully correct", "1 line, 1 of them a goal", "Add each of these, choosing the kind named here"):
        assert wanted in text, f"the recipe left out {wanted!r}"
    # Every step that fills in a field of the experiment is in it, so nothing is silently skipped.
    for s in byhand.STEPS:
        if any(f.startswith(("experiment.", "stage.")) for f in s["fills"]):
            assert f"## {s['number']}. {s['title']}" in text


def test_the_recipe_carries_the_answers_to_success_including_the_allowance(fresh):
    """`max_loss` went unread for a while because no page showed it. It is part of the judgement
    written down before the first run, so the recipe has to carry it."""
    store.update(fresh, dict(success=dict(metric="accuracy", floor=0.8, target=0.95, max_loss=0.03)))
    text, _ = byhand.recipe(fresh)
    found = json.loads(text.split("`experiment.success` —", 1)[1].split("```json", 1)[1].split("```", 1)[0])
    assert found["max_loss"] == 0.03


@pytest.mark.parametrize("step", byhand.STEPS, ids=lambda s: s["number"])
def test_each_step_says_where_it_is_why_it_is_there_and_what_to_do(step):
    """A step a stranger cannot follow is not a step. Each one names a real screen, gives a reason
    it exists at all, and has instructions rather than a title alone."""
    assert step["where"] in byhand.SCREENS
    assert len(step["why"]) > 60 and step["why"].endswith(".")
    assert len(step["how"]) >= 3
    assert step["routes"] or step["controls"], f"step {step['number']} is backed by nothing"


def test_every_value_in_an_experiment_is_one_its_own_forms_offer(fresh):
    """The harder half of the proof, asked of one experiment rather than of the shape of one.

    `gaps()` proves every field is reachable. This proves the values in a particular experiment are
    values its forms offer: a property no form asks for, a file a capability reads that the
    experiment does not hold, a way of training the lab does not have, or a stage switching on
    something that is not there. Any of those could be put in by editing a file, and none of them
    could be typed back in.
    """
    from lab import framework, workspace

    assert byhand.settable(store.load(fresh)) == []
    kind = next(k["kind"] for k in framework.listing(None) if not k["needs"] and k["settings"])
    workspace.extend(fresh, kind)
    assert byhand.settable(store.load(fresh)) == []

    # Now break it the way hand-editing a file would, and check that each is caught.
    e = store.load(fresh)
    e.capabilities[0].settings["not-a-property-of-anything"] = 1
    e.capabilities[0].uses["nothing-asks-for-this"] = "no-such-file"
    store.save(e)
    said = " ".join(byhand.settable(store.load(fresh)))
    assert "no property called not-a-property-of-anything" in said
    assert "no file called nothing-asks-for-this" in said


def test_a_stage_pointing_at_something_that_is_not_there_is_caught(fresh):
    """Going through the lab this cannot happen: `stages.edit` refuses it, and a test below proves
    that. It can happen to a file somebody edited, which is the case this check is for."""
    from lab import stages

    one = stages.add(fresh, "empty", name="Stage one").id
    with pytest.raises(ValueError, match="Not a capability of this experiment"):
        stages.edit(fresh, one, dict(capabilities=["a-capability-nobody-added"]))

    e = store.load(fresh)
    e.stages[0].capabilities = ["a-capability-nobody-added"]
    e.stages[0].models = ["a-model-nobody-has"]
    store.save(e)
    said = " ".join(byhand.settable(store.load(fresh)))
    assert "does not have (a-capability-nobody-added)" in said
    assert "does not start from (a-model-nobody-has)" in said


def test_an_experiment_is_rebuilt_by_hand_field_for_field(fresh):
    """The owner's test, carried out rather than asserted: build the same thing again from nothing.

    Every write in `rebuild` goes through the address a form calls, so anything refused here cannot
    be done on a screen either. Run on an experiment built here, never on the owner's own, which no
    test reads. What it proves is the mechanism.
    """
    from fastapi.testclient import TestClient

    from lab import framework, resources, stages, workspace
    from lab.api import app

    client = TestClient(app)

    # Something with one of everything: files of two kinds, a capability that reads one, a
    # scorecard, constraints, trade-offs, a marking, and stages that are read against each other.
    workspace.write_text(fresh, "asking.jsonl", '{"id": "q1", "prompt": "Late?", "answer": "yes"}\n',
                         "questions", "development", [])
    kind = next(k["kind"] for k in framework.listing(None)
                if len(k["needs"]) == 1 and k["needs"][0]["kind"] in resources.KINDS)
    need = next(k for k in framework.listing(None) if k["kind"] == kind)["needs"][0]
    workspace.write_text(fresh, "reading." + resources.KINDS[need["kind"]]["extensions"][0].lstrip("."),
                         _example(need["kind"]), need["kind"], None, [])
    store.update(fresh, dict(
        question="Does it help?", expectation="A little.", objective="## Why\n\nTo find out.",
        success=dict(metric="accuracy", floor=0.8, target=0.95, max_loss=0.02),
        constraints=[dict(name="One card", note="12 GB")],
        tradeoffs=[dict(name="Size over accuracy", note="")],
        task=dict(scoring="label", labels=["yes", "no"], positive="yes"),
        scorecard=[dict(id="one", name="Fully correct", what="", metric="accuracy", role="goal",
                        target=0.95, lower=False)],
        wanted=[dict(kind="data", name="More questions", note="", done=False)]))
    held = next(r for r in store.load(fresh).resources if r.kind == need["kind"])
    workspace.extend(fresh, kind)
    one = store.load(fresh).capabilities[-1]
    client.patch(f"/api/experiments/{fresh}/capabilities/{one.id}",
                 json=dict(uses={need["role"]: held.id}, description="What it does here."))
    first = stages.add(fresh, "empty", name="Stage one").id
    second = stages.add(fresh, "empty", name="Stage two").id
    stages.edit(fresh, first, dict(goal="Measure it as it is.", unchanged=True, practice="asking"))
    stages.edit(fresh, second, dict(goal="Measure it with the capability on.", capabilities=[one.id],
                                    compare=first, practice="asking"))

    made, same, differs, refused = byhand.rebuild(fresh)
    assert refused == [], "a form could not do something the experiment holds"
    assert differs == [], f"these did not survive being built again: {', '.join(differs)}"
    assert len(same) >= 20
    for wanted in ("the capabilities", "the files and their kinds", "the contents of every file",
                   "the stages", "the scorecard", "what it works inside", "what it gives up",
                   "what counts as success", "allowed"):
        assert wanted in same
    # And the copy is gone again: the proof leaves nothing behind.
    assert made not in store.folders()


def _example(kind):
    """The smallest file of a kind that passes its own check, from the kind's own example."""
    import json as _json

    from lab import resources

    example = resources.KINDS[kind]["example"]
    if isinstance(example, list):
        return "\n".join(_json.dumps(x) for x in example) + "\n"
    return _json.dumps(example, indent=1) + "\n"
