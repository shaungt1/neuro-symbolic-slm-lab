"""Every measure of the library, worked out from the saved answers of a test.

A test is what benchmark.load(id, rows=True) returns. The names are the ids of the cards in library/measures/.
"""

import statistics

from . import metrics, resources

# Measures that a scored test cannot give, and where they come from instead.
ELSEWHERE = dict(
    drift="Measure the change on the Visualizer page",
    same_next_word="Measure the change on the Visualizer page",
    judge_sensitivity="Comes from the exam of a judge", judge_specificity="Comes from the exam of a judge",
    judge_agreement="Comes from the exam of a judge",
)  # fmt: skip

# Why a measure can be empty after a run that finished, and what would fill it. An empty cell that
# says nothing reads as a nought, which is the difference between a scorecard and a lie; these
# sentences are what a reader sees instead. Keyed by measure, never by use case.
NEEDS = dict(
    request_understood="A run with the method that marks how the question was read switched on. A plain model returns an answer, not a reading of the question.",
    decision="A run with the method that marks the decision on its own switched on.",
    evidence="A run with the method that checks the evidence behind the answer switched on.",
    assisted_decision="A run with a method that decides beside the model, such as a rule engine, so its answer can be scored apart from the model's.",
    wrong_blocked="A run with a method that checks answers, so the ones it caught can be counted.",
    correct_blocked="A run with a method that checks answers, so the right ones it blocked can be counted.",
    repeat_agreement="The same question asked more than once in one run. Switch on a method that answers several times and votes, otherwise there is nothing to agree with.",
    how_sure="The same question asked more than once in one run, because how sure a model is comes from how often it says the same thing.",
    calibration="The same question asked more than once in one run.",
    kept_answers="A finished test of the model this one is held against, over the same questions.",
    fixed_answers="A finished test of the model this one is held against, over the same questions.",
    general_skill="A question set taken from a public data set. These questions measure the task, not general skill.",
)  # fmt: skip


def needs(measure):
    """In one sentence, what would fill this measure. Nothing invented: '' when there is no reason to give."""
    return ELSEWHERE.get(measure) or NEEDS.get(measure, "")


def total(row):
    return (row.get("score") or {}).get("total")


def pair(row):
    """The right label and the label that was said."""
    if row.get("labels"):
        return tuple(row["labels"])
    right, said = row.get("expected"), row.get("prediction")
    if isinstance(right, dict) and "decision" in right:  # Tests saved before labels were kept.
        return right["decision"], (said or {}).get("decision", "unclear") if isinstance(said, dict) else "unclear"
    return None


def positive_of(test, pairs):
    """The label that matters most: the one chosen for the experiment, or the natural yes."""
    chosen = (test.get("task") or {}).get("positive") or test.get("positive")
    seen = {e for e, _ in pairs}
    return chosen or next((x for x in ("yes", "eligible", "true", "positive") if x in seen), "")


def scored(field):
    def get(row, positive):
        value = (row.get("score") or {}).get(field)
        return None if value is None or total(row) is None else bool(value)
    return get  # fmt: skip


def truth(real, said):
    """1 when the label was `said`, counted only over the questions where the right label was `real`."""
    def get(row, positive):
        p = pair(row)
        if not p or not positive or (p[0] == positive) != real:
            return None
        return (p[1] == positive) == said
    return get  # fmt: skip


def overlap(row, positive):
    right = row.get("expected")
    return None if right in (None, "") else metrics.words_shared(row.get("said") or row["answer"] or "", resources.as_text(right))


# One value per question: yes or no, or a share between 0 and 1.
EACH = dict(
    accuracy=lambda r, p: total(r),
    content_right=scored("content"),
    valid_format=lambda r, p: None if total(r) is None else (r["score"]["valid"] if "valid" in r["score"] else not r.get("error")),
    failed_answers=lambda r, p: r["status"] == "failed",
    cut_off=lambda r, p: bool(r["metrics"].get("truncated")) if r["metrics"] else None,
    missing_answer=lambda r, p: bool(r.get("unfinished")),
    word_overlap=overlap,
    repeat_agreement=lambda r, p: (r.get("votes") or {}).get("agree"),
    recall=truth(True, True),
    false_negatives=truth(True, False),
    false_positives=truth(False, True),
    intent=lambda r, p: pair(r) and pair(r)[0] == pair(r)[1],
    request_understood=scored("interpretation"),
    decision=scored("decision"),
    evidence=scored("evidence"),
    assisted_decision=lambda r, p: bool(r["assisted"] and r["assisted"].get("correct")) if "assisted" in r else None,
)  # fmt: skip

# One value for all labels together.
LABELS = ("precision", "f1", "macro_precision", "macro_recall", "macro_f1", "mcc")


def tables(*answers):
    """Tests as numbers, so that thousands of draws stay fast. Returns a function that counts chosen questions."""
    import numpy as np

    names = sorted({x for pairs in answers for p in pairs for x in p})
    code = {x: i for i, x in enumerate(names)}
    size = len(names)
    cells = [np.array([code[e] * size + code[s] for e, s in pairs]) for pairs in answers]

    def count(rows):
        return [np.bincount(c[rows], minlength=size * size).reshape(size, size) for c in cells]

    return names, count


def label_value(name, table, names, positive):
    """One measure from a table of right labels (rows) against said labels (columns)."""
    import numpy as np

    right, real, said = np.diag(table), table.sum(1), table.sum(0)
    n = real.sum()
    if name == "mcc":
        below = float(n**2 - (said**2).sum()) * float(n**2 - (real**2).sum())
        return float(right.sum() * n - (said * real).sum()) / below**0.5 if below > 0 else None
    part = dict(precision=said, recall=real, f1=(said + real) / 2)[name.removeprefix("macro_")]
    share = np.divide(right, part, out=np.zeros(len(right)), where=part > 0)
    if name.startswith("macro_"):
        return float(share[real > 0].mean()) if n else None
    if positive not in names or not part[names.index(positive)]:
        return None
    return float(share[names.index(positive)])


# A number for every answer. The middle one counts, so one slow answer does not decide.
MIDDLE = dict(
    tokens_per_second="tokens_s", response_ms="latency_ms", first_text_ms="first_text_ms", answer_tokens="output_tokens",
)  # fmt: skip


def single(test):
    """Numbers a test has only once."""
    speed = (test.get("summary") or {}).get("performance") or {}
    size = (test.get("checkpoint") or {}).get("bytes")
    found = dict(
        response_ms_p95=speed.get("latency_ms_p95"), gpu_mb=speed.get("peak_gpu_mb"), memory_mb=speed.get("rss_mb"),
        load_s=test["load_ms"] / 1000 if test.get("load_ms") else None, size_gb=size / 1e9 if size else None,
    )  # fmt: skip
    return {k: v for k, v in found.items() if v}


def public(test):
    """Were these questions taken from a public set? Then they measure general skill, not the task of the experiment."""
    from . import store

    try:
        return "huggingface.co/datasets/" in store.load(test["experiment"]).resource(test["set"]).source
    except (KeyError, ValueError, TypeError):
        return False


def each(test):
    """{measure: {question: value}} for everything that has a value per question."""
    rows = test.get("rows") or []
    positive = positive_of(test, [p for r in rows if (p := pair(r))])
    out = {}
    for name, get in EACH.items():
        if found := {r["id"]: float(v) for r in rows if (v := get(r, positive)) is not None}:
            out[name] = found
    if public(test) and "accuracy" in out:
        out["general_skill"] = out["accuracy"]
    pairs = {}
    for r in rows:
        meta = r.get("meta") or {}
        if meta.get("pair_id") and total(r) is not None:
            pairs.setdefault((meta.get("pair_expects"), meta["pair_id"]), []).append(total(r))
    for kind in ("change", "stable"):
        group = {k: float(len(v) == 2 and all(v)) for (e, k), v in pairs.items() if e == kind}
        if group:
            out[f"pairs_{kind}"] = group
    # Qualities a judge or a person marked, by the id of the rubric.
    for r in rows:
        for rubric, ok in (r.get("judged") or {}).items():
            if ok is not None:
                out.setdefault(rubric, {})[r["id"]] = float(ok)
    return out


def numbers(test):
    """{measure: {question: number}} for speed and length."""
    out = {}
    for name, key in MIDDLE.items():
        found = {r["id"]: r["metrics"][key] for r in test.get("rows") or [] if r["metrics"].get(key)}
        if found:
            out[name] = found
    return out


def confidence(test):
    """{question: (how sure, right or wrong)}. How sure is the share of its own answers that agree (arXiv 2402.13904)."""
    return {r["id"]: (v["top"] / v["of"], bool(total(r))) for r in test.get("rows") or []
            if (v := r.get("votes")) and v.get("top") and total(r) is not None}  # fmt: skip


def calibration(sure):
    """How far the confidence is from the truth on average. Each level of confidence is compared with its own score."""
    levels = {}
    for share, ok in sure:
        levels.setdefault(round(share, 4), []).append(ok)
    return sum(abs(sum(v) - k * len(v)) for k, v in levels.items()) / len(sure)


def values(test):
    """Every measure this test can give: its value, how many questions it rests on, and the likely range."""
    out = {}
    for name, found in each(test).items():
        got = list(found.values())
        yes_no = set(got) <= {0.0, 1.0} and name not in ("word_overlap", "repeat_agreement")
        hits = sum(got)
        out[name] = dict(value=round(hits / len(got), 4), total=len(got), **(
            dict(hits=int(hits), range=metrics.wilson(int(hits), len(got))) if yes_no else {}))  # fmt: skip
    pairs = [p for r in test.get("rows") or [] if (p := pair(r))]
    if pairs:
        positive, (names, count) = positive_of(test, pairs), tables(pairs)
        everything = list(range(len(pairs)))
        for name in LABELS:
            if (v := label_value(name, *count(everything), names, positive)) is not None:
                edge = metrics.resample(len(pairs), lambda rows, name=name: label_value(name, *count(rows), names, positive), 1000)
                out[name] = dict(value=round(v, 4), total=len(pairs), **(dict(range=[round(x, 4) for x in edge]) if edge else {}))
    if sure := list(confidence(test).values()):
        edge = metrics.resample(len(sure), lambda rows: calibration([sure[i] for i in rows]), 1000)
        out["calibration_error"] = dict(value=round(calibration(sure), 4), total=len(sure), range=[round(x, 4) for x in edge])
    quality = (test.get("summary") or {}).get("quality") or {}
    for name in ("wrong_blocked", "correct_blocked"):
        if (r := quality.get(name)) and r["total"]:
            out[name] = dict(value=r["rate"], hits=r["hits"], total=r["total"], range=metrics.wilson(r["hits"], r["total"]))
    for name, found in numbers(test).items():
        out[name] = dict(value=statistics.median(found.values()), total=len(found))
    for name, v in single(test).items():
        out[name] = dict(value=v, total=1)
    return out
