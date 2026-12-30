"""The mentor use case, its techniques and the benchmark report. No model is loaded.

This test belongs to EXP-000 and lives in its folder, next to the plug-in it checks. It is
collected with the lab's own tests, so `./start.sh check` still runs it.
"""

import itertools
import json

import pytest

from lab import benchmark, store, techniques
from lab.data import check, render
from lab.usecases import module, task_for

mentor = module("EXP-000", "mentor")

HOME = store.folder("EXP-000")
CASES = mentor.Mentor(HOME).cases("demo", allow_draft=True)
RIGHT = CASES[3].key.expected  # Sarah after the correction to France


def judge(change, ids=("verification", "symbolic_executor")):
    answer = {**json.loads(RIGHT.model_dump_json()), **change}
    return CASES[3].judge(json.dumps(answer), ids)


def test_spec_demo_outcomes():
    found = [(c.key.expected.decision, c.key.expected.reason) for c in CASES]
    assert found == [
        ("ineligible", "role"), ("eligible", "match"),
        ("ineligible", "experience"), ("eligible", "match"),
    ]  # fmt: skip


def test_two_implementations_agree_everywhere():
    tables, count = mentor.Tables(HOME), 0
    options = [("mentoring", "consultation", None), ("software", "manufacturing", None), ("DE", "FR", None)]
    for org, member in tables.members:
        case = mentor.Case(dict(id="x", org=org, member=member, turns=["?"]), tables)
        for values in itertools.product(*options):
            fields = dict(zip(("mode", "industry", "market"), values))
            expected, sets = mentor.reference(tables, org, member, fields)
            decision, reason, walked = case.walk(expected.criteria)
            assert (decision, reason) == (expected.decision, expected.reason)
            assert sorted(map(sorted, walked)) == sorted(sets)
            count += 1
    assert count == 27 * len(tables.members)


def test_right_answer_passes_every_check():
    result = judge({})
    assert result["score"]["total"] and all(c["ok"] for c in result["checks"])
    assert result["assisted"]["correct"]


@pytest.mark.parametrize(
    "change, failed",
    [
        (dict(evidence=[*RIGHT.evidence, "itla/event/invented"]), "Citations exist"),
        (dict(evidence=RIGHT.evidence[:2]), "Evidence is complete"),
        (dict(decision="ineligible", reason="experience"), "Policy was followed"),
        (dict(ask_for="market"), "Clarification matches"),
    ],
)
def test_wrong_answers_are_caught_and_never_repaired(change, failed):
    result = judge(change)
    assert failed in {c["name"] for c in result["checks"] if not c["ok"]}
    assert not result["score"]["total"]
    assert result["prediction"] == {**RIGHT.model_dump(), **change}


def test_wrong_reading_gets_past_the_checker_but_not_the_score():
    """Limits of verification: rules cannot know the member meant another market."""
    case = CASES[2]
    fields = dict(mode="mentoring", industry="software", market="FR")
    wrong = mentor.reference(case.tables, case.org, case.member, fields)[0]
    result = case.judge(wrong.model_dump_json(), ["verification"])
    assert all(c["ok"] for c in result["checks"])
    assert not result["score"]["interpretation"] and not result["score"]["total"]


@pytest.mark.parametrize("text", ["", "Yes", '{"decision":"eligible"}', '{"a":1,"a":2}', "[" * 9999])
def test_unusable_text_scores_zero(text):
    result = CASES[3].judge(text, ["verification", "symbolic_executor"])
    assert result["error"] and result["prediction"] is None
    assert not result["score"]["total"] and result["assisted"] is None


def test_code_fence_is_a_format_error_only():
    result = CASES[3].judge(f"```json\n{RIGHT.model_dump_json()}\n```", [])
    assert result["score"]["content"] and not result["score"]["total"]


def test_evidence_stays_inside_the_member_and_organization():
    for case in CASES:
        for ids in ([], list(techniques.REGISTRY)):
            text = case.messages(ids)[0][0]["content"]
            others = {m for o, m in case.tables.members if o == case.org} - {case.member}
            assert not any(f"{case.org}/member/{m}" in text for m in others)
            assert ("guild/" in text) == (case.org == "guild")


def test_constrained_output_allows_only_this_case():
    allowed = CASES[3].grammar(["constrained_output"])["properties"]["evidence"]["items"]["enum"]
    assert set(RIGHT.evidence) <= set(allowed) and not any("guild" in a for a in allowed)
    assert "enum" not in mentor.Case.schema["properties"]["evidence"]["items"]


def test_techniques_are_plugins():
    seen = {t["id"] for t in techniques.listing()}
    assert {"semantic_parsing", "knowledge_graph", "multi_hop", "rules", "verification"} <= seen
    with pytest.raises(ValueError, match="Not available"):
        techniques.select(["nope"])
    try:

        @techniques.register
        class Extra(techniques.Technique):
            id, name = "extra", "Extra"

            def prompt(self, case):
                return "EXTRA SECTION"

        assert "EXTRA SECTION" in CASES[0].messages(["extra"])[0][0]["content"]
        with pytest.raises(ValueError, match="already used"):
            techniques.register(Extra)
    finally:
        techniques.REGISTRY.pop("extra")


def test_drafts_and_test_data_are_protected():
    with pytest.raises(ValueError, match="not approved"):
        task_for("EXP-000").cases("demo")
    for split in ("demo", "test"):
        with pytest.raises(ValueError, match="never be used for training"):
            render(split, "x", "EXP-000")
    assert check("EXP-000")[1]


def test_from_intents_to_training_rows():
    home = HOME
    case = dict(id="t1", org="itla", member="robert", turns=["Can Robert mentor me? French software."])
    intent = dict(id="t1", mode="mentoring", industry="software", market="FR", family="f1")
    (home / "data/cases/train.jsonl").write_text(json.dumps(case))
    with pytest.raises(ValueError, match="one line per case"):
        mentor.draft_keys(home, "train")
    (home / "data/intents").mkdir(exist_ok=True)
    (home / "data/intents/train.jsonl").write_text(json.dumps(intent))
    mentor.draft_keys(home, "train")
    with pytest.raises(ValueError, match="not approved"):
        render("train", "mine", "EXP-000")
    with pytest.raises(ValueError, match="No such case"):
        mentor.approve(home, "train", "A person", ["nope"])
    assert mentor.approve(home, "train", "A person") == 1
    with pytest.raises(ValueError, match="approved keys"):
        mentor.draft_keys(home, "train")
    file, count = render("train", "mine", "EXP-000")
    row = json.loads((home / file).read_text())
    assert count == 1 and json.loads(row["answer"])["decision"] == "eligible"


def test_a_stale_key_stops_the_run(monkeypatch):
    read = mentor.read

    def stale(home, kind, split):
        rows = read(home, kind, split)
        if kind == "keys":
            rows[0]["source_hash"] = "0" * 64
        return rows

    monkeypatch.setattr(mentor, "read", stale)
    with pytest.raises(ValueError, match="source tables changed"):
        task_for("EXP-000").cases("demo", allow_draft=True)


def test_benchmark_and_report(monkeypatch):
    def run(*args):
        return benchmark.run(benchmark.parser().parse_args(["run", "--experiment=EXP-000", "--set=demo", "--allow-draft", *args]))

    good = run("--model", "rules")
    monkeypatch.setattr(benchmark, "control", lambda name, case, experiment: "{}")
    bad = run("--model", "keywords")
    result = benchmark.compare([good, bad])
    assert result["runs"][0]["summary"]["accuracy"] == 1
    assert result["runs"][1]["retention"] == dict(hits=0, total=4)
    assert len(result["runs"][1]["lost"]) == 4
    text = benchmark.markdown(result)
    assert "100.0% (4/4)" in text and "not been checked" in text
    with pytest.raises(ValueError):
        benchmark.compare([good])
    with pytest.raises(KeyError):
        benchmark.load("../secrets")

    folder = HOME / "tests" / ("a" * 32)
    folder.mkdir()
    old = dict(id="a" * 32, status="running", created="2020", label="", model="x")
    (folder / "manifest.json").write_text(json.dumps(old))
    assert benchmark.listing("EXP-000")[-1]["status"] == "interrupted"


def test_a_person_can_overrule_a_mark():
    opts = ["run", "--experiment=EXP-000", "--set=demo", "--allow-draft", "--model=rules"]
    run = benchmark.run(benchmark.parser().parse_args(opts))
    after = benchmark.grade(run, "demo-01", False, "Too short", "A person")
    row = after["rows"][0]
    assert after["summary"]["correct"] == 3 and row["automatic"] is True and row["grade"]["by"] == "A person"
    assert benchmark.grade(run, "demo-01", None)["summary"]["correct"] == 4
    with pytest.raises(KeyError):
        benchmark.grade(run, "nope", True)
