"""The write-up of an experiment. Everything in it has to come from the experiment itself."""

import pytest

from lab import reports, stages, store, workspace


@pytest.fixture
def key(fresh):
    workspace.update = getattr(workspace, "update", None)
    store.update(fresh, dict(
        name="A real question", question="Does the change help?", expectation="It should help a little.",
        success=dict(metric="accuracy", target=0.9),
    ))  # fmt: skip
    return fresh


def of(key):
    return reports.write(key)


def test_it_says_the_question_and_what_was_expected(key):
    said = of(key)
    assert "Does the change help?" in said
    assert "It should help a little." in said
    assert "at least 90.0%" in said


def test_nothing_written_is_said_to_be_missing_rather_than_invented(fresh):
    said = of(fresh)
    assert said.count(reports.NOTHING) >= 1, "an empty question must be reported as empty"
    assert "No stage has been planned" in said


def test_it_lists_every_stage_with_its_objective_and_what_it_is_held_against(key):
    one = stages.add(key, "baseline", "Measure it as it is")
    two = stages.add(key, "help", "Add the capability")
    stages.edit(key, one.id, dict(goal="Find the starting point"))
    stages.edit(key, two.id, dict(goal="See whether it helps", compare=one.id))
    said = of(key)
    assert "Measure it as it is" in said and "Find the starting point" in said
    assert "**Compared with:** Measure it as it is" in said


def test_a_stage_with_no_finished_test_says_so_instead_of_showing_nothing(key):
    stages.add(key, "baseline", "Measure it as it is")
    assert "no test of this stage has finished" in of(key)


def test_everything_tried_is_in_the_report_including_what_was_dropped(key):
    one = stages.add(key, "baseline", "Measure it as it is")
    stages.tried(key, one.id, "Rank 32", pipeline="lora", found="No better, twice as slow.", outcome="dropped")
    stages.tried(key, one.id, "Rank 8", pipeline="lora", found="Kept this.", outcome="kept")
    said = of(key)
    assert "Rank 32" in said and "No better, twice as slow." in said and "dropped" in said
    assert "Rank 8" in said and "kept" in said


def test_it_ends_by_saying_what_it_cannot_show(key):
    stages.add(key, "baseline", "Measure it as it is")
    said = of(key)
    tail = said[said.index("## What this report does not show"):]
    assert "1 of 1 stages are not finished" in tail
    assert "No model has been run" in tail
    assert "Nothing is filled in." in said


def test_an_unconfirmed_question_set_is_named_as_a_draft(key):
    rows = [dict(prompt=f"Question {i}?", answer=str(i), id=f"q{i}") for i in range(3)]
    data = "".join(__import__("json").dumps(r) + "\n" for r in rows).encode()
    workspace.attach(key, "set.jsonl", data, "questions", split="development")
    tail = of(key)
    assert "Nobody has confirmed the answers in" in tail and "set" in tail


def test_the_report_is_markdown_a_person_can_read(key):
    said = of(key)
    assert said.startswith("# ")
    assert "\n## The question\n" in said and "\n## The data\n" in said and "\n## The stages\n" in said
    assert said.endswith("\n")


def two_runs(key, monkeypatch, values):
    """One stage with a scorecard and two finished tests, whose measures are whatever is asked for."""
    e = store.load(key)
    e.stages = [store.Stage(id="s1", name="Stage 1 — measure it as it is")]
    e.scorecard = [
        store.Line(id="accuracy", name="Fully right", what="", metric="accuracy", role="goal", target=0.9, lower=False),
        store.Line(id="valid_format", name="Valid format", what="", metric="valid_format", role="guard", target=1, lower=False),
        store.Line(id="gpu_mb", name="GPU memory", what="", metric="gpu_mb", role="info", target=None, lower=True),
    ]  # fmt: skip
    store.save(e)
    def one(i, at):
        return dict(id=f"t{i}", status="complete", created=at, model=f"m{i}", set_name="S", split="test",
                    draft_keys=[], stage="s1", label="", target={}, technique_names=[])  # fmt: skip
    listed = [one(1, "2027-01-01T00:00:00+00:00"), one(2, "2027-01-02T00:00:00+00:00")]
    monkeypatch.setattr(stages, "tests_of", lambda k, ident: [t for t in listed if t["stage"] == ident])
    monkeypatch.setattr(stages, "taken", lambda k, t: t["id"])
    monkeypatch.setattr(stages, "cell", lambda was, line: values.get((was, line.metric)))
    return listed


def test_the_report_says_which_differences_are_established(key, monkeypatch):
    """A table of numbers invites any two of them to be compared. Most comparisons are not differences.

    The written report is what leaves the lab, so it carries the same judgement the screen shows,
    from the same place in the code. A reader of one is never told something different by the other.
    """
    two_runs(key, monkeypatch, {
        # Overlapping ranges: moved, but not established.
        ("t1", "accuracy"): dict(value=0.72, range=[0.4706, 0.8824]),
        ("t2", "accuracy"): dict(value=0.40, range=[0.0, 0.6957]),
        # Clear of each other: established.
        ("t1", "valid_format"): dict(value=0.0, range=[0.0, 0.1611]),
        ("t2", "valid_format"): dict(value=0.65, range=[0.4329, 0.8188]),
        # Measured once only.
        ("t1", "gpu_mb"): dict(value=4419),
    })  # fmt: skip
    text = reports.write(key)
    assert "of 3 measures on the scorecard" in text
    assert "**1** show a difference unlikely to be the run going differently: Valid format." in text
    assert "**1** moved, but the move could be the run going differently, so the difference is not established: Fully right." in text
    assert "**1** did not move, or only one of the two runs measured them." in text
    assert "is not evidence of anything, in either direction" in text


def test_the_report_reads_in_the_order_the_work_happened(key, monkeypatch):
    two_runs(key, monkeypatch, {
        ("t1", "accuracy"): dict(value=0.2, range=[0.1, 0.3]),
        ("t2", "accuracy"): dict(value=0.8, range=[0.7, 0.9]),
    })  # fmt: skip
    text = reports.write(key)
    assert text.index("m1") < text.index("m2")
    assert "Comparing **m1** with **m2**" in text


def test_a_stage_with_one_finished_test_claims_no_comparison(key, monkeypatch):
    """Nothing to compare with, so nothing is said rather than a hopeful sentence."""
    e = store.load(key)
    e.stages = [store.Stage(id="s1", name="Stage 1 — measure it as it is")]
    e.scorecard = [store.Line(id="accuracy", name="Fully right", what="", metric="accuracy", role="goal", target=0.9, lower=False)]
    store.save(e)
    listed = [dict(id="t1", status="complete", created="2027-01-01T00:00:00+00:00", model="m1", set_name="S",
                   split="test", draft_keys=[], stage="s1", label="", target={}, technique_names=[])]  # fmt: skip
    monkeypatch.setattr(stages, "tests_of", lambda k, ident: listed)
    monkeypatch.setattr(stages, "taken", lambda k, t: t["id"])
    monkeypatch.setattr(stages, "cell", lambda was, line: dict(value=0.5, range=[0.3, 0.7]))
    text = reports.write(key)
    assert "larger than the uncertainty" not in text


def test_the_report_says_which_test_decided_the_verdict(key, monkeypatch):
    """Two verdicts of the same word are not equally strong, so the report says how each was reached.

    The paired test reads the questions the two runs disagreed on. Comparing two ranges is the
    cautious reading and stays silent about some real differences. A reader who cannot tell which
    was used cannot weigh what they are being told.
    """
    two_runs(key, monkeypatch, {
        ("t1", "accuracy"): dict(value=0.72, range=[0.4706, 0.8824]),
        ("t2", "accuracy"): dict(value=0.40, range=[0.0, 0.6957]),
    })
    text = reports.write(key)
    # These two have no answers per question, so the ranges decided and the report says so.
    assert "two 95% ranges are compared" in text
    assert "cautious reading" in text
    assert "McNemar" not in text, "no verdict here came from the paired test, so it should not be claimed"


def test_the_objective_the_constraints_and_the_trade_offs_are_all_in_it(key):
    """The three things the owner names first were written down before the first run, and all
    three belong in the write-up.

    A reader who is not told what the work had to happen inside reads every result as though it
    could have been got any other way. One who is not told what was given up reads a low number as
    a failure rather than as the price agreed in advance. Reporting only the target leaves out the
    half of the judgement that cannot be argued with afterwards: how far down still counted.
    """
    store.update(key, dict(
        objective="## What it does\n\nIt takes a big model and makes it small.\n\n## Why\n\nBecause the big one will not run.",
        constraints=[dict(name="One card", note="12 GB, and the model is 23 GB")],
        tradeoffs=[dict(name="Accuracy for size", note="A smaller model may score lower")],
        success=dict(metric="accuracy", floor=0.85, target=0.95, max_loss=0.03),
    ))
    said = of(key)
    assert "## The objective in full" in said
    assert "It takes a big model and makes it small." in said
    # One level deeper, so a heading of theirs does not sit beside the lab's own.
    assert "### What it does" in said and "## What it does" not in said.replace("### What it does", "")
    assert "## What this work had to happen inside" in said
    assert "**One card** — 12 GB, and the model is 23 GB" in said
    assert "## What was given up, and for what" in said
    assert "**Accuracy for size** — A smaller model may score lower" in said
    assert "Lowest result that still counts:** 85.0%" in said
    assert "Most that may be lost against the unchanged model:** 3.0% of accuracy" in said


def test_an_experiment_that_has_written_none_of_the_three_says_nothing_about_them(fresh):
    """Silence, not empty headings. Nothing is invented to fill a section."""
    said = of(fresh)
    for heading in ("## The objective in full", "## What this work had to happen inside",
                    "## What was given up, and for what", "Most that may be lost"):
        assert heading not in said


def test_a_code_block_in_the_objective_is_left_alone(key):
    """A `#` inside a fence is a comment in somebody's code, not a heading to move."""
    store.update(key, dict(objective="## How\n\n```python\n# a comment, not a heading\nx = 1\n```\n"))
    said = of(key)
    assert "# a comment, not a heading" in said
    assert "## a comment" not in said
