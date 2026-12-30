"""Every experiment is its own. Nothing of one appears in another, and the app owns no use case.

These tests are the guard against the mistake this lab was rebuilt to fix: a method, a schema or a
use case written for one experiment ending up in the shared app, where everybody sees it.
"""

import re
from pathlib import Path

import pytest

from lab import capabilities, store, usecases, workspace
from lab.usecases import task_for

ROOT = Path(__file__).parents[1]
OWN_KIND = '''"""A capability that belongs to one experiment only."""

from lab.capabilities import Bound, add


@add("only_mine", "Only mine", "around", "Belongs to one experiment.", "Adds one line.")
class OnlyMine(Bound):
    def prompt(self, case):
        return "This came from the experiment's own folder."
'''


@pytest.fixture
def private(fresh):
    """An experiment with a capability of its own, written into its extensions folder."""
    place = store.folder(fresh) / "extensions"
    place.mkdir(exist_ok=True)
    (place / "only_mine.py").write_text(OWN_KIND, encoding="utf8")
    yield fresh
    capabilities.OWNED.pop(fresh, None)


# --- Capabilities an experiment keeps for itself


def test_an_experiments_own_capability_is_offered_only_to_it(private, fresh):
    mine = {k["id"] for k in capabilities.listing(private)}
    assert "only_mine" in mine
    assert capabilities.spec_for("only_mine", private)["owner"] == private
    assert "only_mine" not in {k["id"] for k in capabilities.listing()}
    assert "only_mine" not in capabilities.KINDS
    other = store.create(name="Another experiment", goal="measure").id
    assert "only_mine" not in {k["id"] for k in capabilities.listing(other)}
    assert capabilities.spec_for("only_mine", other) is None


def test_a_private_capability_runs_for_its_owner(private):
    workspace.extend(private, "only_mine")
    found = task_for(private).techniques()
    assert [t.id for t in found] == ["only_mine"]
    assert "experiment's own folder" in found[0].prompt(None)


def test_another_experiment_cannot_borrow_a_private_capability(private, fresh):
    workspace.extend(private, "only_mine")
    taker = store.create(name="The taker", goal="measure").id
    with pytest.raises(ValueError, match="belongs to .* alone"):
        workspace.borrow(taker, private, "only_mine")


def test_a_broken_file_is_reported_and_does_not_stop_the_experiment(fresh):
    place = store.folder(fresh) / "extensions"
    place.mkdir(exist_ok=True)
    (place / "wrong.py").write_text("this is not python(", encoding="utf8")
    try:
        kinds, _, problems = capabilities.owned(fresh)
        assert kinds == {}
        assert problems and "wrong.py" in problems[0]
        assert capabilities.listing(fresh)  # The shared kinds are still offered.
    finally:
        capabilities.OWNED.pop(fresh, None)


def test_an_edited_file_is_read_again(private):
    assert "only_mine" in capabilities.owned(private)[0]
    (store.folder(private) / "extensions" / "only_mine.py").write_text(
        OWN_KIND.replace("only_mine", "renamed").replace("Only mine", "Renamed"), encoding="utf8"
    )
    kinds = capabilities.owned(private)[0]
    assert "renamed" in kinds and "only_mine" not in kinds


# --- An experiment may narrow the shared set


def test_allowed_narrows_what_the_forms_offer(fresh):
    store.update(fresh, dict(allowed=["rules", "examples"]))
    offered = {k["id"] for k in capabilities.listing(fresh)}
    assert offered == {"rules", "examples"}
    assert len(capabilities.listing()) > len(offered)
    with pytest.raises(ValueError, match="not offered to this experiment"):
        workspace.extend(fresh, "knowledge_graph")
    with pytest.raises(ValueError, match="Unknown kind"):
        workspace.extend(fresh, "no_such_kind")


def test_a_capability_already_held_keeps_working_when_the_list_narrows(fresh):
    workspace.extend(fresh, "instructions")
    store.update(fresh, dict(allowed=["rules"]))
    assert capabilities.spec_for("instructions", fresh)["id"] == "instructions"


# --- Plug-ins belong to the experiment, not to the app


def test_a_plugin_is_found_in_the_experiments_own_folder():
    mine, shared = usecases.classes("EXP-000")
    assert mine == ["mentor"] and shared == []
    assert type(task_for("EXP-000")).__name__ == "Mentor"
    assert usecases.module("EXP-000", "mentor").TASK is usecases.own("EXP-000", "mentor")


def test_an_unknown_plugin_says_where_to_put_it(fresh):
    e = store.load(fresh)
    e.plugin = "nothing_here"
    store.save(e)
    with pytest.raises(ValueError, match="plugins/nothing_here.py"):
        task_for(fresh)


def test_the_lab_never_branches_on_which_plugin_an_experiment_uses():
    """This is the rule that was broken: `if experiment.plugin == "mentor"` in shared code.

    The lab asks the task what it offers. It must never ask which use case it is, and it must
    never import an experiment's own plug-in. Example text is not code, so prose is allowed.
    """
    guilty = []
    for file in sorted(ROOT.joinpath("lab").rglob("*.py")):
        for no, line in enumerate(file.read_text("utf8").splitlines(), 1):
            where = f"{file.relative_to(ROOT)}:{no}"
            if re.search(r"\.plugin\s*(==|!=|in\b)", line):
                guilty.append(f"{where} branches on the plug-in: {line.strip()}")
            if re.search(r"^\s*(from|import)\s+.*usecases\.\w", line):
                guilty.append(f"{where} imports one experiment's plug-in: {line.strip()}")
    assert not guilty, "; ".join(guilty)


def test_every_task_answers_the_same_questions():
    """Both the file-only task and a plug-in offer the hooks the lab asks for."""
    wanted = ("techniques", "for_set", "splits", "scopes", "cases", "adhoc", "summarize",
              "controls", "control", "graphs", "graph", "check")  # fmt: skip
    for key in ("EXP-000", "EXP-001"):
        task = task_for(key)
        missing = [name for name in wanted if not callable(getattr(task, name, None))]
        assert not missing, f"{key} ({type(task).__name__}) is missing {', '.join(missing)}"
