"""Every experiment is its own. Nothing of one appears in another, and the app owns no use case.

These tests are the guard against the mistake this lab was rebuilt to fix: a method, a schema or a
use case written for one experiment ending up in the shared app, where everybody sees it.
"""

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from lab import capabilities, store, usecases, workspace
from lab.api import app
from lab.usecases import task_for

client = TestClient(app)

ROOT = Path(__file__).parents[1]
OWN_KIND = '''"""A capability that belongs to one experiment only."""

from lab.capabilities import Bound, add


@add("only_mine", "Only mine", "around", "Belongs to one experiment.", "Adds one line.")
class OnlyMine(Bound):
    def prompt(self, case):
        return "This came from the experiment's own folder."
'''
OWN_TASK = '''"""A way of asking and grading that belongs to one experiment only."""

from lab.tasks import ExperimentTask


class MyTask(ExperimentTask):
    def __init__(self, folder, experiment):
        super().__init__(experiment)
        self.home = folder


TASK = MyTask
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


# --- Choosing the plug-in and the offered methods, without editing a file by hand


def test_a_plugin_can_be_chosen_through_the_app(fresh):
    """The rule is to change experiment.yaml through the app, so the app has to be able to."""
    place = store.folder(fresh) / "plugins"
    place.mkdir(exist_ok=True)
    (place / "my_task.py").write_text(OWN_TASK, encoding="utf8")
    assert client.get(f"/api/experiments/{fresh}").json()["plugins"]["own"] == ["my_task"]
    body = client.patch(f"/api/experiments/{fresh}", json=dict(plugin="my_task")).json()
    assert body["experiment"]["plugin"] == "my_task"
    assert type(task_for(fresh)).__name__ == "MyTask"
    back = client.patch(f"/api/experiments/{fresh}", json=dict(plugin="")).json()
    assert back["experiment"]["plugin"] is None


def test_a_plugin_the_experiment_does_not_have_is_refused(fresh):
    answer = client.patch(f"/api/experiments/{fresh}", json=dict(plugin="not_written_yet"))
    assert answer.status_code == 422
    assert "plugins/not_written_yet.py" in answer.json()["detail"]


def test_the_offered_methods_can_be_narrowed_through_the_app(fresh):
    body = client.patch(f"/api/experiments/{fresh}", json=dict(allowed=["rules", "examples"])).json()
    assert {k["id"] for k in body["offers"]} == {"rules", "examples"}
    assert len(body["shared"]) == len(capabilities.KINDS)  # The full list stays, to choose from.
    assert client.patch(f"/api/experiments/{fresh}", json=dict(allowed=["made_up"])).status_code == 422


def test_a_new_experiment_says_where_its_own_files_go(fresh):
    home = store.folder(fresh)
    assert [name for name in store.LAYOUT if not (home / name).is_dir()] == []
    readme = (home / "README.md").read_text("utf8")
    assert "extensions/" in readme and "plugins/" in readme and fresh in readme


def test_a_typo_in_a_new_capability_is_reported_against_its_file(private):
    """A wrong value in one field must name the file, not break the experiment's page."""
    bad = store.folder(private) / "extensions" / "wrong_place.py"
    bad.write_text(OWN_KIND.replace("only_mine", "wrong_place").replace('"around"', '"somewhere"'), encoding="utf8")
    capabilities.OWNED.pop(private, None)
    problems = capabilities.owned(private)[2]
    assert any("wrong_place.py" in p and "somewhere" in p for p in problems), problems
    capabilities.listing(private)  # The page still builds, with the sound kinds.
    assert "only_mine" in capabilities.specs(private)
    bad.unlink()
    capabilities.OWNED.pop(private, None)


def test_a_table_is_read_as_rows_like_any_other_record_file(fresh):
    rid = workspace.attach(fresh, "rows.csv", b"name,unit\nnorth,km\nsouth,km\n", "table",
                           source="a test", made_by="a test").id  # fmt: skip
    assert task_for(fresh).read(rid) == [dict(name="north", unit="km"), dict(name="south", unit="km")]


def test_a_file_in_a_shape_of_its_own_can_be_read_by_the_code_written_for_it(fresh):
    """"Other data" exists for an experiment's own code. That code has to be able to read it."""
    rows = workspace.attach(fresh, "own.jsonl", b'{"a": 1}\n{"a": 2}\n', "other",
                            source="a test", made_by="a test").id  # fmt: skip
    deep = workspace.attach(fresh, "own.json", b'{"depot": {"gates": ["north", "south"]}}', "other",
                            source="a test", made_by="a test").id  # fmt: skip
    task = task_for(fresh)
    assert task.read(rows) == [dict(a=1), dict(a=2)]
    assert task.read(deep)["depot"]["gates"] == ["north", "south"]
