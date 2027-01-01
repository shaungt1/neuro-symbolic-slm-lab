"""Nothing of one experiment may ever appear in another.

Models, adapters, files, capabilities, scripts and stages all belong to the experiment that made
them. These are the checks along the whole chain: what a pipeline is told, where its result goes,
who may name it afterwards, and what another experiment can see.
"""

import json

import pytest

from lab import (
    capabilities,
    models,
    pipelines,
    scope,
    scripts,
    stages,
    store,
    workspace,
)


@pytest.fixture
def two(fresh):
    """Two experiments, so one can be asked about the other's things."""
    other = workspace.create(name="Somebody else's experiment", goal="open").id
    return fresh, other


# --- What a pipeline is told


def test_a_pipeline_that_makes_something_refuses_to_run_without_an_experiment():
    """Otherwise the result has nowhere of its own to go, and would land in the shared folder."""
    with pytest.raises(ValueError, match="experiment"):
        pipelines.command("quantize", dict(model="e4b", out="somewhere"), experiment=None)


def test_a_stage_hands_its_own_experiment_to_everything_it_starts(two, monkeypatch):
    """Whatever a stage makes is made for its experiment, so the key goes with every job."""
    mine, _ = two
    one = stages.add(mine, "baseline", "A stage of mine")
    monkeypatch.setattr(stages, "plan", lambda key, ident, action: dict(
        stops=[], items=[dict(pipeline="quantize", values=dict(model="e4b", out="a-copy"))], makes=[]))
    given = {}
    monkeypatch.setattr(stages.jobs, "batch", lambda items, key: given.setdefault("key", key) and [] or [])
    stages.start(mine, one.id, "make")
    assert given["key"] == mine, "a job of this stage must be started for this experiment"


def test_downloading_an_original_needs_no_experiment():
    """An original belongs to everybody, so it is the one thing that is not owned."""
    args = pipelines.command("download", dict(catalog="e4b"), experiment=None)[0]
    assert not any(a.startswith("--experiment=") for a in args)


# --- Who owns what afterwards


def test_a_model_in_an_experiment_s_folder_belongs_to_it(two):
    mine, other = two
    made = store.folder(mine) / "models" / "a-model-made-here"
    made.mkdir(parents=True, exist_ok=True)
    assert scope.owner("a-model-made-here") == mine
    assert scope.foreign(other, "a-model-made-here") == mine, "the other experiment may not use it"
    assert scope.foreign(mine, "a-model-made-here") is None, "its own experiment may"


def test_using_another_experiment_s_model_is_refused_by_name(two):
    mine, other = two
    made = store.folder(mine) / "models" / "not-yours"
    made.mkdir(parents=True, exist_ok=True)
    with pytest.raises(ValueError, match=mine):
        scope.require(other, "not-yours")
    scope.require(mine, "not-yours")  # and its own may, without raising


def test_an_original_belongs_to_everybody(two):
    mine, other = two
    for key in (mine, other, None):
        assert scope.foreign(key, "e4b") is None, "an original is read by every experiment"


# --- What another experiment can see


def test_one_experiment_s_files_are_not_in_another(two):
    mine, other = two
    rows = [dict(prompt="Only mine?", answer="yes", id="q0")]
    data = (json.dumps(rows[0]) + "\n").encode()
    workspace.attach(mine, "mine.jsonl", data, "questions", split="development")
    assert [r.name for r in store.load(mine).resources] == ["mine"]
    assert store.load(other).resources == []


def test_one_experiment_s_scripts_are_not_in_another(two):
    mine, other = two
    scripts.write(mine, "mine.py", '"""Mine alone."""\n')
    assert [s["name"] for s in scripts.listing(mine)] == ["mine.py"]
    assert scripts.listing(other) == []


def test_one_experiment_s_stages_are_not_in_another(two):
    mine, other = two
    stages.add(mine, "baseline", "A stage of mine")
    assert len(store.load(mine).stages) == 1
    assert store.load(other).stages == []


def test_an_experiment_is_offered_no_capability_until_it_is_given_one(two):
    mine, other = two
    assert capabilities.specs(mine) == {}, "an experiment starts with none of the lab's"
    assert capabilities.specs(other) == {}
    assert capabilities.specs(None), "the whole shared set exists, it is just not offered"


def test_a_stage_only_ever_starts_from_a_model_its_experiment_holds(two):
    """The list a stage chooses from is its experiment's own models and the originals."""
    mine, other = two
    made = store.folder(other) / "models" / "theirs"
    made.mkdir(parents=True, exist_ok=True)
    known = models.registry()
    offered = {m["id"] for m in known if m["experiment"] in (None, mine)}
    assert "theirs" not in offered, "another experiment's model must not be offered"
    assert {"e4b", "12b"} <= {m["id"] for m in known}, "the originals are offered to everybody"
