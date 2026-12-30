"""Checks on an experiment's data before anyone trusts a score, and the tools to fix what they find.

python -m lab.quality EXP-001 [--model e4b]

The ideas come from the mentor data pack: matched pairs, families, a recheck by rules, a test of the
marking itself, and a blind review sheet. Here they work for any experiment.
"""

import argparse
import csv
import hashlib
import io
import json
from collections import Counter, defaultdict

from . import explore, grading, models, resources, rules, store, workspace
from .tasks import ExperimentTask
from .usecases import task_for

ROWS = ("questions", "training", "calibration", "examples")


def finding(level, title, detail, items=(), file=None):
    """level: ok, note or problem."""
    return dict(level=level, title=title, detail=detail, items=[str(i) for i in items][:40], file=file)


def balance(task, r, rows):
    """How often each right answer appears. A lopsided set can be passed by always saying one thing."""
    field, answers = task.spec.label_field, []
    for row in rows:
        gold = row.get("answer")
        if gold in (None, ""):
            continue
        if isinstance(gold, dict):
            gold = gold.get(field) if field else next(iter(gold.values()), None)
        answers.append(resources.as_text(gold) if gold is not None else "null")
    seen = Counter(answers)
    if len(answers) < 10 or len(seen) > max(12, len(answers) / 3):
        return []
    top, count = seen.most_common(1)[0]
    items = [f"{k}: {n}" for k, n in seen.most_common()]
    if count / len(answers) > 0.7:
        return [finding("problem", "One answer is far too common",
                        f"Always answering \"{top}\" would score {count / len(answers):.0%}.", items, r.id)]  # fmt: skip
    return [finding("ok", "Answers are balanced",
                    f"Always giving the most common answer would score {count / len(answers):.0%}.", items, r.id)]  # fmt: skip


def differences(a, b, path=""):
    """The names of the values that differ between two rows."""
    if isinstance(a, dict) and isinstance(b, dict):
        return [x for k in sorted({*a, *b}) for x in differences(a.get(k), b.get(k), f"{path}.{k}" if path else k)]
    return [] if a == b else [path]


def pairs(r, rows):
    """Two questions of a pair may differ in one place only, or the pair proves nothing."""
    found, bad = defaultdict(list), []
    for row in rows:
        if row.get("pair"):
            found[str(row["pair"])].append(row)
    for name, group in found.items():
        if len(group) == 2:
            keep = [{k: g.get(k) for k in ("prompt", "context", "facts")} for g in group]
            if keep[0]["facts"] and keep[1]["facts"]:
                changed = differences(keep[0]["facts"], keep[1]["facts"])
                if len(changed) > 1:
                    bad.append(f"{name}: {len(changed)} facts differ ({', '.join(changed[:4])})")
                elif not changed and keep[0] == keep[1]:
                    bad.append(f"{name}: both questions are the same")
    if not found:
        return []
    if bad:
        return [finding("problem", "Some pairs differ in more than one fact",
                        "You could not tell which change made the difference.", bad, r.id)]  # fmt: skip
    return [finding("ok", "Pairs are clean", f"{len(found)} pairs. None differs in more than one fact.", (), r.id)]


def recheck(experiment, task, r, rows):
    """Work out every answer again with the rules file. A disagreement means one of the two is wrong."""
    file = next(iter(experiment.of("rules")), None)
    usable = [row for row in rows if row.get("facts") and row.get("answer") not in (None, "")]
    if not file or not usable:
        return []
    policy, wrong = task.read(file.id), []
    for row in usable:
        outcome, rule = rules.decide(policy, row["facts"])
        gold = row["answer"]
        if isinstance(gold, dict):
            clash = [k for k, v in outcome.items() if k in gold and gold[k] != v]
        else:
            field = task.spec.label_field
            said = outcome.get(field) if field else next(iter(outcome.values()), None)
            clash = [] if resources.same(resources.as_text(said)) == resources.same(str(gold)) else ["answer"]
        if clash:
            wrong.append(f"{row['id']}: the file says {resources.as_text(gold)}, rule {rule} gives {json.dumps(outcome)}")
    if wrong:
        return [finding("problem", "Rules and answers disagree",
                        f"{len(wrong)} of {len(usable)} answers do not follow {file.name}. Correct the answer or the rule.",
                        wrong, r.id)]  # fmt: skip
    return [finding("ok", "Rules and answers agree", f"{len(usable)} answers worked out again with {file.name}.", (), r.id)]


def broken(case, spec):
    """Answers that must be marked wrong, made from the right one."""
    gold = case.key
    yield "empty", ""
    if spec.scoring == "json" and isinstance(gold, dict):
        yield "cut off", json.dumps(gold)[:-1]
        first = (spec.fields or list(gold))[0]
        yield "field missing", json.dumps({k: v for k, v in gold.items() if k != first})
        yield "wrong value", json.dumps({**gold, first: "not the right value"})
    elif spec.scoring == "number":
        yield "wrong number", str((float(gold) if str(gold).replace(".", "").lstrip("-").isdigit() else 0) + 1e6 + spec.tolerance)
    elif spec.scoring == "label":
        yield from ((f"says {x}", x) for x in spec.labels if resources.same(x) != resources.same(str(gold)))
        yield "names every label", " or ".join(spec.labels)
    else:
        yield "unrelated text", "zzz"


def marking(task, r, rows):
    """Give the marker the right answer and broken ones. It has to tell them apart."""
    if task.spec.scoring not in grading.BY_CODE:
        return []
    from .tasks import Question

    good = bad = tried = 0
    missed = []
    for row in rows:
        case = Question(row, task)
        if case.key is None:
            continue
        try:
            right = case.judge(resources.as_text(case.key), [])["score"]
        except ValueError as e:
            missed.append(str(e))
            continue
        good += 1
        if not right or not right["total"]:
            missed.append(f"{case.id}: its own right answer is marked wrong")
        accepted = {resources.same(resources.as_text(a)) for a in (case.key, *(row.get("accept") or []))}
        for name, text in broken(case, task.spec):
            if resources.same(text) in accepted:
                continue
            tried += 1
            score = case.judge(text, [])["score"]
            if score and score["total"]:
                bad += 1
                missed.append(f"{case.id}: accepts a wrong answer ({name})")
    if not good and not missed:
        return []
    if missed:
        return [finding("problem", "The marking makes mistakes",
                        "Change how answers are marked on the Overview tab, or correct these questions.", missed, r.id)]  # fmt: skip
    return [finding("ok", "The marking works", f"{good} right answers accepted and {tried} broken ones refused.", (), r.id)]


def families(experiment, held):
    """Questions about one story belong in one set. Otherwise the model has already seen half of it."""
    places = defaultdict(set)
    for r, rows in held:
        for row in rows:
            if row.get("family"):
                places[str(row["family"])].add(r.name)
    if not places:
        return []
    split = [f"{k}: {', '.join(sorted(v))}" for k, v in places.items() if len(v) > 1]
    if split:
        return [finding("problem", "Families are split between files", "Move each family into one file.", split)]
    return [finding("ok", "Families stay together", f"{len(places)} families, each in one file.")]


def match_ontology(graph, ontology):
    """Every node and link must be of a declared kind."""
    kinds, relations = resources.ontology_parts(ontology)
    by_id, out = {n["id"]: n for n in graph["nodes"]}, []
    for n in graph["nodes"]:
        if n["kind"] not in kinds:
            out.append(f"{n['id']}: {n['kind']} is not a declared kind")
        else:
            lacks = [f for f in kinds[n["kind"]].get("fields", []) if n.get(f) in (None, "")]
            out += [f"{n['id']}: {f} is missing" for f in lacks]
    for e in graph["edges"]:
        ends = [by_id[e["source"]]["kind"], by_id[e["target"]]["kind"]]
        if e["relation"] not in relations:
            out.append(f"{e['source']} → {e['relation']} → {e['target']}: this link is not declared")
        elif relations[e["relation"]] != ends:
            want = " to ".join(relations[e["relation"]])
            out.append(f"{e['source']} → {e['relation']} → {e['target']}: must join {want}")
    return out


def lengths(model, task, held, techniques=()):
    """Longest question and answer in tokens, with the chosen capabilities, for one model."""
    from transformers import AutoTokenizer

    folder = models.locate(model)
    item = next((m for m in models.registry() if m["id"] == model), None)
    if not folder or not item or not item["ready"]:
        raise ValueError(f"{model} is not on this computer")
    if "train" not in item["can"]:
        raise ValueError("Token counts need the original model, not a GGUF file")
    tok, out = AutoTokenizer.from_pretrained(folder, local_files_only=True), []
    for r, rows in held:
        ask, reply, longest = 0, 0, ""
        for case in cases_of(task, r, rows):
            messages, _ = case.messages(list(techniques) if r.kind == "questions" else [])
            size = len(tok.apply_chat_template(messages, add_generation_prompt=True, tokenize=True, return_dict=True)["input_ids"])
            if size > ask:
                ask, longest = size, case.id
            if case.key is not None:
                reply = max(reply, len(tok(resources.as_text(case.key), add_special_tokens=False)["input_ids"]))
        out.append(dict(file=r.id, name=r.name, kind=r.kind, rows=len(rows), prompt=ask, answer=reply, longest=longest))
    return dict(model=model, rows=out)


def cases_of(task, r, rows):
    from .tasks import Question

    task = task.for_set(r.id)
    return [Question({"id": f"row {n}", **row}, task) for n, row in enumerate(rows, 1)]


def load_rows(experiment):
    task = ExperimentTask(experiment)
    return task, [(r, task.read(r.id)) for r in experiment.of(*ROWS)]


def report(key):
    """Everything that can be checked without a model."""
    experiment = store.load(key)
    task, held = load_rows(experiment)
    out = []
    for r in experiment.resources:
        try:
            if store.digest(store.locate(experiment, r)) != r.sha256:
                out.append(finding("problem", f"{r.name} was changed outside the lab",
                                   "Open the file, check it and save it again here.", (), r.id))  # fmt: skip
        except ValueError as e:
            out.append(finding("problem", f"{r.name} is missing", str(e), (), r.id))
    for r, rows in held:
        if r.kind == "questions":
            own = task.for_set(r.id)
            out += balance(own, r, rows) + pairs(r, rows) + recheck(experiment, own, r, rows) + marking(own, r, rows)
            if not r.reviewed_by:
                out.append(finding("note", f"No person has checked {r.name}",
                                   "Download the review sheet, have someone fill it in, then bring it back.", (), r.id))  # fmt: skip
    out += families(experiment, held) + explore.look(key)["findings"]
    meaning = next(iter(experiment.of("ontology")), None)
    if meaning:
        for g in experiment.of("graph"):
            wrong = match_ontology(task.read(g.id), task.read(meaning.id))
            out.append(finding("problem", f"{g.name} does not fit {meaning.name}", "Correct the graph or the ontology.",
                               wrong, g.id) if wrong else
                       finding("ok", f"{g.name} fits {meaning.name}", "Every thing and every link is declared.", (), g.id))  # fmt: skip
    if experiment.plugin:
        mine = task_for(key)
        for split in mine.splits():
            try:
                out.append(finding("ok", f"{split} answers agree with the rules",
                                   f"{len(mine.cases(split, True))} questions worked out again."))  # fmt: skip
            except ValueError as e:
                out.append(finding("problem", f"{split} has a problem", str(e)))
    order = dict(problem=0, note=1, ok=2)
    return dict(findings=sorted(out, key=lambda f: order[f["level"]]),
                problems=sum(f["level"] == "problem" for f in out))  # fmt: skip


# --- Building a graph from tables


def build_graph(key, things, links, name, ontology=None):
    """Join a table of things and a table of links into one graph file of this experiment."""
    experiment = store.load(key)
    task = ExperimentTask(experiment)
    rows = {}
    for role, rid, columns in (("things", things, {"id", "label", "kind"}), ("links", links, {"source", "relation", "target"})):
        r = experiment.resource(rid)
        path = store.locate(experiment, r)
        rows[role] = [row for _, row in resources.records(path.name, path.read_bytes())]
        if not rows[role] or not columns <= set().union(*rows[role]):
            raise ValueError(f"{r.name} needs the columns {', '.join(sorted(columns))}")
    for n in rows["things"]:
        for axis in ("x", "y"):
            if axis in n:
                n[axis] = float(n[axis])
    graph = dict(nodes=rows["things"], edges=[{k: e.get(k) for k in ("source", "relation", "target")} for e in rows["links"]])
    if errors := resources.check_graph(graph)[0]:
        raise ValueError(". ".join(errors[:5]))
    if ontology:
        if wrong := match_ontology(graph, task.read(ontology)):
            raise ValueError("Does not fit the ontology. " + ". ".join(wrong[:5]))
    source = f"Built from {experiment.resource(things).name} and {experiment.resource(links).name}"
    data = json.dumps(graph, ensure_ascii=False).encode()
    return workspace.attach(key, f"{store.unique(name, set())}.json", data, "graph", title=name, source=source)


# --- Review by a person, without showing them the stored answer

SHEET = ["id", "question", "context", "facts", "row_hash", "your_answer", "your_name", "note"]


def row_hash(row):
    return hashlib.sha256(json.dumps(row, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def safe(text):
    """Stops a spreadsheet from running a cell as a formula."""
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


def sheet(key, rid):
    """A CSV of the questions in mixed order, without the answers."""
    experiment = store.load(key)
    r = experiment.resource(rid)
    if r.kind != "questions":
        raise ValueError(f"{r.name} is not a question set")
    out = io.StringIO()
    w = csv.DictWriter(out, SHEET, lineterminator="\n")
    w.writeheader()
    for row in sorted(ExperimentTask(experiment).read(rid), key=row_hash):
        w.writerow(dict(id=row["id"], question=safe(row["prompt"]), context=safe(row.get("context") or ""),
                        facts=json.dumps(row["facts"], ensure_ascii=False) if row.get("facts") else "",
                        row_hash=row_hash(row)))  # fmt: skip
    return "\ufeff" + out.getvalue()


def review(key, rid, data):
    """Compare a filled sheet with the stored answers. The set counts as checked only if all agree."""
    from .tasks import Question

    experiment = store.load(key)
    experiment.resource(rid)
    task = ExperimentTask(experiment).for_set(rid)
    rows = {row["id"]: row for row in task.read(rid)}
    seen, names, out = set(), set(), []
    for line, entry in resources.records("sheet.csv", data):
        row = rows.get(str(entry.get("id")))
        if not row or str(row["id"]) in seen:
            raise ValueError(f"Line {line}: unknown or repeated id {entry.get('id')}")
        if entry.get("row_hash") != row_hash(row):
            raise ValueError(f"Line {line}: {row['id']} was changed after this sheet was made. Download a new one")
        seen.add(row["id"])
        said = (entry.get("your_answer") or "").strip()
        if name := (entry.get("your_name") or "").strip():
            names.add(name)
        case = Question(row, task)
        if not said:
            state = "blank"
        elif case.key is None:
            state = "no stored answer"
        elif task.spec.scoring not in grading.BY_CODE:
            state = "agree" if resources.same(said) == resources.same(resources.as_text(case.key)) else "differ"
        else:
            state = "agree" if case.judge(said, [])["score"]["total"] else "differ"
        out.append(dict(id=row["id"], prompt=row["prompt"], stored=resources.as_text(case.key) if case.key is not None else None,
                        said=said, state=state, note=entry.get("note") or ""))  # fmt: skip
    agree = sum(x["state"] == "agree" for x in out)
    whole = agree == len(rows)
    if whole and names:
        workspace.change(key, rid, dict(reviewed_by=", ".join(sorted(names))[:120]))
    return dict(rows=[x for x in out if x["state"] != "agree"], agree=agree, total=len(rows), names=sorted(names),
                missing=sorted(set(rows) - seen), accepted=bool(whole and names))  # fmt: skip


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("experiment")
    p.add_argument("--model", help="also count tokens with this model's tokenizer")
    args = p.parse_args()
    try:
        found = report(args.experiment)
        for f in found["findings"]:
            print(f"{f['level'].upper():8} {f['title']}. {f['detail']}")
            print(*(f"           {i}" for i in f["items"][:10] if f["level"] == "problem"), sep="\n", end="")
        if args.model:
            task, held = load_rows(store.load(args.experiment))
            for x in lengths(args.model, task, held)["rows"]:
                print(f"TOKENS   {x['name']}: question up to {x['prompt']}, answer up to {x['answer']}")
    except (KeyError, ValueError) as e:
        raise SystemExit(f"Stopped: {e}") from e
    raise SystemExit(bool(found["problems"]))
