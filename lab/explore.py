"""What is really in the data: how much, how long, which answers, what repeats, what leaks, what is private.

Nothing here needs a model or an extra package. Every finding names the rows, so a person can look.

python -m lab.explore EXP-001
"""

import argparse
import math
import re
import statistics
from collections import Counter, defaultdict

from . import resources, store
from .tasks import ExperimentTask

ROWS = ("questions", "training", "calibration", "examples")
ALIKE = 0.7  # Share of word groups in common. One other word in a sentence of twenty gives about this much.
MOST = 20_000  # Rows compared with each other in one look.
PAIRS = 50_000  # Enough to see that a set is made from one sentence pattern.
PRIVATE = dict(
    email=r"(?<![\w.])[\w.+-]+@[\w-]+\.[\w.-]*[a-z]{2,}",
    phone=r"(?<![\w.,-])(?:\+\d{1,3}[ .-]?)(?:\(?\d{2,4}\)?[ .-]?){2,4}\d{2,4}(?!\w)|\(\d{3}\) ?\d{3}-\d{4}",
    card=r"(?<![\w.-])(?:\d{4}[ -]){3}\d{4}(?!\w)|(?<![\w.-])\d{15,16}(?!\w)",
    iban=r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,7}(?: ?[A-Z0-9]{1,3})?\b",
    social_security=r"(?<![\w-])\d{3}-\d{2}-\d{4}(?![\w-])",
    key=r"\b(?:sk|pk|ghp|hf|xox[bap])[-_][A-Za-z0-9_-]{16,}",
)
NAMES = dict(email="email address", phone="phone number", card="card number", iban="bank account",
             social_security="social security number", key="access key")  # fmt: skip
MADE_UP = re.compile(r"@(?:[\w-]+\.)*(?:example\.(?:com|org|net)|\w+\.(?:example|test|invalid))$|555[ .-]?01\d\d$", re.I)


# --- Texts that are nearly the same


def shingles(text):
    """Groups of three words. Numbers and names stay, because they often make the difference."""
    words = re.findall(r"\w+", text.casefold())
    return {" ".join(words[i : i + 3]) for i in range(len(words) - 2)} or ({" ".join(words)} if words else set())


def alike(texts, least=ALIKE):
    """Every pair of texts that share at least this much. Exact, and fast because only rare word groups are looked up.

    Two sets that overlap this much must share one of their first few groups when these are sorted rarest first.
    """
    sets = [shingles(t) for t in texts]
    often = Counter(s for one in sets for s in one)
    index, pairs = defaultdict(list), []
    for i, one in enumerate(sets):
        if not one:
            continue
        order = sorted(one, key=lambda s: (often[s], s))
        first = order[: len(order) - math.ceil(least * len(order)) + 1]
        for j in {j for s in first for j in index[s]}:
            other = sets[j]
            if min(len(one), len(other)) < least * max(len(one), len(other)):
                continue
            both = len(one & other)
            share = both / (len(one) + len(other) - both)
            if share >= least:
                pairs.append((j, i, round(share, 3)))
        if len(pairs) >= PAIRS:
            break
        for s in first:
            index[s].append(i)
    return sorted(pairs, key=lambda p: -p[2])


# --- One file


def luhn(digits):
    """Real card numbers follow this check, random digits mostly do not."""
    total = sum(sum(divmod(int(d) * (1 + i % 2), 10)) for i, d in enumerate(reversed(digits)))
    return total % 10 == 0


def private(text):
    """Kinds of private data in a text. Addresses that are reserved for examples do not count."""
    found = []
    for kind, pattern in PRIVATE.items():
        hits = [m[0] for m in re.finditer(pattern, text)]
        if kind == "card":
            hits = [h for h in hits if luhn(re.sub(r"\D", "", h))]
        if any(not MADE_UP.search(h) for h in hits):
            found.append(kind)
    return found


def spread(values):
    if not values:
        return None
    ordered = sorted(values)
    return dict(least=ordered[0], middle=round(statistics.median(ordered)), most=ordered[-1],
                high=ordered[math.ceil(0.95 * len(ordered)) - 1])  # fmt: skip


def answer_of(row, field=""):
    gold = row.get("answer")
    if isinstance(gold, dict) and field:
        gold = gold.get(field)
    return None if gold in (None, "") else resources.as_text(gold)


def full(row):
    return " ".join(filter(None, (row.get("context") or "", row.get("prompt") or "",
                                  resources.as_text(row["facts"]) if row.get("facts") else "")))  # fmt: skip


def smallest(n, changing=0.2):
    """The smallest gain, in points, that this many questions can show, if one answer in five changes."""
    return min(1, 1.96 * math.sqrt(changing / n)) if n else None


def describe(r, rows, field=""):
    """Numbers about one file, for the page and for reports."""
    answers = [answer_of(row, field) for row in rows]
    seen = Counter(a for a in answers if a is not None)
    groups = defaultdict(Counter)
    for row, a in zip(rows, answers):
        if row.get("group"):
            groups[str(row["group"])][a if a is not None else "no answer"] += 1
    few = 0 < len(seen) <= 40 and (len(seen) <= 12 or len(seen) <= len(rows) / 3)
    return dict(
        id=r.id, name=r.name, kind=r.kind, split=r.split, rows=len(rows), unanswered=sum(a is None for a in answers),
        question=spread([len(full(row).split()) for row in rows]),
        answer=spread([len(a.split()) for a in answers if a is not None]),
        kinds=len(seen), answers=[[a[:120], n] for a, n in seen.most_common(40)] if few else [],
        groups=[dict(name=g, rows=sum(c.values()), answers=dict(c) if few else {}) for g, c in
                sorted(groups.items(), key=lambda x: -sum(x[1].values()))[:60]],
        smallest=smallest(len(rows)) if r.kind == "questions" else None,
    )  # fmt: skip


# --- The whole experiment


def look(key):
    from .quality import finding  # It shows these findings beside its own.

    e = store.load(key)
    task = ExperimentTask(e)
    held = [(r, task.read(r.id)) for r in e.of(*ROWS)]
    out = []
    places = [(r, n, row) for r, rows in held for n, row in enumerate(rows, 1)][:MOST]

    def at(i):
        r, n, row = places[i]
        return f"{r.name}, {row.get('id') or f'row {n}'}"

    inside, across = [], []
    for i, j, share in alike([full(row) for _, _, row in places]):
        (ra, _, a), (rb, _, b) = places[i], places[j]
        if ra.id == rb.id:
            if not (a.get("pair") and a.get("pair") == b.get("pair")):  # Pairs are alike on purpose.
                inside.append((i, j, share))
        elif "questions" in (ra.kind, rb.kind):
            across.append((i, j, share))

    def lines(pairs):
        return [f"{share:.0%} the same: {at(i)} and {at(j)}: {str(places[j][2].get('prompt'))[:90]}" for i, j, share in pairs]

    if across:
        out.append(finding("note", "Questions that are nearly the same are in more than one file",
                           f"{len(across)} pairs. If a model trained on one of them, the other is no longer a fair test. "
                           "Compare them, and move or rewrite one.", lines(across)))  # fmt: skip
    if inside:
        out.append(finding("note", "Some questions are nearly the same",
                           f"{len(inside)} pairs in one file. They count like independent questions, but they are not. "
                           "If they differ on purpose, give them the same pair.", lines(inside)))  # fmt: skip

    said = defaultdict(list)
    for i, (r, _, row) in enumerate(places):
        if (a := answer_of(row)) is not None:
            said[resources.same(full(row))].append((i, resources.same(a)))
    clash = [group for group in said.values() if len({a for _, a in group}) > 1]
    if clash:
        out.append(finding("problem", "The same question has two different answers", "At least one of them is wrong.",
                           [" and ".join(at(i) for i, _ in g[:3]) for g in clash]))  # fmt: skip

    hits = [(i, kinds) for i, (_, _, row) in enumerate(places)
            if (kinds := private(f"{full(row)} {answer_of(row) or ''}"))]  # fmt: skip
    if hits:
        out.append(finding("note", "Possible private data",
                           "Replace it with made-up data, or keep this experiment on this computer.",
                           [f"{at(i)}: {', '.join(NAMES[k] for k in kinds)}" for i, kinds in hits]))  # fmt: skip

    files = [describe(r, rows, e.marking(r.id).label_field) for r, rows in held]
    for (r, rows), f in zip(held, files):
        if r.kind == "questions" and f["groups"]:
            thin = [f"{g['name']}: {g['rows']}" for g in f["groups"] if g["rows"] < 10]
            if thin:
                out.append(finding("note", f"Some topics in {r.name} have fewer than 10 questions",
                                   "Their own scores mean little. Add questions, or join topics.", thin, r.id))  # fmt: skip
    if held and not (across or inside or clash):
        out.append(finding("ok", "No repeated or nearly repeated questions", f"{len(places)} rows compared with each other."))
    return dict(files=files, findings=out, compared=len(places), rows=sum(len(rows) for _, rows in held))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("experiment")
    args = p.parse_args()
    try:
        seen = look(args.experiment)
    except (KeyError, ValueError) as e:
        raise SystemExit(f"Stopped: {e}") from e
    for f in seen["files"]:
        print(f"{f['name']} ({f['kind']}): {f['rows']} rows, {f['unanswered']} without an answer")
        if f["question"]:
            print("  words per question: {least} to {most}, middle {middle}".format(**f["question"]))
        if f["answers"]:
            print("  answers: " + ", ".join(f"{a} {n}" for a, n in f["answers"][:8]))
        if f["groups"]:
            print("  topics: " + ", ".join(f"{g['name']} {g['rows']}" for g in f["groups"][:12]))
        if f["smallest"]:
            print(f"  can show a gain of about {f['smallest'] * 100:.0f} points or more, if one answer in five changes")
    for f in seen["findings"]:
        print(f"{f['level'].upper():8} {f['title']}. {f['detail']}")
        print(*(f"           {i}" for i in f["items"][:8]), sep="\n", end="\n" if f["items"] else "")
