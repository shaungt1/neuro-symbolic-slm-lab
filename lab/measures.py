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

def established(now, was, mine=None, before=None):
    """Is the difference between two measured values real, or is it the run going differently?

    This is the one place that decides it, so the panel, the exported table and the written report
    cannot give three different answers about the same pair of numbers.

    **Where the same questions were asked of both, the paired test is used.** Two models answering
    the same forty questions are not two independent samples: most of the questions they both get
    right, and the only evidence about which model is better lies in the questions where they
    disagree. McNemar's exact test reads exactly that — how many the later model fixed against how
    many it broke — and ignores the rest. It is both the correct test for paired answers and a far
    more sensitive one: a model that fixes nine questions and breaks one has almost certainly
    improved, on any reading, while the 95% ranges around 31/40 and 39/40 overlap comfortably.

    **Where they cannot be paired, the ranges are compared.** That is the case for a measure with
    no per-question answers, or when the two runs faced different questions. Comparing ranges is
    conservative: it calls a difference real only when the two likely ranges do not meet, so it
    will stay silent about some real differences. Saying nothing is the right failure here.

    **Where there is no uncertainty at all** — a single number such as peak memory or load time —
    nothing is claimed either way and it is treated as a plain difference.

    Returns None when there is nothing to judge: no value on one side, or the same value on both.
    """
    if not now or not was or now.get("value") is None or was.get("value") is None:
        return None
    if now["value"] == was["value"]:
        return None  # Nothing moved, so there is no difference to establish or to doubt.
    if (paired := pairing(mine, before)) is not None:
        return paired
    here, there = now.get("range"), was.get("range")
    if not here or not there:
        return True  # Nothing to overlap, so nothing is hidden by overlapping.
    return not (here[0] <= there[1] and there[0] <= here[1])


# How unlikely the split has to be before the difference is called real. The ordinary 5%.
UNLIKELY = 0.05


def pairing(mine, before):
    """McNemar's test over the questions both runs answered, or None when they cannot be paired.

    Only yes-or-no answers can be paired this way: a question is fixed, broken, or neither. A
    measure that gives a share per question — how many words two texts have in common, how often
    repeated answers agree — has no such split, and is left to the ranges.
    """
    if not mine or not before:
        return None
    shared = mine.keys() & before.keys()
    if len(shared) < 2:
        return None
    if any(mine[k] not in (0.0, 1.0) or before[k] not in (0.0, 1.0) for k in shared):
        return None  # Not yes or no, so there is nothing to pair.
    fixed = sum(1 for k in shared if mine[k] and not before[k])
    broke = sum(1 for k in shared if before[k] and not mine[k])
    if not fixed and not broke:
        return None  # Every question went the same way in both. Nothing moved to judge.
    return metrics.mcnemar(broke, fixed) < UNLIKELY


def needs():
    """{measure: what it needs before it can have a number at all}.

    An empty cell that says nothing reads as a nought, and a nought is a result while a dash is
    the absence of one: that confusion is the most common way a scorecard misleads. So every
    measure has to be able to say why it is empty.

    The answers are not kept here. Each card in library/measures/ already declares what it needs,
    so that is what is read: one source of truth, which cannot drift away from the card a reader
    opens from the information icon. A measure whose card declares nothing needs nothing beyond a
    run that finished, and gets nothing invented for it.

    Read once per request, not once per line: the cards are cached per file, but the walk over the
    folder is not, and a scorecard has as many lines as it likes.
    """
    from . import library

    try:
        found = library.cards("measures")[0]
    except (OSError, ValueError, KeyError):
        found = {}
    said = {k: text for k, card in found.items() if (text := (card.needs or "").strip())}
    return {**ELSEWHERE, **said}


# What a reader is owed about a number before it counts as evidence. The words themselves are
# on the card in library/measures/, never here, so the screen, the exported table and the written
# report cannot end up explaining the same measure three different ways.
EXPLAINS = ("name", "group", "answers", "by", "shape", "better", "unit", "needs", "formula", "example", "why", "cost", "caution")


def explained():
    """{measure: how it is worked out, a worked example, why it is taken, what it costs, where it misleads}.

    A line of a scorecard that measures one part of an answer or one topic of the questions has no
    card of its own, because the lab invents neither. Those get nothing here, and the page says so
    in words rather than showing an empty dialog.
    """
    from . import library

    try:
        found = library.cards("measures")[0]
    except (OSError, ValueError, KeyError):
        return {}
    return {k: {n: getattr(card, n) for n in EXPLAINS} for k, card in found.items()}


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


# Numbers a test has once rather than per answer. Named here so that nothing has to repeat the
# list: `tests/test_scoring.py` reads it to check that no measure card claims a number the lab
# cannot work out, and it drifted the moment a name was added in one place and not the other.
ONCE = ("response_ms_p95", "gpu_mb", "memory_mb", "load_s", "size_gb", "prompt_tokens")


def single(test):
    """Numbers a test has only once. Its keys are ONCE, minus the ones this test has no value for."""
    speed = (test.get("summary") or {}).get("performance") or {}
    size = (test.get("checkpoint") or {}).get("bytes")
    asked = (test.get("summary") or {}).get("cases") or 0
    found = dict(
        response_ms_p95=speed.get("latency_ms_p95"), gpu_mb=speed.get("peak_gpu_mb"), memory_mb=speed.get("rss_mb"),
        load_s=test["load_ms"] / 1000 if test.get("load_ms") else None, size_gb=size / 1e9 if size else None,
        # What the question cost to ask, which for a capability that works around the model is the
        # whole of its cost. The run has always recorded it and nothing ever reported it, so a
        # capability that made every prompt five times longer did so without appearing anywhere.
        prompt_tokens=speed.get("input_tokens") / asked if speed.get("input_tokens") and asked else None,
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
