"""Every measurement of an experiment, run beside run.

A scorecard with a gap in it is worse than no scorecard, because the gap reads as a zero. These
tests hold the two properties that keep the table honest: a line that nothing measured stays
empty and says so, and the runs stay in the order they happened, so a trend is a trend.
"""

import pytest

from lab import stages, store


@pytest.fixture
def key(fresh):
    return fresh


def scored(key, lines):
    e = store.load(key)
    e.scorecard = [store.Line(**x) for x in lines]
    store.save(e)


def test_an_experiment_with_no_test_has_every_line_empty(key):
    scored(key, [dict(id="accuracy", name="Fully right", what="", metric="accuracy", role="goal", target=0.95, lower=False)])
    out = stages.tracked(key)
    assert out["tests"] == []
    assert len(out["lines"]) == 1
    assert out["lines"][0]["cells"] == {}
    assert out["lines"][0]["measured"] == 0
    assert [x["name"] for x in out["empty"]] == ["Fully right"]


def test_a_line_nothing_measures_is_reported_not_zero(key, monkeypatch):
    """The difference the whole table rests on: no number is not the number nought."""
    scored(key, [
        dict(id="accuracy", name="Fully right", what="", metric="accuracy", role="goal", target=0.95, lower=False),
        dict(id="repeat_agreement", name="Says the same twice", what="", metric="repeat_agreement", role="info", target=None, lower=False),
    ])  # fmt: skip
    one = dict(id="t1", status="complete", created="2027-01-01T00:00:00+00:00", model="m", set_name="Set",
               split="development", draft_keys=[], stage=None, label="", target={"precision": "bf16"})  # fmt: skip
    monkeypatch.setattr(stages.benchmark, "listing", lambda k, **kw: [one])
    monkeypatch.setattr(stages, "reading", lambda k, t, line: (
        dict(value=0.5) if line.metric == "accuracy" else dict(value=None)))  # fmt: skip
    out = stages.tracked(key)
    by = {x["id"]: x for x in out["lines"]}
    assert by["accuracy"]["cells"]["t1"]["value"] == 0.5
    assert by["repeat_agreement"]["cells"] == {}
    assert [x["name"] for x in out["empty"]] == ["Says the same twice"]


def test_the_runs_come_back_oldest_first(key, monkeypatch):
    """A trend read in the wrong order says the opposite of what happened."""
    scored(key, [dict(id="accuracy", name="Fully right", what="", metric="accuracy", role="goal", target=None, lower=False)])
    def one(i, at):
        return dict(id=f"t{i}", status="complete", created=at, model="m", set_name="Set",
                    split="development", draft_keys=[], stage=None, label="", target={})  # fmt: skip
    listed = [one(3, "2027-03-01T00:00:00+00:00"), one(1, "2027-01-01T00:00:00+00:00"), one(2, "2027-02-01T00:00:00+00:00")]
    monkeypatch.setattr(stages.benchmark, "listing", lambda k, **kw: listed)
    monkeypatch.setattr(stages, "reading", lambda k, t, line: dict(value=0.1))
    assert [t["id"] for t in stages.tracked(key)["tests"]] == ["t1", "t2", "t3"]


def test_a_test_that_did_not_finish_is_left_out(key, monkeypatch):
    scored(key, [dict(id="accuracy", name="Fully right", what="", metric="accuracy", role="goal", target=None, lower=False)])
    listed = [
        dict(id="done", status="complete", created="2027-01-01T00:00:00+00:00", model="m", set_name="S", split=None, draft_keys=[], stage=None, label="", target={}),
        dict(id="busy", status="running", created="2027-01-02T00:00:00+00:00", model="m", set_name="S", split=None, draft_keys=[], stage=None, label="", target={}),
        dict(id="gone", status="failed", created="2027-01-03T00:00:00+00:00", model="m", set_name="S", split=None, draft_keys=[], stage=None, label="", target={}),
    ]  # fmt: skip
    monkeypatch.setattr(stages.benchmark, "listing", lambda k, **kw: listed)
    monkeypatch.setattr(stages, "reading", lambda k, t, line: dict(value=1.0))
    assert [t["id"] for t in stages.tracked(key)["tests"]] == ["done"]


def test_a_draft_test_is_marked_as_one(key, monkeypatch):
    """An unconfirmed answer may be shown, but never without saying that it is unconfirmed."""
    scored(key, [dict(id="accuracy", name="Fully right", what="", metric="accuracy", role="goal", target=None, lower=False)])
    listed = [dict(id="t1", status="complete", created="2027-01-01T00:00:00+00:00", model="m", set_name="S",
                   split=None, draft_keys=["case-1"], stage=None, label="", target={})]  # fmt: skip
    monkeypatch.setattr(stages.benchmark, "listing", lambda k, **kw: listed)
    monkeypatch.setattr(stages, "reading", lambda k, t, line: dict(value=1.0))
    assert stages.tracked(key)["tests"][0]["draft"] is True


def test_the_stage_a_test_belongs_to_comes_with_its_name(key, monkeypatch):
    scored(key, [dict(id="accuracy", name="Fully right", what="", metric="accuracy", role="goal", target=None, lower=False)])
    e = store.load(key)
    e.stages = [store.Stage(id="s1", name="Stage 1 — the plain model")]
    store.save(e)
    listed = [dict(id="t1", status="complete", created="2027-01-01T00:00:00+00:00", model="m", set_name="S",
                   split=None, draft_keys=[], stage="s1", label="", target={})]  # fmt: skip
    monkeypatch.setattr(stages.benchmark, "listing", lambda k, **kw: listed)
    monkeypatch.setattr(stages, "reading", lambda k, t, line: dict(value=1.0))
    t = stages.tracked(key)["tests"][0]
    assert t["stage"] == "s1" and t["stage_name"] == "Stage 1 — the plain model"


def test_every_line_carries_the_unit_it_is_read_in(key, monkeypatch):
    """A bare 16928 beside a bare 0.55 is how a table lies. The unit travels with the line."""
    scored(key, [
        dict(id="accuracy", name="Fully right", what="", metric="accuracy", role="goal", target=None, lower=False),
        dict(id="response_ms", name="Time for a typical question", what="", metric="response_ms", role="info", target=None, lower=True),
    ])  # fmt: skip
    monkeypatch.setattr(stages.benchmark, "listing", lambda k, **kw: [])
    units = {x["id"]: x["unit"] for x in stages.tracked(key)["lines"]}
    assert units["accuracy"] == "percent"
    assert units["response_ms"] == "ms"


def test_an_empty_line_says_what_would_fill_it(key, monkeypatch):
    """A dash that explains itself is a measurement; a dash that does not is read as a nought."""
    scored(key, [
        dict(id="repeat_agreement", name="Says the same twice", what="", metric="repeat_agreement", role="info", target=None, lower=False),
        dict(id="drift", name="Drift", what="", metric="drift", role="info", target=None, lower=False),
    ])  # fmt: skip
    monkeypatch.setattr(stages.benchmark, "listing", lambda k, **kw: [])
    out = stages.tracked(key)
    said = {x["name"]: x["needs"] for x in out["empty"]}
    assert "more than once" in said["Says the same twice"]
    assert "Visualizer" in said["Drift"]  # A test cannot give this one at all, and says so.


def test_a_measure_with_no_reason_to_give_invents_none(key, monkeypatch):
    """Rule 5 of the project: nothing is made up. An unknown reason stays blank, not plausible."""
    from lab import measures

    assert measures.needs("accuracy") == ""
    scored(key, [dict(id="accuracy", name="Fully right", what="", metric="accuracy", role="goal", target=None, lower=False)])
    monkeypatch.setattr(stages.benchmark, "listing", lambda k, **kw: [])
    assert stages.tracked(key)["empty"] == [dict(name="Fully right", needs="")]


def test_a_line_that_was_measured_carries_no_reason(key, monkeypatch):
    scored(key, [dict(id="repeat_agreement", name="Says the same twice", what="", metric="repeat_agreement", role="info", target=None, lower=False)])
    listed = [dict(id="t1", status="complete", created="2027-01-01T00:00:00+00:00", model="m", set_name="S",
                   split=None, draft_keys=[], stage=None, label="", target={})]  # fmt: skip
    monkeypatch.setattr(stages.benchmark, "listing", lambda k, **kw: listed)
    monkeypatch.setattr(stages, "reading", lambda k, t, line: dict(value=0.8))
    assert stages.tracked(key)["lines"][0]["needs"] == ""
