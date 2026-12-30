"""Scores and their uncertainty. Small tests can look decisive when they are not."""

import math
import re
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


def paired(lost, fixed, total, z=1.96):
    """How much better the second test is, with its 95% range (Bonett and Price 2012).
    The range never shrinks to nothing, not even when no answer changed."""
    a, b = (fixed + 1) / (total + 2), (lost + 1) / (total + 2)
    half = z * math.sqrt(max(0.0, (a + b - (a - b) ** 2) / (total + 2)))
    return (fixed - lost) / total, max(-1.0, a - b - half), min(1.0, a - b + half)


def unpaired(a, b):
    """Difference b - a of two rates from different questions, with its 95% range (Newcombe 1998)."""
    pa, pb = a["hits"] / a["total"], b["hits"] / b["total"]
    (la, ha), (lb, hb) = wilson(a["hits"], a["total"]), wilson(b["hits"], b["total"])
    d = pb - pa
    return d, d - math.hypot(pb - lb, ha - pa), d + math.hypot(hb - pb, pa - la)


def resample(count, value, times=2000, seed=0):
    """The 95% range of any value, from drawing the same questions again and again. `value` gets a list of indexes."""
    import numpy as np

    draws = np.random.default_rng(seed).integers(0, count, (times, count))
    found = sorted(v for row in draws if (v := value(row)) is not None and math.isfinite(v))
    if len(found) < times / 2:
        return None
    return found[round(0.025 * (len(found) - 1))], found[round(0.975 * (len(found) - 1))]


def mcc(pairs):
    """How well the answers follow the truth over all labels: 1 perfect, 0 luck, below 0 worse than luck (Gorodkin 2004)."""
    n = len(pairs)
    real, said = Counter(e for e, _ in pairs), Counter(p for _, p in pairs)
    right = sum(e == p for e, p in pairs)
    top = right * n - sum(real[k] * said[k] for k in real)
    below = math.sqrt((n * n - sum(v * v for v in said.values())) * (n * n - sum(v * v for v in real.values())))
    return top / below if below else None


def kappa(pairs):
    """Agreement of two markers beyond luck (Cohen 1960)."""
    n = len(pairs)
    if not n:
        return None
    a, b = Counter(x for x, _ in pairs), Counter(y for _, y in pairs)
    luck = sum(a[k] * b[k] for k in a) / n**2
    return (sum(x == y for x, y in pairs) / n - luck) / (1 - luck) if luck < 1 else None


def words_shared(said, right):
    """F1 over the words two texts have in common, as in the SQuAD test."""
    a, b = (Counter(t for t in re.split(r"\W+", x.lower()) if t) for x in (said, right))
    both = sum((a & b).values())
    return 2 * both / (a.total() + b.total()) if both else 0.0


def corrected(hits, total, good, bad):
    """The true rate behind the marks of a judge with known errors (arXiv 2511.21140).
    `good` is its rate on answers a person called right, `bad` on answers a person called wrong."""
    sens, spec, p = good["hits"] / good["total"], bad["hits"] / bad["total"], hits / total
    power = sens + spec - 1
    if power <= 0:
        return None
    value = min(1.0, max(0.0, (p + spec - 1) / power))
    # The range includes that the exam was short, too. Formulas 6 to 8 of the paper.
    n, m, k, z = total + 1.96**2, good["total"] + 2, bad["total"] + 2, 1.96
    p2, a, b = (hits + z * z / 2) / n, (good["hits"] + 1) / m, (bad["hits"] + 1) / k
    power2 = a + b - 1
    if power2 <= 0:
        return dict(rate=round(value, 4), range=[0.0, 1.0])
    mid, va, vb = (p2 + b - 1) / power2, a * (1 - a) / m, b * (1 - b) / k
    shift = 2 * z * z * (mid * va - (1 - mid) * vb)
    half = z * math.sqrt(p2 * (1 - p2) / n + (1 - mid) ** 2 * vb + mid**2 * va) / power2
    low, high = (min(1.0, max(0.0, mid + shift + s * half)) for s in (-1, 1))
    return dict(rate=round(value, 4), range=[round(low, 4), round(high, 4)])
