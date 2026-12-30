"""Asking several times, keeping the most common answer, and how sure a model is of its own answers."""

import json
import threading

import pytest

from lab import benchmark, grading, measures, runs, store, verdicts


def spec(scoring, **more):
    return store.Task(scoring=scoring, **more)


def test_what_counts_as_the_same_answer():
    same = grading.gist
    number = spec("number")
    assert same("It costs 1,200 dollars", number) == same("So: 1200.0", number) == "1200"
    assert same("I do not know", number) is None
    label = spec("label", labels=["yes", "no"])
    assert same("Yes, they can.", label) == same("yes", label) and same("yes or no", label) is None
    one, two = '{"who": ["a", "b"], "ok": true, "why": "x"}', '```json\n{"ok": true, "who": ["b", "a"], "why": "y"}\n```'
    assert same(one, spec("json", fields=["ok", "who"])) == same(two, spec("json", fields=["ok", "who"]))
    assert same(one, spec("json")) != same(two, spec("json")) and same("not json", spec("json")) is None
    assert same("<think>hm</think> Paris.", spec("exact")) == same("paris") == "paris"
    assert same("<think>never finished", spec("exact")) is None


def test_small_numbers_may_be_written_out():
    right = lambda said, key="8": grading.grade(said, key, "number")["result"] == "right"  # noqa: E731
    assert right("A spider has eight legs.") and right("8") and not right("A spider has six legs.")
    assert right("Eight, so 8.") and not right("Of the eight, 6 are left")  # Digits always count first.
    assert right("one", "1") and not right("No one can know that for sure", "1") and right("8 legs", "eight")


def test_the_count():
    v = grading.vote(["I say 7", "8", "7.0", "no idea", "7"], spec("number"))
    assert (v["pick"], v["top"], v["of"]) == (0, 3, 5) and v["agree"] == 0.3  # 3 of 10 pairs agree.
    assert grading.vote(["b", "a", "a", "b"], spec("exact"))["pick"] == 0  # A tie goes to the answer that came first.
    nothing = grading.vote(["", ""], spec("number"))
    assert nothing["pick"] == 0 and nothing["top"] == 0 and nothing["agree"] == 0
    free = grading.vote(["Birds fly south in winter", "Pancakes", "In winter birds fly south"], spec("meaning"))
    assert free["pick"] in (0, 2) and free["top"] is None and free["agree"] is None


class Engine:
    """Right with the seeds 42 to 44, wrong with the others. Without chance it is always wrong."""

    loaded = ()

    def __init__(self):
        self.asked = []

    def prepare(self, target, keep=()):
        pass

    def clear(self):
        pass

    def generate(self, target, messages, sampling, stop, emit):
        self.asked.append((sampling.seed, sampling.temperature))
        number = int(messages[0]["content"].split("Is ")[1].split()[0])
        right = ("yes", "no")[number % 2]
        emit(right if sampling.temperature and sampling.seed < 45 else ("no", "yes")[number % 2])
        return dict(input_tokens=9, output_tokens=2, device_map={}, truncated=False)


@pytest.fixture
def voting(fresh, monkeypatch):
    from test_scoring import question_set

    rid = question_set(fresh, 40)
    e = store.load(fresh)
    e.capabilities.append(store.Capability(id="vote", kind="self_consistency", name="Majority vote", settings=dict(answers=5)))
    store.save(e)
    engine = Engine()
    monkeypatch.setattr(runs, "engine", engine)
    for place in (runs, benchmark):
        monkeypatch.setattr(place, "resolve", lambda target: dict(id="e2b", revision="stub", bytes=10))
    return fresh, rid, engine


def test_a_scored_test_with_votes(voting):
    key, rid, engine = voting
    asked = ["run", "--experiment", key, "--model", "e2b", "--set", rid]
    plain = benchmark.run(benchmark.parser().parse_args(asked))
    assert {t for _, t in engine.asked} == {0}
    engine.asked.clear()
    voted = benchmark.run(benchmark.parser().parse_args([*asked, "--techniques", "vote"]))
    assert engine.asked[-5:] == [(s, 0.7) for s in range(42, 47)] and len(engine.asked) == 1 + 5 * 40
    a, b = (benchmark.load(t, rows=True) for t in (plain, voted))
    assert a["summary"]["accuracy"] == 0 and b["summary"]["accuracy"] == 1
    row = b["rows"][0]
    assert row["votes"]["top"] == 3 and row["votes"]["said"][0]["times"] == 3 and row["metrics"]["output_tokens"] == 10
    found = measures.values(b)
    assert found["repeat_agreement"]["value"] == 0.4 and found["calibration_error"]["value"] == 0.4  # 60% sure, always right.
    assert "repeat_agreement" not in measures.values(a) and "calibration_error" not in measures.values(a)
    v = verdicts.verdict(plain, voted)
    assert v["method"] == "majority_vote" and v["changes"] == ["Majority vote added"]
    assert next(t for t in v["targets"] if t["measure"] == "accuracy")["state"] == "met"


def test_stopping_between_two_answers(voting):
    key, rid, engine = voting
    case, stop, seen = benchmark.task_for(key).cases(rid, True)[0], threading.Event(), []
    voter = case.select(["vote"])[0]

    def once(sampling, emit):
        emit("yes")
        if len(seen) == 2:
            stop.set()
        return dict(output_tokens=1)

    answer, info, more = voter.ask(once, runs.Request(prompt="x").sampling(), case, stop, lambda label, detail="": seen.append(label))
    assert answer == "yes" and more["votes"]["of"] == 2 and info["output_tokens"] == 2


def test_how_sure_against_how_right():
    assert measures.calibration([(0.8, True)] * 8 + [(0.8, False)] * 2) == pytest.approx(0)
    assert measures.calibration([(1.0, False)] * 5) == 1
    assert measures.calibration([(1.0, True)] * 5 + [(0.6, False)] * 5) == pytest.approx(0.3)


def test_a_loss_above_one_hundred_points_makes_no_sense_for_a_share():
    from lab import library

    card = library.cards("methods")[0]["majority_vote"].model_copy(deep=True)
    assert not library.check(card)
    card.protects.append(library.Protect(measure="valid_format", allowed_loss=3))
    assert any("cannot be more than 1" in p for p in library.check(card))
    json.dumps(card.model_dump())


@pytest.fixture
def repairing(voting):
    key, rid, engine = voting
    from lab import workspace

    checks = dict(checks=[dict(name="Says why", type="contains", value="because")])
    r = workspace.attach(key, "checks.json", json.dumps(checks).encode(), "checks", source="Test", made_by="Test")
    e = store.load(key)
    e.capabilities += [store.Capability(id="check", kind="verification", name="Answer checking", uses=dict(checks=r.id)),
                       store.Capability(id="again", kind="answer_repair", name="Check and try again")]  # fmt: skip
    store.save(e)
    return key, rid, engine


def tried(key, rid, says, ids=("again", "check")):
    """What the capability makes of a model that says these things one after another."""
    case, heard, left = benchmark.task_for(key).cases(rid, True)[0], [], list(says)

    def once(sampling, emit, talk):
        heard.append([m["content"] for m in talk])
        emit(left.pop(0))
        return dict(output_tokens=1)

    again = next(t for t in case.select(ids) if t.stage == "repeat")
    first = [dict(role="user", content="Is 0 even?")]
    answer, info, more = again.ask(once, runs.Request(prompt="x").sampling(), case, threading.Event(), lambda *a: None, first, ids)
    return answer, more["repair"], heard, info


def test_a_failed_check_gives_one_more_try(repairing):
    key, rid, _ = repairing
    answer, repair, heard, info = tried(key, rid, ["yes", "yes, because 0 is 2 times 0"])
    assert answer.endswith("2 times 0") and repair["used"] == 1 and info["output_tokens"] == 2
    assert heard[1][:2] == ["Is 0 even?", "yes"] and "Says why: Does not mention because" in heard[1][2]
    assert len(tried(key, rid, ["no, because I say so"])[2]) == 1  # A passed check asks nothing.
    answer, repair, *_ = tried(key, rid, ["yes", "no"])
    assert answer == "yes" and repair["used"] == 0  # No better, so the first answer stays.


def test_the_control_hides_the_reason(repairing):
    key, rid, _ = repairing
    e = store.load(key)
    next(c for c in e.capabilities if c.id == "again").settings["reason"] = "only to check again"
    store.save(e)
    said = tried(key, rid, ["yes", "no"])[2][1][2]
    assert "Says why" not in said and "Check your answer again" in said


def test_what_does_not_go_together_is_explained(repairing):
    key, rid, _ = repairing
    asked = ["run", "--experiment", key, "--model", "e2b", "--set", rid, "--techniques"]
    with pytest.raises(RuntimeError, match="needs Answer checking"):
        benchmark.run(benchmark.parser().parse_args([*asked, "again"]))
    with pytest.raises(RuntimeError, match="Choose one of"):
        benchmark.run(benchmark.parser().parse_args([*asked, "again,vote,check"]))
    done = benchmark.load(benchmark.run(benchmark.parser().parse_args([*asked, "again,check"])), rows=True)
    assert len(done["rows"][0]["repair"]["tries"]) == 2 and done["rows"][0]["metrics"]["output_tokens"] == 4


def test_reading_the_wrong_answers(voting):
    key, rid, _ = voting
    test = benchmark.load(benchmark.run(benchmark.parser().parse_args(["run", "--experiment", key, "--model", "e2b", "--set", rid])), rows=True)
    text = benchmark.answers_text(test, wrong=True)
    assert "40 of 40 answers" in text and "Right:    yes" in text and "Said:     no" in text and "Why:      It says no" in text
