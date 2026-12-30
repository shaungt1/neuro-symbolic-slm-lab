"""Scores and their uncertainty. Small tests can look decisive when they are not."""

import math
from collections import Counter


def rate(hits, total):
    return dict(hits=hits, total=total, rate=round(hits / total, 4) if total else None)


def wilson(hits, total, z=1.96):
    """The range the true rate probably lies in (95%)."""
    if not total:
        return None
    p, n = hits / total, total
    middle = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [round(max(0.0, middle - half), 4), round(min(1.0, middle + half), 4)]


def needed(loss, changing=0.1, z=1.96, power=0.84):
    """Questions needed to show that a model lost less than `loss`, when in truth it lost nothing.
    Assumes that one answer in ten changes, half for the better. Right in four of five such tests."""
    return math.ceil((z + power) ** 2 * changing / loss**2)


def mcnemar(lost, fixed):
    """Chance of a split at least this uneven if both models were equally good (exact, two-sided)."""
    n = lost + fixed
    if not n:
        return 1.0
    tail = sum(math.comb(n, k) for k in range(min(lost, fixed) + 1)) / 2**n
    return min(1.0, 2 * tail)


def classes(pairs, positive=""):
    """Precision, recall and F1 per label from (expected, predicted) pairs."""
    labels = sorted({e for e, _ in pairs})
    if not labels:
        return None
    table = Counter(pairs)
    rows = []
    for label in labels:
        right = table[label, label]
        said = sum(n for (_, p), n in table.items() if p == label)
        real = sum(n for (e, _), n in table.items() if e == label)
        precision = right / said if said else None
        recall = right / real if real else None
        f1 = 2 * right / (said + real) if said + real else None
        rows.append(dict(label=label, precision=precision, recall=recall, f1=f1, support=real,
                         predicted=said, right=right))  # fmt: skip

    def mean(key):
        return round(sum(r[key] or 0 for r in rows) / len(rows), 4)

    chosen = next((r for r in rows if r["label"] == positive), None)
    others = sorted({p for _, p in pairs} - set(labels))
    return dict(
        labels=rows, macro_precision=mean("precision"), macro_recall=mean("recall"), macro_f1=mean("f1"),
        positive=chosen, columns=[*labels, *others],
        confusion=[[table[e, p] for p in (*labels, *others)] for e in labels],
    )  # fmt: skip


def checks(rows):
    """How well automatic checks separate right answers from wrong ones."""
    seen = [r for r in rows if r.get("checks") and (r.get("score") or {}).get("total") is not None]
    if not seen:
        return {}
    passed = [all(c["ok"] for c in r["checks"]) for r in seen]
    wrong = [not r["score"]["total"] for r in seen]
    return dict(
        wrong_blocked=rate(sum(w and not p for w, p in zip(wrong, passed)), sum(wrong)),
        correct_blocked=rate(sum(not w and not p for w, p in zip(wrong, passed)), len(seen) - sum(wrong)),
    )


def pairs(rows):
    """Matched pairs count only when both answers are right."""
    found = {}
    for r in rows:
        meta = r.get("meta") or {}
        if meta.get("pair_id") and (r.get("score") or {}).get("total") is not None:
            found.setdefault((meta["pair_id"], meta.get("pair_expects")), []).append(r["score"]["total"])
    out = {}
    for kind in ("change", "stable"):
        group = [len(v) == 2 and all(v) for (_, k), v in found.items() if k == kind]
        if group:
            out[f"pairs_{kind}"] = rate(sum(group), len(group))
    return out


def groups(rows):
    """Correct answers per topic."""
    found = {}
    for r in rows:
        name = (r.get("meta") or {}).get("group")
        if name and (r.get("score") or {}).get("total") is not None:
            found.setdefault(name, []).append(bool(r["score"]["total"]))
    return {k: rate(sum(v), len(v)) for k, v in sorted(found.items())}
