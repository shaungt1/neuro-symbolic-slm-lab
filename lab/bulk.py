"""Question runs from Chat: give a whole table of questions to one or several models and mark every answer.

A run belongs to an experiment or to none. It is a folder with three files:
    source.json    the table as it was read
    bulk.json      what each column means, how answers are marked, and which models were asked
    answers.jsonl  one line per answer, written the moment it exists, so a crash or a stop loses nothing

A run is for finding out quickly. A test in lab/benchmark.py is the scored proof, with locked plans and reviews.
"""

import csv
import hashlib
import io
import json
import re
import shutil
import statistics
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor

from pydantic import BaseModel, ConfigDict, Field

from . import events, grading, intake, metrics, optimizations, store
from .paths import STATE

LONGEST = 5000  # Questions in one table.
ROLES = ("id", "prompt", "answer", "accept", "reject", "intent", "tolerance", "context")
METHODS = dict(
    contains="The right answer appears somewhere in the reply",
    exact="The reply is exactly the right answer",
    number="The last number in the reply is the right one",
    label="The reply names the right one of a few allowed answers",
    intent="The reply names the right intent",
    json="The reply is JSON, and its fields match",
    meaning="The reply means the same. A person or a judge decides",
    none="There are no right answers. Only compare the models with each other",
)
NAMES = dict(
    id=("id", "nr", "number", "row", "key"),
    prompt=("prompt", "question", "input", "query", "instruction", "request", "text", "user", "message", "utterance"),
    answer=("answer", "right_answer", "correct_answer", "expected", "expected_answer", "correct", "gold", "target",
            "output", "reference", "completion", "response", "label", "value"),
    accept=("accept", "also_right", "alternatives", "aliases", "other_answers", "correct_answers"),
    reject=("reject", "false_answer", "false_answers", "wrong_answer", "wrong_answers", "incorrect_answers", "incorrect",
            "distractors", "wrong"),
    intent=("intent", "intention", "category", "class"),
    tolerance=("tolerance", "margin"),
    context=("context", "passage", "document", "background"),
)  # fmt: skip
guard = threading.RLock()


class Setup(BaseModel):
    """What the columns mean, and how an answer is marked."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(default="", max_length=120)
    columns: dict[str, str] = Field(default_factory=dict)
    method: str = "contains"
    labels: list[str] = Field(default_factory=list, max_length=100)
    tolerance: float = Field(default=0, ge=0)
    control: str = Field(default="", max_length=64)


# --- Files


def root(experiment):
    return store.folder(experiment) / "runs" / "bulk" if experiment else STATE / "bulk"


def home(ident):
    """The folder of a run, wherever it belongs."""
    if not re.fullmatch(r"[a-f0-9]{16}", ident or ""):
        raise KeyError(ident)
    for place in (root(None), *(root(k) for k in store.folders())):
        if (place / ident / "bulk.json").is_file():
            return place / ident
    raise KeyError(ident)


def read(ident):
    return json.loads((home(ident) / "bulk.json").read_text("utf8"))


def save(meta):
    store.write(home(meta["id"]) / "bulk.json", json.dumps(meta, indent=2, ensure_ascii=False))
    return meta


def answers(place):
    """Every answer once. The newest line wins. A line cut off by a crash is skipped."""
    found, path = {}, place / "answers.jsonl"
    if path.is_file():
        for line in path.read_text("utf8").splitlines():
            try:
                a = json.loads(line)
                found[a["run"], a["row"]] = a
            except (ValueError, KeyError, TypeError):
                continue
    return found


def add_answer(place, a):
    path = place / "answers.jsonl"
    with guard, path.open("ab+") as f:
        if f.tell():
            f.seek(-1, 2)
            if f.read(1) != b"\n":  # A crash cut the last line off. It must not swallow this one.
                f.write(b"\n")
        f.write((json.dumps(a, ensure_ascii=False) + "\n").encode())


def replace_answers(place, found):
    store.write(place / "answers.jsonl", "".join(json.dumps(a, ensure_ascii=False) + "\n" for a in found.values()))


# --- Bringing a table in


def several(value):
    if isinstance(value, list):
        return [v for v in value if v not in (None, "")]
    return [x.strip() for x in re.split(r"[;|\n]", str(value)) if x.strip()] if value not in (None, "") else []


def guess(table):
    """The likely meaning of each column, and the likely way to mark. The person confirms both."""
    heads = list(dict.fromkeys(k for r in table for k in r))
    columns = {}
    for role, names in NAMES.items():
        found = next((n for n in names if n in heads and n not in columns.values()), "")
        if found:
            columns[role] = found
    if "prompt" not in columns:
        left = [h for h in heads if h not in columns.values()]
        if left:  # The column with the most words is the best guess.
            columns["prompt"] = max(left, key=lambda h: sum(len(str(r.get(h, ""))) for r in table[:200]))
    keys = [r[columns["answer"]] for r in table if columns.get("answer") and r.get(columns["answer"]) not in (None, "")]
    if not keys:
        return columns, "intent" if columns.get("intent") else "none"
    words = [str(k).strip() for k in keys]
    if all(isinstance(k, dict) or grading.parse_json(str(k))[0] is not None for k in keys):
        return columns, "json"
    if all(re.fullmatch(r"[-+]?[\d,]*\.?\d+(?:[eE][-+]?\d+)?\s*%?", w) for w in words):
        return columns, "number"
    few = {w.casefold() for w in words}
    if len(few) <= 12 and len(words) >= 3 * len(few) and max(len(w) for w in words) <= 40:
        return columns, "label"
    return columns, "meaning" if statistics.mean(len(w.split()) for w in words) > 8 else "contains"


def create(name, table, experiment=None, **known):
    """Keep a table. Nothing is asked yet."""
    if len(table) > LONGEST:
        raise ValueError(f"This table has {len(table):,} rows. Use at most {LONGEST:,} at a time")
    if experiment:
        store.folder(experiment)
    columns, method = guess(table)
    ident = uuid.uuid4().hex[:16]
    place = root(experiment) / ident
    store.write(place / "source.json", json.dumps(table, ensure_ascii=False))
    meta = dict(id=ident, name=name[:120], experiment=experiment, created=store.now(), count=len(table),
                heads=list(dict.fromkeys(k for r in table for k in r)), columns=columns, method=method, labels=[],
                tolerance=0, runs=[], control="", source=name[:200])  # fmt: skip
    store.write(place / "bulk.json", json.dumps(meta | known, indent=2, ensure_ascii=False))
    return setup(ident, Setup(name=meta["name"], **{k: (meta | known)[k] for k in ("columns", "method", "labels", "tolerance")}))


def upload(name, data, experiment=None):
    return create(name, intake.rows_of(name, data), experiment)


def from_set(experiment, key):
    """Use a question set of the experiment. Its final test stays closed, because looking at it would spoil it."""
    e = store.load(experiment)
    r = e.resource(key)
    if r.kind != "questions":
        raise ValueError(f"{r.name} is not a question set")
    if r.split == "test":
        raise ValueError("This is the final test of the experiment. Run it once, on the Benchmarks page")
    if e.plugin:
        raise ValueError("These questions are about people in this experiment's records. Run them on the Benchmarks page")
    from .usecases import task_for

    table = task_for(experiment).read(key)
    spec = e.marking(key)
    method = {"manual": "meaning"}.get(spec.scoring, spec.scoring)
    return create(r.name, table, experiment, method=method, labels=spec.labels, tolerance=spec.tolerance)


def keep(ident, experiment, split="development"):
    """Make this list a question set of an experiment, so that it can be used for scored tests again and again."""
    from . import workspace

    meta = read(ident)
    intent, table = meta["method"] == "intent", []
    for r in rows(meta):
        answer = r["intent"] if intent else r["answer"]
        row = dict(id=r["id"], prompt=r["prompt"], answer=answer, accept=r["accept"], context=r["context"], group="" if intent else r["intent"])
        table.append({k: v for k, v in row.items() if v not in (None, "", [])})
    marking = store.Task(scoring={"intent": "label", "none": "manual"}.get(meta["method"], meta["method"]),
                         labels=meta["labels"], tolerance=meta["tolerance"])  # fmt: skip
    data = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in table).encode()
    name = (re.sub(r"[^a-zA-Z0-9_-]+", "-", meta["name"].rsplit(".", 1)[0]).strip("-") or "questions")[:40]
    lost = "The list also named false answers. Scored tests do not use them." if meta["columns"].get("reject") else ""
    return workspace.attach(experiment, f"{name}.jsonl", data, "questions", split=split, title=meta["name"],
                            source=f"Question list from Chat, {meta['source']}"[:500], marking=marking, note=lost)  # fmt: skip


def rows(meta, place=None):
    """The table with the meaning of its columns applied."""
    table = json.loads(((place or home(meta["id"])) / "source.json").read_text("utf8"))
    col, out, seen = meta["columns"], [], set()
    for n, raw in enumerate(table, 1):
        def cell(role):
            return raw.get(col.get(role) or "", None)

        prompt = str(cell("prompt") or "").strip()
        if not prompt:
            continue
        ident = str(cell("id") or n).strip()[:80]
        while ident in seen:
            ident += "+"
        seen.add(ident)
        try:
            tolerance = float(cell("tolerance") or meta["tolerance"])
        except ValueError:
            tolerance = meta["tolerance"]
        out.append(dict(
            id=ident, prompt=prompt, context=str(cell("context") or ""), answer=cell("answer"),
            accept=several(cell("accept")), reject=several(cell("reject")), tolerance=tolerance,
            intent=str(cell("intent") or "").strip(),
        ))  # fmt: skip
    return out


def words(row):
    """What the model reads."""
    return f"{row['context']}\n\n{row['prompt']}" if row["context"] else row["prompt"]


def setup(ident, body):
    """Set or change the meaning of the columns. Answers that exist are marked again, and none is asked again."""
    if body.method not in METHODS:
        raise ValueError(f"There is no way of marking called {body.method}")
    with guard:
        meta, place = read(ident), home(ident)
        unknown = [c for c in body.columns.values() if c and c not in meta["heads"]] + [k for k in body.columns if k not in ROLES]
        if unknown:
            raise ValueError("Not in this table: " + ", ".join(unknown))
        old, had = rows(meta, place), answers(place)
        meta.update(body.model_dump(exclude={"control", "name"}), columns={k: v for k, v in body.columns.items() if v})
        meta["name"] = body.name or meta["name"]
        if body.control and any(r["id"] == body.control for r in meta["runs"]):
            meta["control"] = body.control
        now = rows(meta, place)
        if had and [(r["id"], words(r)) for r in old] != [(r["id"], words(r)) for r in now]:
            raise ValueError("The questions would change, but there are answers to them already. Add the table again instead")
        if body.method in ("label", "intent") and not body.labels:
            field = "intent" if body.method == "intent" else "answer"
            meta["labels"] = list(dict.fromkeys(str(r[field]).strip() for r in now if r[field] not in (None, "")))[:100]
        if had:
            by_id = {r["id"]: r for r in now}
            for a in had.values():
                if a["row"] in by_id and a["scored_by"] != "you" and a["status"] == "complete":
                    a.update(mark(by_id[a["row"]], a["answer"], meta))
            replace_answers(place, had)
        save(meta)
    return view(ident)


# --- Marking


def says(answer, text):
    return re.search(rf"(?<!\w){re.escape(text.casefold())}(?!\w)", answer.casefold()) is not None


def mark(row, answer, meta):
    """Right, wrong or unclear, with the reason. Known false answers count against a reply."""
    method = meta["method"]
    if method == "none":
        return dict(result="unclear", why="This table has no right answers", scored_by="nobody", labels=None)
    key = row["intent"] if method == "intent" else row["answer"]
    try:
        found = grading.grade(answer, key, "label" if method == "intent" else method, row["accept"], meta["labels"],
                              tolerance=row["tolerance"])  # fmt: skip
    except ValueError as e:
        found = dict(result="unclear", why=str(e), scored_by="person", labels=None)
    said = grading.final(answer) or ""
    false = next((str(x) for x in row["reject"] if says(said, str(x))), None)
    if false is not None and found["result"] != "wrong":
        both = found["result"] == "right"
        found |= dict(result="unclear" if both else "wrong", scored_by="person" if both else "code",
                      why=f"It has the right answer and also a known false one: {false}" if both
                      else f"It gives a known false answer: {false}")  # fmt: skip
    return {k: found[k] for k in ("result", "why", "scored_by", "labels")}


def decide(ident, run, row, result, note=""):
    """A person's decision. It stays when the way of marking changes. `None` gives it back to the code."""
    with guard:
        place, meta = home(ident), read(ident)
        found = answers(place)
        a = found.get((run, row))
        if not a:
            raise KeyError(row)
        if result is None:
            a.update(mark(next(r for r in rows(meta, place) if r["id"] == row), a["answer"], meta))
        else:
            a.update(result=result, scored_by="you", why=note[:500] or "You decided this")
        add_answer(place, a)
    return view(ident)


# --- Asking


def signature(target, techniques, req):
    """The same model with the same settings is the same run, so it can be continued."""
    keep = dict(target=target.model_dump(), techniques=sorted(techniques), system=req.system, sampling=req.sampling().model_dump())
    return hashlib.sha256(json.dumps(keep, sort_keys=True).encode()).hexdigest()[:12], keep


tasks = {}  # Question runs at work: ID -> dict(stop, done, total). They do not depend on an open page.
failed = {}  # ID -> why the last one ended early


def begin(req):
    """Start asking in the background. The pages hear about every answer through lab/events.py."""
    from . import runs

    read(req.bulk)
    with guard:
        if req.bulk in tasks:
            raise RuntimeError("These questions are being asked right now")
        if runs.lock.locked():
            other = next(iter(tasks), None)
            raise RuntimeError(f"The questions of {read(other)['name']} are being asked. Stop that list or wait" if other
                               else "A model is busy. Try again when the current work ends")  # fmt: skip
        failed.pop(req.bulk, None)
        tasks[req.bulk] = dict(stop=threading.Event(), done=0, total=0)
    threading.Thread(target=background, args=(req,), daemon=True, name="lab-questions").start()


def background(req):
    from . import runs

    ident, task = req.bulk, tasks[req.bulk]

    def send(event):
        if event["type"] == "error":
            failed[ident] = event["message"]
        elif event["type"] == "bulk":
            task.update(done=event["done"], total=event["total"])
            events.publish("bulk", ident, running=True, done=event["done"], total=event["total"])

    try:
        runs.execute(req, task["stop"], send)
    finally:
        with guard:
            tasks.pop(ident, None)
        events.publish("bulk", ident, running=False, error=failed.get(ident))


def halt(ident):
    if ident not in tasks:
        raise KeyError(ident)
    tasks[ident]["stop"].set()


def execute(req, stop, send):
    """Ask every open question. Called by lab/runs.py, which makes sure that only one thing uses the models."""
    from . import runs

    meta, place = read(req.bulk), home(req.bulk)
    if (meta["experiment"] or None) != (req.experiment or None):
        raise ValueError("This question run belongs to another experiment. Load that one first")
    asked = rows(meta, place)[: req.first or None]
    if not asked:
        raise ValueError("No question was found. Say which column holds the questions")
    plan = []
    for target in req.targets:
        for techniques in req.variants or [[]]:
            ident, keep = signature(target, techniques, req)
            if ident not in [p[0] for p in plan]:
                plan.append((ident, target, techniques, keep))
    with guard:
        meta = read(req.bulk)
        known = {r["id"] for r in meta["runs"]}
        meta["runs"] += [dict(id=i, started=store.now(), **keep) for i, _, _, keep in plan if i not in known]
        if meta["control"] not in {r["id"] for r in meta["runs"]}:
            meta["control"] = plan[0][0]
        save(meta)
    had = answers(place)
    todo = [(p, r) for p in plan for r in asked if had.get((p[0], r["id"]), {}).get("status") != "complete"]
    total, group, counting = len(plan) * len(asked), uuid.uuid4().hex, threading.Lock()
    count = dict(done=total - len(todo), bad=0)
    send(dict(type="bulk", id=meta["id"], done=count["done"], total=total, answer=None))
    broken = []  # Why it had to end early.

    def ask(ident, target, techniques, row):
        if stop.is_set() or broken:
            return
        one = req.model_copy(update=dict(op="chat", prompt=words(row), techniques=techniques, targets=[target],
                                         history=[], expected=None))  # fmt: skip
        case, messages, facts = runs.prepare_case(one)
        if req.system:
            messages = runs.with_system(messages, req.system)
        run = runs.run_one(one, group, 0, target, facts, messages, stop, lambda e: None, case, save=False)
        if run["status"] == "cancelled":
            return  # Half an answer is not an answer.
        a = dict(run=ident, row=row["id"], status=run["status"], answer=run["answer"], at=store.now(),
                 ms=run["metrics"].get("latency_ms"), tokens=run["metrics"].get("output_tokens"),
                 tokens_s=run["metrics"].get("tokens_s"), checks=(run.get("judgement") or {}).get("checks") or [],
                 cut=(run["metrics"].get("output_tokens") or 0) >= req.limit)  # fmt: skip
        if run["status"] == "complete":
            # The table can be marked in a new way while questions are still being asked.
            a.update(mark(row, run["answer"], read(req.bulk)))
        else:
            a.update(result="unclear", scored_by="nobody", labels=None, why=run["trace"][-1]["detail"] or "It failed")
        with counting:
            add_answer(place, a)
            count["done"] += 1
            count["bad"] = 0 if run["status"] == "complete" else count["bad"] + 1
            send(dict(type="bulk", id=meta["id"], done=count["done"], total=total, answer=a))
            if count["bad"] >= 3:
                broken.append(f"Stopped after three failures in a row. The last one: {a['why']}")

    # One model after another, so only one has to fit in memory. Its questions go side by side when it was
    # started for that.
    for ident, target, techniques, _ in plan:
        mine = [r for p, r in todo if p[0] == ident]
        with ThreadPoolExecutor(optimizations.places(target.optimizations)) as pool:
            for work in [pool.submit(ask, ident, target, techniques, row) for row in mine]:
                work.result()
    if broken:
        raise ValueError(broken[0])


# --- Looking at it


def compare(mine, control):
    """The same questions, before and after. Only pairs that were both decided count."""
    both = [(control[k]["result"], a["result"]) for k, a in mine.items()
            if k in control and {control[k]["result"], a["result"]} <= {"right", "wrong"}]  # fmt: skip
    texts = [control[k]["answer"].strip() == a["answer"].strip() for k, a in mine.items() if k in control]
    lost, fixed = both.count(("right", "wrong")), both.count(("wrong", "right"))
    chance = metrics.mcnemar(lost, fixed)
    word = ("Nothing decided yet" if not both else "The same results" if not lost + fixed
            else ("Better" if fixed > lost else "Worse") + " than the control" if chance < 0.05
            else "Too close to call with this many questions")  # fmt: skip
    return dict(lost=lost, fixed=fixed, pairs=len(both), chance=round(chance, 4), verdict=word,
                same_text=metrics.rate(sum(texts), len(texts)))  # fmt: skip


def summarize(meta, found):
    out = []
    by_run = {}
    for (run, row), a in found.items():
        by_run.setdefault(run, {})[row] = a
    for r in meta["runs"]:
        mine = by_run.get(r["id"], {})
        done = [a for a in mine.values() if a["status"] == "complete"]
        count = {k: sum(a["result"] == k for a in done) for k in ("right", "wrong", "unclear")}
        decided = count["right"] + count["wrong"]
        checks = [all(c["ok"] for c in a["checks"]) for a in done if a["checks"]]
        speeds = [a["tokens_s"] for a in done if a["tokens_s"]]
        out.append(dict(
            id=r["id"], answered=len(done), failed=len(mine) - len(done), **count,
            accuracy=round(count["right"] / decided, 4) if decided else None,
            range=metrics.wilson(count["right"], decided),
            ms=statistics.median([a["ms"] for a in done if a["ms"]] or [0]),
            tokens_s=round(statistics.median(speeds), 1) if speeds else None,
            cut=sum(bool(a.get("cut")) for a in done), checks=metrics.rate(sum(checks), len(checks)),
            classes=metrics.classes([tuple(a["labels"]) for a in done if a.get("labels")]),
            versus=None if r["id"] == meta["control"] else compare(mine, by_run.get(meta["control"], {})),
        ))  # fmt: skip
    return out


def view(ident):
    meta, place = read(ident), home(ident)
    found = answers(place)
    task = tasks.get(ident)
    return dict(meta, running=task and dict(done=task["done"], total=task["total"]), error=failed.get(ident),
                rows=rows(meta, place), answers=list(found.values()), summary=summarize(meta, found), methods=METHODS)


def listing(experiment=None):
    out = []
    for file in root(experiment).glob("*/bulk.json"):
        try:
            meta = json.loads(file.read_text("utf8"))
            out.append({k: meta[k] for k in ("id", "name", "created", "count", "method")}
                       | dict(models=[r["target"]["model"] for r in meta["runs"]], running=meta["id"] in tasks))  # fmt: skip
        except (ValueError, KeyError, OSError):
            continue
    return sorted(out, key=lambda m: m["created"], reverse=True)


def drop(ident):
    if ident in tasks:
        raise RuntimeError("These questions are being asked right now. Stop that first")
    shutil.rmtree(home(ident))


def safe(value):
    """A spreadsheet must show a model's words, never run them as a formula."""
    text = value if isinstance(value, str) else "" if value is None else json.dumps(value, ensure_ascii=False)
    return "'" + text if re.match(r"[=+\-@\t\r]", text) and grading.number(text) is None else text


def export(ident, form="csv"):
    v = view(ident)
    found = {(a["run"], a["row"]): a for a in v["answers"]}
    if form == "jsonl":
        return "".join(json.dumps(dict(r, answers={x["id"]: found.get((x["id"], r["id"])) for x in v["runs"]}),
                                  ensure_ascii=False) + "\n" for r in v["rows"])  # fmt: skip
    out = io.StringIO()
    w = csv.writer(out)
    names = [f"{r['target']['model']} {r['target']['precision']}" + (" + " + ", ".join(r["techniques"]) if r["techniques"] else "")
             for r in v["runs"]]  # fmt: skip
    w.writerow(["id", "question", "right answer", "intent", *(f"{n}: {x}" for n in names for x in ("reply", "result", "why", "marked by"))])
    for r in v["rows"]:
        cells = [found.get((x["id"], r["id"])) or {} for x in v["runs"]]
        w.writerow([safe(x) for x in (r["id"], r["prompt"], r["answer"], r["intent"],
                                      *(c.get(k) for c in cells for k in ("answer", "result", "why", "scored_by")))])  # fmt: skip
    return "\ufeff" + out.getvalue()  # The mark tells Excel that this is UTF-8.
