"""The explanation of the tests, the check before they start, and naming, repeating and looking into them."""

import json

import pytest
from fastapi.testclient import TestClient

from lab import benchmark, grading, jobs, library, review, store, testguide
from lab.api import app

client = TestClient(app)


def questions(key, count=60, split="development", reviewed=True):
    rows = "".join(json.dumps(dict(id=f"q{i}", prompt=f"Is {i} even? ({split})", answer="no" if i % 2 else "yes")) + "\n" for i in range(count))
    body = dict(name=f"{split}.jsonl", text=rows, kind="questions", split=split)
    assert client.post(f"/api/experiments/{key}/files", json=body).status_code == 200
    e = store.load(key)
    e.task = store.Task(scoring="label", labels=["yes", "no"], instructions="Answer yes or no.")
    e.resources[-1].reviewed_by = "A person" if reviewed else ""
    store.save(e)
    return e.resources[-1].id


def bring(key, rid, model="Somebody's model"):
    found = client.post(f"/api/experiments/{key}/answers/{rid}", params=dict(file="a.csv", model=model, draft=True), content="id,answer\nq0,yes\nq1,yes\n")
    assert found.status_code == 200, found.text
    return found.json()


def test_every_goal_and_every_way_of_marking_is_explained():
    for g in testguide.GOALS:
        for part in ("what", "when", "runs", "read", "limits", "example"):
            assert len(g[part]) > 20 and g[part].endswith("."), (g["id"], part)
    assert {m["id"] for m in testguide.MARKS} == set(grading.METHODS)
    assert all(m["by"] == "code" for m in testguide.MARKS if m["id"] in grading.BY_CODE)


def test_the_documentation_is_up_to_date_and_holds_every_measure():
    text = testguide.document()
    assert testguide.FILE.read_text("utf8") == text, "Run ./start.sh manual"
    for card in library.cards("measures")[0].values():
        assert card.status != "ready" or f"| {card.name} | {card.answers} |" in text


def test_the_files_it_names_are_the_ones_a_test_writes(fresh):
    home, _ = benchmark.find(bring(fresh, questions(fresh, 2))["id"])
    assert {f.name for f in home.iterdir()} <= {n for n in ("manifest.json", "predictions.jsonl", "summary.json", "grades.json", "judgements.json") if n in testguide.FILES}


@pytest.fixture
def plan(monkeypatch):
    """A model that exists only as numbers, so that nothing is loaded."""
    model = dict(id="m", name="Model", bytes=4 * 2**30, memory_mb=dict(bf16=4200, nf4=1400))
    monkeypatch.setattr(review, "registry", lambda: [model])
    monkeypatch.setattr(review.devices, "nvidia", lambda: [dict(name="Card", total_mb=12288)])
    monkeypatch.setattr(review.jobs, "listing", lambda *_, **__: [])
    monkeypatch.setattr(review.pipelines, "command", lambda name, v, key: (None, ["python", "-u", "-m", "lab.benchmark", "run", v["set"]]))
    return lambda key, rid, **more: client.post("/api/tests/review", json=dict(experiment=key, tests=[dict(model="m", precision="bf16", set=rid, techniques=[], **more)])).json()


def states(found):
    return {c["title"]: c["state"] for c in found["checks"]}


def test_the_check_says_how_sure_the_score_will_be(fresh, plan):
    found = plan(fresh, questions(fresh, 60))
    text = next(c["text"] for c in found["checks"] if c["title"] == "How sure the score will be")
    assert found["stop"] is None and "60 questions" in text and "38%" in text and "62%" in text and "11 points" in text
    assert states(found)["Time"] == "note" and found["commands"][0][0] == "-m"
    few = plan(fresh, questions(fresh, 2, "demo"))
    assert states(few)["How sure the score will be"] == "note" and "too few" in json.dumps(few)


def test_unconfirmed_answers_stop_a_test_until_a_draft_is_allowed(fresh, plan):
    rid = questions(fresh, 20, reviewed=False)
    assert plan(fresh, rid)["stop"] and states(plan(fresh, rid))["Nobody has confirmed the right answers"] == "stop"
    assert plan(fresh, rid, **{"allow-draft": True})["stop"] is None


def test_a_final_test_is_announced_and_stays_closed(fresh, plan):
    rid = questions(fresh, 20, "test")
    assert states(plan(fresh, rid))["This is the final test"] == "note"
    look = client.get(f"/api/experiments/{fresh}/questions/{rid}").json()
    assert look["hidden"] and look["count"] == 20 and look["questions"] == [] and "even?" not in json.dumps(look)


def test_looking_at_questions_shows_the_first_ones_with_their_right_answers(fresh):
    look = client.get(f"/api/experiments/{fresh}/questions/{questions(fresh, 20)}").json()
    assert [q["expected"] for q in look["questions"]] == ["yes", "no", "yes", "no", "yes"]
    assert look["scoring"] == "label" and look["instructions"] == "Answer yes or no." and not look["draft"]


def test_the_time_comes_from_earlier_tests(monkeypatch, fresh):
    old = dict(model="m", target=dict(precision="bf16"), load_ms=4000, summary=dict(performance=dict(latency_ms_median=2000)))
    monkeypatch.setattr(review.benchmark, "listing", lambda *_: [old])
    items = [dict(model="m", precision="bf16", set="a"), dict(model="m", precision="nf4", set="a")]
    assert review.duration(items, dict(a=dict(count=10)), fresh) == (24, 10, 1)


def test_a_test_can_be_named_and_keeps_what_was_tested(fresh):
    made = bring(fresh, questions(fresh, 2))
    named = client.put(f"/api/tests/{made['id']}/name", json=dict(label=" First look ")).json()
    assert named["label"] == "First look" and "Somebody's model" in named["name"] and named["summary"] == made["summary"]
    assert client.put(f"/api/tests/{made['id']}/name", json=dict(label="")).json()["name"] == made["name"]


def test_running_again_uses_the_same_settings(fresh, monkeypatch):
    made = bring(fresh, questions(fresh, 2))
    assert client.post(f"/api/tests/{made['id']}/again").status_code == 422
    home, _ = benchmark.find(made["id"])
    data = json.loads((home / "manifest.json").read_bytes())
    data.pop("brought")
    data |= dict(model="m", limit=99, seed=7, sampling=dict(temperature=0.5), draft_keys=0, techniques=["rules"],
                 target=dict(model="m", precision="nf4", adapter="a", optimizations=[], off=["layer:1", "mlp:2"]))  # fmt: skip
    benchmark.write(home / "manifest.json", data)
    asked = []
    monkeypatch.setattr(jobs, "batch", lambda items, key: asked.append((items, key)) or items)
    assert client.post(f"/api/tests/{made['id']}/again").status_code == 200
    [([item], key)] = asked
    v = item["values"]
    assert key == fresh and item["pipeline"] == "benchmark"
    assert (v["model"], v["precision"], v["adapter"], v["off"], v["limit"], v["seed"], v["temperature"]) == ("m", "nf4", "a", "layer:1,mlp:2", 99, 7, 0.5)
    assert v["techniques"] == ["rules"] and v["allow-draft"] is False


def test_the_steps_of_an_answer_are_kept_without_the_prompt_twice():
    kept = benchmark.steps_of([dict(label="Exact prompt", detail="x", ms=0), dict(label="Model ready", detail="y" * 9000, ms=5)])
    assert [t["label"] for t in kept] == ["Model ready"] and len(kept[0]["detail"]) == 4000


def test_every_measure_explains_how_it_is_worked_out():
    """R12 for a measure: a number nobody can recalculate is not evidence.

    The card model refuses a ready measure that leaves any of the five out, so this would pass on
    the schema alone. What it adds is that the words are really words: a card cannot satisfy the
    standard with "see above" in five fields, and the worked example has to contain arithmetic, which
    is the part somebody can check the formula against.
    """
    for key, card in library.cards("measures")[0].items():
        if card.status != "ready":
            continue
        for name, least in (("formula", 12), ("example", 12), ("why", 10), ("cost", 4), ("caution", 10)):
            # `cost` is allowed to be short, because for most measures the honest answer is that
            # they cost nothing; it still has to say what it is that costs nothing.
            text = getattr(card, name)
            assert len(text.split()) >= least, f"{key}: {name} is too short to explain anything"
        assert any(c.isdigit() for c in card.example), f"{key}: the example has no numbers to follow"
        # A share or a score is worked out from other numbers, so its example has to show the
        # working. A plain reading — a median time, a peak in memory — has nothing to divide, and
        # inventing arithmetic for it would be worse than leaving it out.
        if card.shape in ("rate", "score"):
            assert any(s in card.example for s in ("/", "=", "x ")), f"{key}: the example shows no arithmetic"


def test_no_measure_card_carries_the_wording_of_one_use_case():
    """R8: the shared library is public and belongs to no experiment.

    A worked example needs something concrete to count, so the cards all count the same neutral
    thing. This is here because the first draft of them counted the owner's own use case, which is
    local only, and nothing in the schema would have noticed.
    """
    from lab import paths

    for path in sorted((paths.ROOT / "library" / "measures").glob("*.yaml")):
        words = path.read_text("utf8").lower()
        for word in ("eligib", "applicant", "claimant", "mentor"):
            assert word not in words, f"{path.name} names one use case: {word}"
