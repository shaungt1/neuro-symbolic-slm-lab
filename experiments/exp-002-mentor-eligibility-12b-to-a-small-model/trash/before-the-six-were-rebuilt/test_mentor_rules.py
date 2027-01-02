"""This experiment's own tests. ./start.sh check runs them with the rest.

They prove the two capabilities defined here against the owner's own reviewed answers. The reviewed
answers are the measure: if a test here fails, the code is wrong, not the data.
"""

import importlib.util
import json
from pathlib import Path

import pytest

from lab import capabilities, store

HERE = Path(__file__).resolve().parents[1]
KEY = "EXP-002"


def load(name):
    """One of this experiment's own capability files, loaded the way the lab loads it."""
    spec = importlib.util.spec_from_file_location(f"_test_{name}", HERE / "extensions" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    capabilities._into, capabilities._owner = ({}, {}), KEY
    try:
        spec.loader.exec_module(module)
    finally:
        capabilities._into = capabilities._owner = None
    return module


def made(cls, **settings):
    part = cls.__new__(cls)
    part.settings, part.files = settings, {}
    return part


def records(name):
    """The untouched records this experiment holds, as the owner's pipeline wrote them."""
    e = store.load(KEY)
    found = next((r for r in e.resources if r.id == f"{name}-records"), None)
    if not found:
        pytest.skip(f"{KEY} does not hold {name}-records")
    path = store.locate(e, found)
    return [json.loads(line) for line in path.read_text("utf-8").splitlines() if line.strip()]


@pytest.mark.parametrize("split", ["test", "development", "train"])
def test_the_rules_reproduce_every_reviewed_decision(split):
    """220 reviewed cases: the decision, the reason and the exact evidence, with nothing tuned."""
    engine = made(load("policy_rules").PolicyRules, order="role", on_missing="insufficient")
    rows = records(split)
    assert rows, f"{split} has no records"
    for row in rows:
        want = row["gold"]
        got = engine.decide(row["input"], want["criteria"])
        where = f"{split} {row['id']} ({want['decision']}/{want['reason']})"
        assert got["decision"] == want["decision"], f"{where}: decided {got['decision']}"
        assert got["reason"] == want["reason"], f"{where}: reason {got['reason']}"
        assert sorted(got["evidence"]) == sorted(want["evidence"]), f"{where}: evidence {got['evidence']}"


def test_the_rules_do_not_depend_on_the_order_of_the_records():
    """The owner's cases reverse the events on purpose. Reversing them must change no citation."""
    engine = made(load("policy_rules").PolicyRules, order="role", on_missing="insufficient")
    for row in records("test"):
        case = row["input"]
        flipped = dict(case, events=list(reversed(case.get("events") or [])),
                       companies=list(reversed(case.get("companies") or [])))  # fmt: skip
        assert engine.decide(flipped, row["gold"]["criteria"]) == engine.decide(case, row["gold"]["criteria"]), row["id"]


def test_the_checker_passes_the_owners_own_exam():
    """A checker nobody checked proves nothing about a model, so it sits the exam first."""
    checker = made(load("answer_checker").AnswerChecker, strict=True, checks="")
    cases = {r["id"]: r for r in records("demo")}
    e = store.load(KEY)
    exam_file = next((r for r in e.resources if r.id == "verifier"), None)
    if not exam_file:
        pytest.skip(f"{KEY} does not hold the checker's exam")
    exam = [json.loads(line) for line in store.locate(e, exam_file).read_text("utf-8").splitlines() if line.strip()]
    assert len(exam) == 32, f"the exam has {len(exam)} answers"
    for row in exam:
        case = cases.get(row["id"], {})
        verdict, why = checker.verdict(row["response"], case.get("input"), case.get("gold"))
        assert verdict == row["expected"], f"{row['id']} {row['mutation']}: got {verdict} ({why})"


def test_the_checker_reports_only_the_checks_it_was_asked_to_run():
    """The `checks` property has to actually narrow the work, or it is decoration."""
    checker = made(load("answer_checker").AnswerChecker, strict=True, checks="evidence")
    assert checker.wanted() == ["evidence"]
    # A structural fault is passed over when only the evidence check is asked for.
    verdict, _ = checker.verdict('{"decision": "eligible"}')
    assert verdict == "pass"
    every = made(load("answer_checker").AnswerChecker, strict=True, checks="")
    assert every.verdict('{"decision": "eligible"}')[0] == "format"


def test_both_capabilities_belong_to_this_experiment_alone():
    """The rule the lab turns on. These read the owner's private data and must never leak."""
    mine = capabilities.specs(store.load(KEY))
    for ident in ("policy_rules", "answer_checker"):
        assert mine[ident]["owner"] == KEY
        assert ident not in capabilities.KINDS
        for other in ("EXP-000", "EXP-001"):
            assert ident not in capabilities.specs(store.load(other))


def question(record, answer):
    """One question the way the lab builds it, so a capability is called exactly as it will be."""
    from lab import tasks
    e = store.load(KEY)
    task = tasks.ExperimentTask(e)
    row = dict(id=record["id"], prompt="n/a", answer=record["gold"])
    q = tasks.Question(row, task)
    q.record = record  # the untouched record the capabilities read
    return q, answer


@pytest.mark.parametrize("said", [
    '{"criteria": {}, "decision": "eligible", "reason": "match", "evidence": []}',  # well formed
    "I think she is eligible.",                                                      # not JSON at all
    "null",                                                                          # JSON, but not an object
    "",                                                                              # nothing at all
])
def test_both_capabilities_survive_whatever_the_model_says(said):
    """The lab hands over whatever came back. Neither capability may end the answer with an error.

    Both of these shipped broken: the rules returned no `outcome`, which the lab reads by name, and
    the checker returned its checks as an object where the lab adds a list. Testing the rule logic
    on its own never found either, because neither fault is in the logic.
    """
    from lab import tasks
    rules_cap = made(load("policy_rules").PolicyRules, order="role", on_missing="insufficient")
    checker = made(load("answer_checker").AnswerChecker, checks="", strict=False)
    record = records("development")[0]
    q, answer = question(record, said)
    prediction, _ = tasks.parse_json(answer)

    found = rules_cap.after(q, prediction) or {}
    assisted = found.get("assisted")
    if assisted is not None:
        assert isinstance(assisted.get("outcome"), dict), "the lab reads assisted['outcome'] by name"
        assert assisted.get("decision"), "the lab shows assisted['decision'] on its own"

    checks = (checker.after(q, prediction) or {}).get("checks")
    assert isinstance(checks, list), "the lab does result['checks'] += this, so a dict is torn into its keys"
    assert all(isinstance(c, dict) and {"name", "ok", "detail"} <= set(c) for c in checks)


def test_a_whole_answer_is_marked_without_an_error():
    """The real path: everything a capability returns, joined into one result by the lab."""
    record = records("development")[0]
    q, _ = question(record, "")
    q.task.techniques = lambda: []          # no shared capability, just the marking path
    result = q.judge(json.dumps(record["gold"]), [])
    assert result["prediction"], "the model's own answer is kept, never edited"
    assert result["error"] is None


def case_graphs():
    e = store.load(KEY)
    found = next((r for r in e.resources if r.id == "case-graphs"), None)
    if not found:
        pytest.skip("EXP-002 does not hold the per-case graphs")
    return json.loads(store.locate(e, found).read_text("utf8"))


@pytest.mark.parametrize("split", ["test", "development", "train"])
def test_every_record_an_answer_must_cite_is_in_that_case_s_own_graph(split):
    """Retrieval is scored apart from the model, so it has to be right before a model is asked.

    The owner's specification: "an omitted project is a retrieval defect, while attributing a
    supplied project to the wrong company is a model error." A record the lookup never supplied
    cannot be cited, so any miss here would be counted against the model for no reason.
    """
    graph = load("case_graph")
    graphs = case_graphs()
    missed, checked = [], 0
    for record in records(split):
        held = graphs.get(record["id"])
        if not held:
            continue
        member = ((record.get("input") or {}).get("member") or {}).get("ref")
        _, reached = graph.walk(held, member)
        for ref in record["gold"].get("evidence") or []:
            checked += 1
            if ref not in reached:
                missed.append((record["id"], ref))
    assert checked, f"{split} cited nothing at all"
    assert not missed, f"{len(missed)} references the answer cites are not retrieved, e.g. {missed[:3]}"


def test_another_member_s_work_stays_out_of_what_is_retrieved():
    """The whole point of the graph: company experience is not personal leadership."""
    graph = load("case_graph")
    graphs = case_graphs()
    for record in records("development"):
        held = graphs.get(record["id"])
        if not held:
            continue
        mine = ((record.get("input") or {}).get("member") or {}).get("ref")
        others = [n["id"] for n in held["nodes"] if n.get("kind") == "Member" and n["id"] != mine]
        if not others:
            continue
        _, reached = graph.walk(held, mine)
        theirs = {e["target"] for e in held["edges"] if e.get("source") in others and e.get("relation") == "LED"}
        only_theirs = theirs - {e["target"] for e in held["edges"] if e.get("source") == mine and e.get("relation") == "LED"}
        assert not (only_theirs & set(reached)), f"{record['id']} retrieved another member's project"
        return  # one case with a second member is enough to prove the rule


def test_the_records_a_case_shows_carry_their_own_links():
    """Multi-hop needs the chain on the page: the project, its company and its market."""
    graph = load("case_graph")
    graphs = case_graphs()
    record = records("development")[0]
    held = graphs[record["id"]]
    member = ((record.get("input") or {}).get("member") or {}).get("ref")
    shown = graph.describe(*graph.walk(held, member)[:1], held["edges"])
    assert "EXPANSION" in shown, "the projects themselves must be shown, whatever the graph calls them"
    assert "for company" in shown and "in market" in shown, "a project must show what it reaches"
    for ref in record["gold"].get("evidence") or []:
        assert ref in shown, f"{ref} has to be on the page before the answer can cite it"


# --- Each of the six, checked against the owner's own reviewed answers.
# Four and five were already proven above. These are the other four.


def intents():
    e = store.load(KEY)
    found = next((r for r in e.resources if r.id == "intent"), None)
    if not found:
        pytest.skip("EXP-002 does not hold the intended interpretations")
    return {r["id"]: r for r in (json.loads(x) for x in store.locate(e, found).read_text("utf8").splitlines() if x.strip())}


def vocabulary():
    e = store.load(KEY)
    found = next((r for r in e.resources if r.id == "vocabulary"), None)
    if not found:
        pytest.skip("EXP-002 does not hold a vocabulary")
    return json.loads(store.locate(e, found).read_text("utf8"))


@pytest.mark.parametrize("split", ["test", "development", "train"])
def test_one_the_vocabulary_covers_every_value_a_reviewed_answer_uses(split):
    """Semantic parsing reads a request into three fields. A value the vocabulary never names is
    one the model is being asked to invent, so every value in a reviewed answer has to be in it."""
    fields = vocabulary()["fields"]
    missing = []
    for record in records(split):
        for name, value in (record["gold"].get("criteria") or {}).items():
            if value is None or name not in fields:
                continue
            if value not in (fields[name].get("values") or {}):
                missing.append((record["id"], name, value))
    assert not missing, f"{len(missing)} values are used in answers and not in the vocabulary: {missing[:4]}"


@pytest.mark.parametrize("split", ["test", "development"])
def test_one_the_intended_reading_of_every_case_matches_its_reviewed_answer(split):
    """The supervised target for parsing is the criteria object. It must agree with the answer."""
    meant, wrong = intents(), []
    for record in records(split):
        said = meant.get(record["id"])
        if not said:
            continue
        for name in ("mode", "industry", "market"):
            if said.get(name) != (record["gold"].get("criteria") or {}).get(name):
                wrong.append((record["id"], name, said.get(name), (record["gold"].get("criteria") or {}).get(name)))
    assert not wrong, f"the intended reading and the reviewed answer disagree: {wrong[:4]}"


@pytest.mark.parametrize("split", ["test", "development", "train"])
def test_three_every_cited_project_really_reaches_the_industry_and_market_claimed(split):
    """Multi-hop is following one project to its company and to its market. Where a reviewed
    answer says the person qualifies, the project it cites must reach both, on the same path."""
    graph = load("case_graph")
    graphs = case_graphs()
    checked, wrong = 0, []
    for record in records(split):
        gold, held = record["gold"], graphs.get(record["id"])
        if gold.get("decision") != "eligible" or gold.get("reason") != "match" or not held:
            continue
        nodes = {n["id"]: n for n in held["nodes"]}
        edges = held["edges"]
        events = [r for r in (gold.get("evidence") or []) if "/event/" in r]
        if not events:
            continue
        checked += 1
        want = gold.get("criteria") or {}
        for event in events:
            company = next((e["target"] for e in edges if e["source"] == event and e["relation"] == "FOR_COMPANY"), None)
            market = next((e["target"] for e in edges if e["source"] == event and e["relation"] == "IN_MARKET"), None)
            industry = next((e["target"] for e in edges if e["source"] == company and e["relation"] == "IN_INDUSTRY"), None)
            if want.get("market") and market and not market.endswith("/" + want["market"]):
                wrong.append((record["id"], event, "market", market, want["market"]))
            if want.get("industry") and industry and not industry.endswith("/" + want["industry"]):
                wrong.append((record["id"], event, "industry", industry, want["industry"]))
    assert checked, f"{split} had no eligible case with a cited project"
    assert not wrong, f"a cited project does not reach what was asked for: {wrong[:4]}"


@pytest.mark.parametrize("split", ["test", "train"])
def test_six_every_pair_has_two_halves_and_says_what_should_happen(split):
    """Counterfactual is scored on whole pairs. A pair missing a half, or disagreeing with its own
    answers about whether the decision should move, cannot be scored at all."""
    rows = records(split)
    sides = {}
    for r in rows:
        if r.get("pair"):
            sides.setdefault(r["pair"], []).append(r)
    assert len(sides) == len(rows) // 2, f"{split} has {len(sides)} pairs for {len(rows)} cases"
    odd = [p for p, both in sides.items() if len(both) != 2]
    assert not odd, f"these pairs do not have two halves: {odd[:4]}"
    changing = sum(1 for both in sides.values() if both[0]["gold"] != both[1]["gold"])
    stable = len(sides) - changing
    assert changing and stable, "a split with no stable pair, or no changing one, measures nothing"
    proof_only = sum(1 for both in sides.values()
                     if both[0]["gold"] != both[1]["gold"]
                     and both[0]["gold"].get("decision") == both[1]["gold"].get("decision"))  # fmt: skip
    assert proof_only, "the paper keeps pairs that hold the decision and move the proof; none is here"
