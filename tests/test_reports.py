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
