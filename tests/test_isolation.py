"""Every experiment is its own. Nothing of one appears in another, and the app owns no use case.

These tests are the guard against the mistake this lab was rebuilt to fix: a method, a schema or a
use case written for one experiment ending up in the shared app, where everybody sees it.
"""

import re
import threading
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from lab import capabilities, pipelines, runs, scope, store, usecases, workspace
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
    store.update(fresh, dict(allowed=["rules"]))
    try:
        kinds, _, problems = capabilities.owned(fresh)
        assert kinds == {}
        assert problems and "wrong.py" in problems[0]
        # What it was handed is still offered. One bad file of its own takes nothing else down.
        assert [k["id"] for k in capabilities.listing(fresh)] == ["rules"]
    finally:
        capabilities.OWNED.pop(fresh, None)


def test_an_edited_file_is_read_again(private):
    assert "only_mine" in capabilities.owned(private)[0]
    (store.folder(private) / "extensions" / "only_mine.py").write_text(
        OWN_KIND.replace("only_mine", "renamed").replace("Only mine", "Renamed"), encoding="utf8"
    )
    kinds = capabilities.owned(private)[0]
    assert "renamed" in kinds and "only_mine" not in kinds


# --- Nothing of the lab's reaches an experiment until its owner puts it there


def test_a_new_experiment_is_offered_nothing_of_the_labs(fresh):
    """The rule the whole lab turns on: an experiment starts empty, like a new video project."""
    assert capabilities.listing(fresh) == []
    assert store.load(fresh).allowed == []
    assert len(capabilities.listing()) >= 19  # The shared set itself is unchanged.


def test_choosing_a_shared_method_writes_the_handover_into_the_experiment(fresh):
    """Picking one for an experiment is the act of handing it over, and it is never silent."""
    workspace.extend(fresh, "knowledge_graph")
    assert store.load(fresh).allowed == ["knowledge_graph"]
    assert [k["id"] for k in capabilities.listing(fresh)] == ["knowledge_graph"]
    with pytest.raises(ValueError, match="Unknown kind"):
        workspace.extend(fresh, "no_such_kind")


def test_allowed_narrows_what_the_forms_offer(fresh):
    store.update(fresh, dict(allowed=["rules", "examples"]))
    offered = {k["id"] for k in capabilities.listing(fresh)}
    assert offered == {"rules", "examples"}
    assert len(capabilities.listing()) > len(offered)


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


# --- Capabilities an experiment defines for itself, with no Python written first


def test_a_described_method_becomes_a_capability_of_one_experiment(fresh):
    """The bridge the lab was missing: one of the described methods, made real inside an experiment.

    Its properties are the catalogue's own words, so nothing here is invented, and the result
    belongs to this experiment exactly as a file of its own would.
    """
    made = client.post(f"/api/experiments/{fresh}/designs", json=dict(source="intent-slot-parsing"))
    assert made.status_code == 200, made.text
    design = made.json()["experiment"]["designs"][0]
    assert design["source"] == "intent-slot-parsing" and design["shape"] == "translator"
    assert [p["name"] for p in design["properties"]] == [
        "intent_set", "slot_types", "parser", "confidence_threshold"
    ]
    assert design["simple"] and design["how"] and design["example"]  # What the information icon shows.
    mine = capabilities.specs(store.load(fresh))
    assert mine[design["id"]]["owner"] == fresh
    for other in ("EXP-000", "EXP-001"):
        assert design["id"] not in capabilities.specs(store.load(other))
    assert design["id"] not in capabilities.KINDS


def test_a_capability_can_be_defined_from_nothing_with_its_own_properties(fresh):
    """No list covers every method, so a shape plus the engineer's own properties has to be enough."""
    started = client.post(f"/api/experiments/{fresh}/designs",
                          json=dict(shape="context-provider", name="Plant rules"))  # fmt: skip
    assert started.status_code == 200, started.text
    ident = started.json()["experiment"]["designs"][0]["id"]
    changed = client.patch(f"/api/experiments/{fresh}/designs/{ident}", json=dict(
        simple="Adds our own plant rules to every question.",
        properties=[dict(name="limit", label="How many lines at most", kind="number", value=40),
                    dict(name="heading", label="Heading above them", kind="text", value="RULES")],
        slots=[dict(role="safety", label="Safety rules", kind="rules", why="Our own"),
               dict(role="limits", label="Operating limits", kind="table", many=True, required=False, why="Any number")],
        measures=["rules cited"],
    ))  # fmt: skip
    assert changed.status_code == 200, changed.text
    spec = capabilities.spec_for(ident, store.load(fresh))
    assert spec["status"] == "ready" and spec["owner"] == fresh
    assert [s["name"] for s in spec["settings"]] == ["limit", "heading"]
    assert [n["role"] for n in spec["needs"]] == ["safety", "limits"]
    # A shape the lab understands runs with no code at all, from the design itself.
    assert ident in capabilities.classes(store.load(fresh))


def test_a_defined_capability_puts_the_experiments_own_files_into_the_prompt(fresh):
    """It has to actually run, not merely be describable."""
    client.post(f"/api/experiments/{fresh}/designs", json=dict(shape="context-provider", name="Rules"))
    ident = store.load(fresh).designs[0].id
    client.patch(f"/api/experiments/{fresh}/designs/{ident}", json=dict(
        properties=[dict(name="limit", label="Lines at most", kind="number", value=2),
                    dict(name="heading", label="Heading", kind="text", value="RULES")],
        slots=[dict(role="safety", label="Safety", kind="rules", why="ours")],
    ))  # fmt: skip
    e = store.load(fresh)
    spec, cls = capabilities.spec_for(ident, e), capabilities.classes(e)[ident]
    bound = cls(spec, store.Capability(id="r", kind=ident, name="Rules"),
                dict(safety={"lockout": "before entry", "max_temp": "85 C", "ignored": "past the limit"}))  # fmt: skip
    text = bound.prompt(None)
    assert text.startswith("RULES\nSafety:")
    assert "lockout: before entry" in text and "max_temp: 85 C" in text
    assert "ignored" not in text  # The engineer's own limit is obeyed.


def test_a_shape_that_needs_code_gets_a_starter_in_the_experiments_own_folder(fresh):
    """When the lab cannot run a shape, it hands over working Python instead of a dead end."""
    client.post(f"/api/experiments/{fresh}/designs", json=dict(shape="engine", name="My solver"))
    ident = store.load(fresh).designs[0].id
    assert capabilities.spec_for(ident, store.load(fresh))["status"] == "code"
    wrote = client.post(f"/api/experiments/{fresh}/designs/{ident}/starter")
    assert wrote.status_code == 200, wrote.text
    file = store.folder(fresh) / "extensions" / f"{ident}.py"
    assert file.is_dir() is False and file.exists()
    assert "class" in file.read_text("utf8") and ident in file.read_text("utf8")
    # Written twice would quietly overwrite the engineer's work.
    assert client.post(f"/api/experiments/{fresh}/designs/{ident}/starter").status_code == 422
    capabilities.OWNED.pop(fresh, None)


def test_a_starter_keeps_the_options_and_limits_of_every_property(fresh):
    """They were dropped once. The page then had a choice with nothing to choose from, and went blank."""
    client.post(f"/api/experiments/{fresh}/designs", json=dict(shape="engine", name="My solver"))
    ident = store.load(fresh).designs[0].id
    asked = [dict(name="order", label="Order", kind="choice", options=["role first", "years first"], value="role first"),
             dict(name="depth", label="Depth", kind="number", low=1, high=5, value=2)]
    assert client.patch(f"/api/experiments/{fresh}/designs/{ident}", json=dict(properties=asked)).status_code == 200
    assert client.post(f"/api/experiments/{fresh}/designs/{ident}/starter").status_code == 200
    order, depth = next(o for o in client.get(f"/api/experiments/{fresh}").json()["offers"] if o["id"] == ident)["settings"]
    assert order["options"] == ["role first", "years first"] and order["default"] == "role first"
    assert (depth["min"], depth["max"], depth["default"]) == (1, 5, 2)
    # Written by hand, a choice can still name no options. It becomes a field to type in.
    file = store.folder(fresh) / "extensions" / f"{ident}.py"
    file.write_text(file.read_text("utf8").replace(", options=['role first', 'years first']", ""), "utf8")
    capabilities.OWNED.pop(fresh, None)
    offers = client.get(f"/api/experiments/{fresh}").json()["offers"]
    assert next(o for o in offers if o["id"] == ident)["settings"][0]["kind"] == "text"
    capabilities.OWNED.pop(fresh, None)


def test_a_change_to_an_experiment_is_seen_at_once_and_never_shared_by_accident(fresh):
    first = store.load(fresh)
    first.capabilities.append("not saved")
    assert store.load(fresh).capabilities == []
    file = store.folder(fresh) / "experiment.yaml"
    file.write_text(file.read_text("utf8").replace("A test experiment", "A best experiment"), "utf8")
    assert store.load(fresh).name == "A best experiment"


def test_a_design_with_a_mistake_is_refused_with_the_reason(fresh):
    started = client.post(f"/api/experiments/{fresh}/designs", json=dict(shape="context-provider"))
    ident = started.json()["experiment"]["designs"][0]["id"]
    bad = client.patch(f"/api/experiments/{fresh}/designs/{ident}",
                       json=dict(slots=[dict(role="x", label="X", kind="not_a_file_kind")]))  # fmt: skip
    assert bad.status_code == 422 and "not a kind of file" in bad.json()["detail"]
    assert client.post(f"/api/experiments/{fresh}/designs", json=dict(shape="no_such_shape")).status_code == 422
    assert client.post(f"/api/experiments/{fresh}/designs", json=dict(source="no-such-method")).status_code == 422


# --- Handing one over, and taking it back


def test_a_capability_is_shared_only_when_its_owner_hands_it_over(fresh):
    """The other half of the rule: private by default, universal only by a deliberate act."""
    client.post(f"/api/experiments/{fresh}/designs", json=dict(shape="context-provider", name="Shared rules"))
    ident = store.load(fresh).designs[0].id
    assert ident not in capabilities.KINDS  # Until it is handed over, the lab has never heard of it.
    try:
        handed = client.post(f"/api/experiments/{fresh}/designs/{ident}/share")
        assert handed.status_code == 200, handed.text
        assert handed.json()["wrote"] == f"templates/{ident}.yaml"
        capabilities.specs(None)
        assert ident in capabilities.KINDS  # Now every experiment may be handed it.
        assert client.get("/api/shared").json()["problems"] == []
        # Available is not the same as given: another experiment still holds none of it.
        assert ident not in {k["id"] for k in capabilities.listing(store.load("EXP-000"))}
        assert client.post(f"/api/experiments/{fresh}/designs/{ident}/share").status_code == 422
    finally:
        client.delete(f"/api/shared/{ident}")
        capabilities.specs(None)
    assert ident not in capabilities.KINDS  # Taking it back removes it, not merely stops adding it.


# --- Models. What one experiment made is not there for another one


@pytest.fixture
def pair(fresh):
    """Two experiments. The first one made a model and an adapter, each with a name of its own."""
    other = store.create(name="Another experiment", goal="measure").id
    for kind, name in (("models", "made-" + fresh), ("adapters", "learned-" + fresh)):
        (store.folder(fresh) / kind / name).mkdir(parents=True)
    return fresh, other, "made-" + fresh, "learned-" + fresh


def said(**request):
    """What the lab answers to a chat or a measurement. Nothing here gets as far as loading a model."""
    heard = []
    runs.execute(runs.Request.model_validate(request), threading.Event(), heard.append)
    return [e["message"] for e in heard if e["type"] == "error"]


def test_a_model_belongs_to_the_experiment_that_made_it(pair):
    mine, other, made, learned = pair
    scope.require(mine, made)
    scope.require(mine, learned, kind="adapters")
    scope.require(other, "an-original")
    for name, kind in ((made, "models"), (learned, "adapters")):
        with pytest.raises(ValueError, match=f"belongs to {mine}"):
            scope.require(other, name, kind=kind)
        with pytest.raises(ValueError, match=f"belongs to {mine}"):
            scope.require(None, name, kind=kind)
    # The owner's own list is the way to hand a model over. An adapter has no such list.
    store.update(other, dict(models=[made]))
    scope.require(other, made)


@pytest.mark.parametrize("op", ["chat", "load", "impact", "scan", "trace"])
def test_nothing_runs_on_a_model_of_another_experiment(pair, op):
    mine, other, made, learned = pair
    asked = dict(op=op, prompt="Hello")
    for target in (dict(model=made), dict(model="an-original", adapter=learned)):
        assert f"belongs to {mine}" in said(experiment=other, targets=[target], **asked)[0]
    assert "belongs to" not in " ".join(said(experiment=mine, targets=[dict(model=made)], **asked))


def test_no_job_or_test_starts_on_a_model_of_another_experiment(pair):
    mine, other, made, learned = pair
    for pipeline, values in (
        ("qlora", dict(model=made)),
        ("benchmark", dict(model=made)),
        ("average", dict(model=made, second=made)),
    ):
        with pytest.raises(ValueError, match=f"belongs to {mine}"):
            pipelines.command(pipeline, values, other)
        # The owner gets further: only the missing weights stop it.
        with pytest.raises(ValueError, match="not available"):
            pipelines.command(pipeline, values, mine)
