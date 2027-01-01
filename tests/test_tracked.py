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
    monkeypatch.setattr(stages, "taken", lambda k, t: ({}, {}))
    monkeypatch.setattr(stages, "cell", lambda was, line: (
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
    monkeypatch.setattr(stages, "taken", lambda k, t: ({}, {}))
    monkeypatch.setattr(stages, "cell", lambda was, line: dict(value=0.1))
    assert [t["id"] for t in stages.tracked(key)["tests"]] == ["t1", "t2", "t3"]


def test_a_test_that_did_not_finish_is_left_out(key, monkeypatch):
    scored(key, [dict(id="accuracy", name="Fully right", what="", metric="accuracy", role="goal", target=None, lower=False)])
    listed = [
        dict(id="done", status="complete", created="2027-01-01T00:00:00+00:00", model="m", set_name="S", split=None, draft_keys=[], stage=None, label="", target={}),
        dict(id="busy", status="running", created="2027-01-02T00:00:00+00:00", model="m", set_name="S", split=None, draft_keys=[], stage=None, label="", target={}),
        dict(id="gone", status="failed", created="2027-01-03T00:00:00+00:00", model="m", set_name="S", split=None, draft_keys=[], stage=None, label="", target={}),
    ]  # fmt: skip
    monkeypatch.setattr(stages.benchmark, "listing", lambda k, **kw: listed)
    monkeypatch.setattr(stages, "taken", lambda k, t: ({}, {}))
    monkeypatch.setattr(stages, "cell", lambda was, line: dict(value=1.0))
    assert [t["id"] for t in stages.tracked(key)["tests"]] == ["done"]


def test_a_draft_test_is_marked_as_one(key, monkeypatch):
    """An unconfirmed answer may be shown, but never without saying that it is unconfirmed."""
    scored(key, [dict(id="accuracy", name="Fully right", what="", metric="accuracy", role="goal", target=None, lower=False)])
    listed = [dict(id="t1", status="complete", created="2027-01-01T00:00:00+00:00", model="m", set_name="S",
                   split=None, draft_keys=["case-1"], stage=None, label="", target={})]  # fmt: skip
    monkeypatch.setattr(stages.benchmark, "listing", lambda k, **kw: listed)
    monkeypatch.setattr(stages, "taken", lambda k, t: ({}, {}))
    monkeypatch.setattr(stages, "cell", lambda was, line: dict(value=1.0))
    assert stages.tracked(key)["tests"][0]["draft"] is True


def test_the_stage_a_test_belongs_to_comes_with_its_name(key, monkeypatch):
    scored(key, [dict(id="accuracy", name="Fully right", what="", metric="accuracy", role="goal", target=None, lower=False)])
    e = store.load(key)
    e.stages = [store.Stage(id="s1", name="Stage 1 — the plain model")]
    store.save(e)
    listed = [dict(id="t1", status="complete", created="2027-01-01T00:00:00+00:00", model="m", set_name="S",
                   split=None, draft_keys=[], stage="s1", label="", target={})]  # fmt: skip
    monkeypatch.setattr(stages.benchmark, "listing", lambda k, **kw: listed)
    monkeypatch.setattr(stages, "taken", lambda k, t: ({}, {}))
    monkeypatch.setattr(stages, "cell", lambda was, line: dict(value=1.0))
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


def test_an_empty_line_says_what_would_fill_it_in_the_librarys_own_words(key, monkeypatch):
    """A dash that explains itself is a measurement; a dash that does not is read as a nought.

    The sentence is the one on the measure's own card in library/measures/, not a second copy kept
    beside it. A copy drifts, and then the panel and the information icon tell a reader two
    different things about the same measure.
    """
    from lab import library

    cards = library.cards("measures")[0]
    scored(key, [
        dict(id="repeat_agreement", name="Says the same twice", what="", metric="repeat_agreement", role="info", target=None, lower=False),
        dict(id="kept_answers", name="Kept from the baseline", what="", metric="kept_answers", role="info", target=None, lower=False),
    ])  # fmt: skip
    monkeypatch.setattr(stages.benchmark, "listing", lambda k, **kw: [])
    said = {x["name"]: x["needs"] for x in stages.tracked(key)["empty"]}
    assert said["Says the same twice"] == cards["repeat_agreement"].needs
    assert said["Kept from the baseline"] == cards["kept_answers"].needs
    assert said["Says the same twice"].strip()  # And the card actually says something.


def test_a_measure_that_declares_nothing_gets_nothing_invented(key, monkeypatch):
    """Rule 5 of the project: nothing is made up. An undeclared reason stays blank, not plausible."""
    from lab import measures

    assert "repeat_agreement" in measures.needs()
    assert "no_such_measure_exists" not in measures.needs()
    scored(key, [dict(id="made_up", name="Made up", what="", metric="no_such_measure_exists", role="info", target=None, lower=False)])
    monkeypatch.setattr(stages.benchmark, "listing", lambda k, **kw: [])
    assert stages.tracked(key)["empty"] == [dict(name="Made up", needs="")]


def test_a_measure_that_needs_nothing_beyond_a_run_says_nothing(key, monkeypatch):
    """Speed and size come out of any run that finished. Those cards declare nothing, by design."""
    from lab import measures

    said = measures.needs()
    assert said.get("tokens_per_second", "") == ""
    assert said.get("size_gb", "") == ""


def test_a_line_that_was_measured_carries_no_reason(key, monkeypatch):
    scored(key, [dict(id="repeat_agreement", name="Says the same twice", what="", metric="repeat_agreement", role="info", target=None, lower=False)])
    listed = [dict(id="t1", status="complete", created="2027-01-01T00:00:00+00:00", model="m", set_name="S",
                   split=None, draft_keys=[], stage=None, label="", target={})]  # fmt: skip
    monkeypatch.setattr(stages.benchmark, "listing", lambda k, **kw: listed)
    monkeypatch.setattr(stages, "taken", lambda k, t: ({}, {}))
    monkeypatch.setattr(stages, "cell", lambda was, line: dict(value=0.8))
    assert stages.tracked(key)["lines"][0]["needs"] == ""


def test_each_run_carries_enough_to_be_made_again(key, monkeypatch):
    """R14: exact versions and settings beside every number, or it is an anecdote."""
    scored(key, [dict(id="accuracy", name="Fully right", what="", metric="accuracy", role="goal", target=None, lower=False)])
    listed = [dict(
        id="t1", status="complete", created="2027-01-01T00:00:00+00:00", model="m", set_name="S", split="development",
        draft_keys=[], stage=None, label="", cases=20, seed=7, limit=256,
        target=dict(precision="nf4", adapter="tone", optimizations=["qlora"], off=["layer:12"]),
        sampling=dict(seed=7, temperature=0.7, limit=256),
        code=dict(commit="abc123", dirty=True), placement={"cuda:0": 4000},
        environment=dict(python="3.12.10", gpu="RTX 4070", packages=dict(torch="2.10.0")),
        prompt_hash="p" * 64, case_hash="c" * 64, lock_hash="l" * 64,
    )]  # fmt: skip
    monkeypatch.setattr(stages.benchmark, "listing", lambda k, **kw: listed)
    monkeypatch.setattr(stages, "taken", lambda k, t: ({}, {}))
    monkeypatch.setattr(stages, "cell", lambda was, line: dict(value=1.0))
    t = stages.tracked(key)["tests"][0]
    assert (t["seed"], t["temperature"], t["limit"], t["questions"]) == (7, 0.7, 256, 20)
    assert (t["adapter"], t["optimizations"], t["off"]) == ("tone", ["qlora"], ["layer:12"])
    assert t["commit"] == "abc123" and t["uncommitted"] is True
    assert t["gpu"] == "RTX 4070" and t["packages"]["torch"] == "2.10.0"
    assert t["prompt_hash"] and t["case_hash"] and t["lock_hash"]


def test_a_run_that_wrote_nothing_down_claims_nothing(key, monkeypatch):
    """An older run with no record gets empty fields, never invented ones."""
    scored(key, [dict(id="accuracy", name="Fully right", what="", metric="accuracy", role="goal", target=None, lower=False)])
    listed = [dict(id="t1", status="complete", created="2027-01-01T00:00:00+00:00", model="m", set_name="S",
                   split=None, draft_keys=[], stage=None, label="", target={})]  # fmt: skip
    monkeypatch.setattr(stages.benchmark, "listing", lambda k, **kw: listed)
    monkeypatch.setattr(stages, "taken", lambda k, t: ({}, {}))
    monkeypatch.setattr(stages, "cell", lambda was, line: dict(value=1.0))
    t = stages.tracked(key)["tests"][0]
    assert (t["commit"], t["gpu"], t["temperature"]) == (None, None, None)
    assert t["uncommitted"] is False and t["packages"] == {} and t["where"] == {}


def test_a_line_is_grouped_by_its_own_card_and_never_by_its_name(key, monkeypatch):
    """R8: shared code must not know the name of a measure, a capability or a use case."""
    from lab import library

    cards = library.cards("measures")[0]
    scored(key, [
        dict(id="a", name="Fully right", what="", metric="accuracy", role="goal", target=None, lower=False),
        dict(id="b", name="Writing speed", what="", metric="tokens_per_second", role="info", target=None, lower=False),
        dict(id="c", name="Part: decision", what="", metric="field:decision", role="info", target=None, lower=False),
        dict(id="d", name="Topic: policy", what="", metric="group:policy", role="info", target=None, lower=False),
        dict(id="e", name="Invented here", what="", metric="nothing_the_lab_knows", role="info", target=None, lower=False),
    ])  # fmt: skip
    monkeypatch.setattr(stages.benchmark, "listing", lambda k, **kw: [])
    by = {x["id"]: x["group"] for x in stages.tracked(key)["lines"]}
    assert by["a"] == cards["accuracy"].group
    assert by["b"] == cards["tokens_per_second"].group
    assert by["c"] == "Each part of the answer"
    assert by["d"] == "Each topic of the questions"
    assert by["e"] == "Everything else"  # Not lost, and not guessed at either.
