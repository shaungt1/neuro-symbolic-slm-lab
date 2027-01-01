"""Everything tried in a stage, kept or not, and what came of it."""

import pytest

from lab import scope, stages, store, workspace


@pytest.fixture
def key(fresh):
    stages.add(fresh, "baseline", "Stage 1 - see what it does")
    return fresh


def only(key):
    return store.load(key).stages[0]


def test_what_was_tried_is_written_down_even_when_it_did_not_work(key):
    s = only(key)
    stages.tried(key, s.id, "Raised the rank of the adapter to 32", model="", pipeline="lora",
                 values=dict(rank=32), found="No better than rank 8, and twice as slow.", outcome="dropped")  # fmt: skip
    held = only(key).tried
    assert len(held) == 1
    assert held[0].outcome == "dropped" and held[0].pipeline == "lora" and held[0].values == {"rank": 32}
    assert held[0].at and held[0].id


def test_several_goes_at_one_stage_are_kept_apart(key):
    s = only(key)
    for n in (8, 16, 32):
        stages.tried(key, s.id, f"Adapter rank {n}", pipeline="lora", values=dict(rank=n))
    held = only(key).tried
    assert len(held) == 3
    assert len({a.id for a in held}) == 3, "each go needs a name of its own"


def test_an_attempt_says_nothing_until_somebody_says_what_was_tried(key):
    with pytest.raises(ValueError):
        stages.tried(key, only(key).id, "   ")


def test_an_operation_that_does_not_exist_is_refused(key):
    with pytest.raises(ValueError, match="no operation"):
        stages.tried(key, only(key).id, "Something", pipeline="not_a_pipeline")


def test_what_an_attempt_found_is_filled_in_afterwards(key):
    s = only(key)
    made = stages.tried(key, s.id, "Pruned 10% of channels")
    assert made.outcome == "open" and made.found == ""
    stages.retry(key, s.id, made.id, dict(found="Lost 4 points of accuracy and 1.1 GB.", outcome="dropped"))
    held = only(key).tried[0]
    assert held.outcome == "dropped" and "4 points" in held.found


def test_only_the_things_an_attempt_may_say_can_be_changed(key):
    made = stages.tried(key, only(key).id, "A go")
    with pytest.raises(ValueError, match="Cannot be edited"):
        stages.retry(key, only(key).id, made.id, dict(at="2020-01-01T00:00:00"))


def test_an_attempt_can_be_taken_off_the_record_by_a_person(key):
    made = stages.tried(key, only(key).id, "A go")
    stages.forget(key, only(key).id, made.id)
    assert only(key).tried == []
    with pytest.raises(ValueError):
        stages.forget(key, only(key).id, made.id)


def test_an_attempt_may_not_name_another_experiment_s_model(key, monkeypatch):
    """A stage of one experiment cannot record work on a model belonging to another."""
    monkeypatch.setattr(scope, "foreign", lambda experiment, name, kind="models": "EXP-999" if name == "theirs" else None)
    with pytest.raises(ValueError, match="EXP-999"):
        stages.tried(key, only(key).id, "Tried their model", model="theirs")


def test_every_go_shows_up_in_the_history_of_the_experiment(key):
    from lab import history

    s = only(key)
    stages.tried(key, s.id, "Rank 32", pipeline="lora", found="Slower, no better.", outcome="dropped")
    stages.tried(key, s.id, "Rank 8", pipeline="lora", found="Kept this one.", outcome="kept")
    said = [h for h in history.events(key) if h["kind"] == "stage"]
    assert len(said) == 2
    assert {h["state"] for h in said} == {"failed", "done"}
    assert any("Rank 32" in h["title"] and "Slower" in h["detail"] for h in said)


def test_an_attempt_survives_the_stage_being_edited(key):
    s = only(key)
    stages.tried(key, s.id, "A go that must not be lost")
    stages.edit(key, s.id, dict(goal="Changed my mind about the goal"))
    assert [a.what for a in only(key).tried] == ["A go that must not be lost"]
