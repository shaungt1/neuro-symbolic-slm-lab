"""Scored tests. Every answer is saved as it arrives, so a crash keeps what finished.

python -m lab.benchmark run --experiment EXP-000 --model e2b --set demo --techniques rules --allow-draft
python -m lab.benchmark compare RUN_ID RUN_ID
"""

import argparse
import csv
import hashlib
import io
import json
import os
import re
import statistics
import subprocess
import threading
import time
import uuid
from datetime import UTC, datetime

import psutil

from . import grading, metrics, resources, runs, scope, store
from .models import Sampling, Selection, resolve
from .paths import ROOT
from .usecases import task_for

# Controls built into the lab. A plug-in adds its own by returning them from the task's controls().
# Kept here as well so a finished test can still be labelled when the experiment is not at hand.
CONTROLS = dict(
    rules="Rules only, no model",
    keywords="Word matching and rules, no model",
)


def controls(experiment):
    """Ordinary software that can answer the same questions. A model should beat it.

    The task says which it has. A plug-in adds its own by overriding controls() and control().
    """
    return task_for(experiment.id).controls()


def control(name, case, experiment):
    return task_for(experiment.id).control(name, case)


def commit():
    def git(*args):
        out = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
        return out.stdout.strip()

    return dict(commit=git("rev-parse", "HEAD"), dirty=bool(git("status", "--porcelain")))


def write(path, data):
    store.write(path, json.dumps(data, indent=2, default=str))


def percentile(values, share):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, round(share * (len(ordered) - 1)))]


def summarize(task, rows, scheduled, task_set=""):
    """All totals, worked out from the saved answers each time, so a report cannot drift from them."""
    open_rows = [r for r in rows if r["status"] != "failed" and (r["score"] or {}).get("total") is None]
    scored = [r for r in rows if (r["score"] or {}).get("total") is not None]
    hits, counted = sum(bool(r["score"]["total"]) for r in scored), scheduled - len(open_rows)
    out = dict(cases=scheduled, answered=len(rows), correct=hits, ungraded=len(open_rows),
               graded=counted, accuracy=round(hits / counted, 4) if counted else None,
               range=metrics.wilson(hits, counted),
               failed=sum(r["status"] == "failed" for r in rows),
               truncated=sum(bool(r["metrics"].get("truncated")) for r in rows))  # fmt: skip
    timed = [r["metrics"] for r in rows if r["metrics"].get("latency_ms")]
    if timed:
        out["performance"] = dict(
            latency_ms_median=round(statistics.median(m["latency_ms"] for m in timed)),
            latency_ms_p95=percentile([m["latency_ms"] for m in timed], 0.95),
            first_text_ms_median=round(
                statistics.median(m.get("first_text_ms", m["latency_ms"]) for m in timed)
            ),
            tokens_s_median=statistics.median(m["tokens_s"] for m in timed),
            peak_gpu_mb=max((m.get("peak_gpu_mb") or 0) for m in timed),
            rss_mb=max(m["rss_mb"] + m.get("server_rss_mb", 0) for m in timed),
            input_tokens=sum(m.get("input_tokens", 0) for m in timed),
            output_tokens=sum(m["output_tokens"] for m in timed),
        )
    out["quality"] = task.summarize(rows) if task else {}
    pairs = [tuple(r["labels"]) for r in rows if r.get("labels")]
    if pairs:
        out["classes"] = metrics.classes(pairs, task.experiment.marking(task_set).positive if task and task.experiment else "")
    out["groups"] = metrics.groups(rows)
    return out


def run(opts):
    experiment = store.load(opts.experiment)
    task, names = task_for(opts.experiment).for_set(opts.set), [t for t in opts.techniques.split(",") if t]
    tuned = [o for o in opts.optimizations.split(",") if o]
    cases = task.cases(opts.set, opts.allow_draft)
    if not cases:
        raise ValueError("This question set is empty")
    split = opts.set if experiment.plugin else experiment.resource(opts.set).split
    offered = controls(experiment)
    is_control = opts.model in offered or opts.model in CONTROLS
    if is_control and opts.model not in offered:
        raise ValueError(f"{CONTROLS.get(opts.model, opts.model)}: this experiment does not offer that control")
    target = checkpoint = None
    if not is_control:
        target = Selection(model=opts.model, precision=opts.precision, adapter=opts.adapter, optimizations=tuned,
                           off=[x for x in opts.off.split(",") if x])  # fmt: skip
        scope.require_targets(opts.experiment, [target])
        checkpoint = resolve(target)
    sampling = Sampling(limit=opts.limit, seed=opts.seed, temperature=opts.temperature)
    run_id = uuid.uuid4().hex
    home = store.folder(opts.experiment) / "tests" / run_id
    home.mkdir(parents=True)
    asked = [c.messages(names)[0] for c in cases]
    manifest = dict(
        id=run_id, experiment=opts.experiment, pid=os.getpid(), label=opts.label or "", stage=opts.stage,
        created=datetime.now(UTC).isoformat(), status="running", model=opts.model,
        target=target and target.model_dump(), checkpoint=checkpoint, set=opts.set, split=split,
        set_name=opts.set if experiment.plugin else experiment.resource(opts.set).name,
        techniques=names, technique_names=[t.name for t in cases[0].select(names)],
        cases=len(cases), draft_keys=sum(c.draft for c in cases), limit=opts.limit, seed=opts.seed,
        sampling=sampling.model_dump(), task=experiment.marking(opts.set).model_dump(), code=commit(),
        **fingerprints(cases, asked),
        lock_hash=hashlib.sha256((ROOT / "uv.lock").read_bytes()).hexdigest(),
    )  # fmt: skip
    write(home / "manifest.json", manifest)
    if split == "test":
        store.lock_plan(opts.experiment, run_id)
    rows, stop = [], threading.Event()
    try:
        if target:
            print("Loading", opts.model, opts.precision, flush=True)
            began = time.perf_counter()
            runs.engine.prepare(target)
            manifest["load_ms"] = round((time.perf_counter() - began) * 1000)
            # One short unscored answer, so first-use setup does not count as response time.
            runs.engine.generate(target, asked[0], Sampling(limit=4), stop, lambda text: None)
        with (home / "predictions.jsonl").open("w", encoding="utf8") as out:
            for i, (case, messages) in enumerate(zip(cases, asked), 1):
                began = time.perf_counter()
                if is_control:
                    result = dict(status="complete", answer=control(opts.model, case, experiment),
                                  metrics={}, trace=[])  # fmt: skip
                else:
                    request = runs.Request(prompt="test", targets=[target], techniques=names,
                                           **sampling.model_dump())  # fmt: skip
                    result = runs.run_one(request, run_id, i, target, case.messages(names)[1], messages,
                                          stop, lambda e: None, case, save=False)  # fmt: skip
                    manifest.setdefault("environment", result.get("environment"))
                    manifest.setdefault("placement", result.get("placement"))
                failed = result["status"] == "failed"
                verdict = grading.settle(case, result["answer"], names)
                if failed and verdict["score"] is not None:
                    verdict["score"] = {**verdict["score"], "total": False}
                row = dict(id=case.id, status=result["status"], prompt=question(case), messages=messages,
                           answer=result["answer"], error=result["trace"][-1]["detail"] if failed else verdict["error"],
                           metrics=result["metrics"], meta=case.meta, trace=steps_of(result["trace"]),
                           **{k: result[k] for k in ("votes", "repair") if k in result},
                           **{k: v for k, v in verdict.items() if k != "error"})  # fmt: skip
                rows.append(row)
                out.write(json.dumps(row) + "\n")
                out.flush()
                mark = {True: "right", False: "WRONG", None: "to grade"}[(row["score"] or {}).get("total")]
                print(f"{i}/{len(cases)} {case.id} {mark} "
                      f"{time.perf_counter() - began:.1f}s {row['error'] or row.get('note') or ''}",
                      flush=True)  # fmt: skip
                if failed and i == 1:
                    raise RuntimeError(row["error"])
        manifest["status"] = "complete"
    except BaseException:
        manifest["status"] = "partial"
        raise
    finally:
        if rows:
            write(home / "summary.json", summarize(task, rows, len(cases), opts.set))
        write(home / "manifest.json", manifest)
        runs.engine.clear()
    print("Test", run_id, flush=True)
    return run_id


def steps_of(trace):
    """What happened for one answer, step by step. The exact prompt is already kept as the messages."""
    return [dict(t, detail=str(t["detail"])[:4000]) for t in trace if t["label"] != "Exact prompt"]


def ask_elsewhere(key, rid, techniques=()):
    """The questions as a table, exactly as the lab would ask them, for a model the lab cannot run."""
    cases = task_for(key).cases(rid, True)
    out = io.StringIO()
    table = csv.writer(out)
    table.writerow(["id", "prompt", "answer"])
    for c in cases:
        messages = c.messages(list(techniques))[0]
        talk = messages[0]["content"] if len(messages) == 1 else "\n\n".join(f"[{m['role']}]\n{m['content']}" for m in messages)
        table.writerow([c.id, talk, ""])
    return "\ufeff" + out.getvalue()


def bring(key, rid, name, answers, by="", allow_draft=False, techniques=()):
    """Mark answers that were made outside the lab. They are scored like any other test and labelled as brought in."""
    experiment = store.load(key)
    task, techniques = task_for(key).for_set(rid), list(techniques)
    cases = task.cases(rid, allow_draft)
    if not name.strip():
        raise ValueError("Write which model gave these answers")
    given = {}
    for row in answers:
        row = {str(k).strip().lower(): v for k, v in row.items()}
        ident, said = row.get("id"), row.get("answer") or row.get("output") or ""
        if ident is None:
            raise ValueError("Every row needs an id. The column with the answers is called answer")
        if str(ident) in given:
            raise ValueError(f"{ident} appears twice")
        given[str(ident)] = str(said)
    if unknown := sorted(given.keys() - {c.id for c in cases}):
        raise ValueError(f"This question set has no question {', '.join(unknown[:5])}")
    if not any(a.strip() for a in given.values()):
        raise ValueError("There are no answers in this file")
    run_id, asked = uuid.uuid4().hex, [c.messages(techniques)[0] for c in cases]
    split = rid if experiment.plugin else experiment.resource(rid).split
    rows = []
    for case, messages in zip(cases, asked):
        answer = given.get(case.id, "")
        verdict = grading.settle(case, answer, techniques)
        rows.append(dict(id=case.id, status="complete" if answer.strip() else "failed", prompt=question(case), messages=messages,
                         answer=answer, error=verdict["error"] if answer.strip() else "No answer in the file", metrics={},
                         meta=case.meta, **{k: v for k, v in verdict.items() if k != "error"}))  # fmt: skip
    home = store.folder(key) / "tests" / run_id
    home.mkdir(parents=True)
    write(home / "manifest.json", dict(
        id=run_id, experiment=key, label="", created=datetime.now(UTC).isoformat(), status="complete",
        model=name.strip()[:120], brought=dict(by=by.strip()[:120]), target=None, checkpoint=None, set=rid, split=split,
        set_name=rid if experiment.plugin else experiment.resource(rid).name, techniques=techniques,
        technique_names=[t.name for t in cases[0].select(techniques)], cases=len(cases), draft_keys=sum(c.draft for c in cases),
        limit=None, seed=None, sampling=None, task=experiment.marking(rid).model_dump(), code=commit(), **fingerprints(cases, asked),
    ))  # fmt: skip
    (home / "predictions.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), "utf8")
    write(home / "summary.json", summarize(task, rows, len(cases), rid))
    if split == "test":
        store.lock_plan(key, run_id)
    return load(run_id)


def fingerprints(cases, asked):
    """Two tests are comparable when these are the same."""
    return dict(case_hash=hashlib.sha256(json.dumps([c.id for c in cases]).encode()).hexdigest(),
                prompt_hash=hashlib.sha256(json.dumps(asked, sort_keys=True).encode()).hexdigest())  # fmt: skip


def question(case):
    record = case.record
    return record["prompt"] if isinstance(record, dict) else record.turns[-1]


def places():
    """Every test folder, with the experiment that owns it."""
    out = [(p.parent, None) for p in (runs.RUNS / "benchmarks").glob("*/manifest.json")]
    for key, home in store.folders().items():
        out += [(p.parent, key) for p in (home / "tests").glob("*/manifest.json")]
    return out


def find(run_id):
    if re.fullmatch(r"[a-f0-9]{32}", run_id):
        for home, key in places():
            if home.name == run_id:
                return home, key
    raise KeyError(run_id)


def graded(home, rows):
    """Marks given by a person count over the automatic ones. Both stay on record."""
    file = home / "grades.json"
    grades = json.loads(file.read_bytes()) if file.exists() else {}
    for r in rows:
        if g := grades.get(r["id"]):
            r["automatic"] = (r["score"] or {}).get("total")
            r["score"] = {**(r["score"] or {}), "total": g["ok"]}
            r["grade"] = g
    return rows


def grade(run_id, case, ok, note="", by=""):
    home, key = find(run_id)
    rows = load(run_id, rows=True)["rows"]
    if case not in {r["id"] for r in rows}:
        raise KeyError(case)
    with store.guard:
        file = home / "grades.json"
        grades = json.loads(file.read_bytes()) if file.exists() else {}
        if ok is None:
            grades.pop(case, None)
        else:
            grades[case] = dict(ok=ok, note=note, by=by, at=store.now())
        write(file, grades)
        os.utime(home / "manifest.json")  # Tells the index to read this test again.
    return load(run_id, rows=True)


def load(run_id, rows=False, place=None):
    home, key = place or find(run_id)
    from . import judges

    data = json.loads((home / "manifest.json").read_bytes())
    data["experiment"] = key
    if data["status"] == "running" and not psutil.pid_exists(data.get("pid", -1)):
        data["status"] = "interrupted"
    file = home / "predictions.jsonl"
    found = [json.loads(x) for x in file.read_text("utf8").splitlines() if x.strip()] if file.exists() else []
    if found:
        saved = home / "summary.json"
        total = data.get("cases") or (json.loads(saved.read_bytes())["cases"] if saved.exists() else len(found))
        try:
            task = task_for(key).for_set(data.get("set", "")) if key else None
        except (KeyError, ValueError):
            task = None
        for r in found:
            r["code"] = (r["score"] or {}).get("total")  # What code decided, before any person or judge.
        graded(home, found)
        trusted = judges.apply(home, key, found)
        data["summary"] = summarize(task, found, total, data.get("set", ""))
        if (best := trusted.get("same_meaning")) and (mine := [r for r in found if r.get("scored_by") == "judge"]):
            hits = sum(bool(r["score"]["total"]) for r in mine)
            data["summary"]["judge"] = dict(name=best["name"], marks=len(mine), right=hits, corrected=metrics.corrected(
                hits, len(mine), best["good"], best["bad"]))  # fmt: skip
    if rows:
        data["rows"] = found
    data["name"] = name_of(data)
    return data


def rename(run_id, label):
    """Your own name for a test. What was tested stays visible beside it."""
    home, _ = find(run_id)
    with store.guard:
        data = json.loads((home / "manifest.json").read_bytes())
        if data["status"] == "running" and psutil.pid_exists(data.get("pid", -1)):
            raise ValueError("This test is still running. Give it a name when it is finished")
        write(home / "manifest.json", data | dict(label=label.strip()))
    return load(run_id)


def again(run_id):
    """The settings of a test, to run exactly the same once more."""
    data = load(run_id)
    if data.get("brought"):
        raise ValueError("These answers came from outside the lab, so the lab cannot ask the model again")
    target = data.get("target") or {}
    values = dict(model=data["model"], set=data["set"], techniques=data["techniques"], limit=data["limit"], seed=data["seed"],
                  temperature=(data.get("sampling") or {}).get("temperature", 0), label=data.get("label") or None, stage=data.get("stage"),
                  precision=target.get("precision") or "bf16", adapter=target.get("adapter"), off=",".join(target.get("off") or []) or None,
                  optimizations=target.get("optimizations") or [])  # fmt: skip
    values["allow-draft"] = bool(data.get("draft_keys"))
    return data["experiment"], values


def kept_name(home, stamp):
    """A free name for the summary a re-marking replaces, which must never overwrite another.

    The first version of this named the file by the time down to the second. Two markings inside one
    second then wrote the same name and the earlier kept summary was lost, which is the one thing
    keeping it was for. Found by another session against the Linux check, where the two happen faster
    than a second apart; on Windows they had not. Microseconds make a clash almost impossible and the
    counter makes it impossible.
    """
    base = stamp.replace(":", "-").replace("+00-00", "Z").replace(".", "-")
    for n in range(1, 1000):
        path = home / (f"summary-before-{base}.json" if n == 1 else f"summary-before-{base}-{n}.json")
        if not path.exists():
            return path
    raise ValueError("Too many summaries kept for one test in one moment")


def rescore(run_id, why=""):
    """Mark a test's saved answers again with today's rules, without asking the model again.

    A marking rule can be wrong, and finding that out should not cost what the test cost. On
    2 January 2027 a code fence around an answer was being reported in the same place as "this
    answer could not be read", so the 12B scored nought on twenty questions it had answered
    eighteen of correctly. Re-asking that model would have taken two hours; the answers were
    already on disk. Nothing here touches a model, a prompt or a question.

    What was reported before is kept beside the new summary, and what moved is written into the
    manifest with the reason and the commit, so a changed rule can be audited instead of trusted.
    """
    home, key = find(run_id)
    manifest = json.loads((home / "manifest.json").read_bytes())
    if manifest.get("status") == "running":
        raise ValueError("That test is still running. Let it finish, then mark it again.")
    rid = manifest.get("set") or ""
    task = task_for(key).for_set(rid)
    cases, techniques = {c.id: c for c in task.cases(rid, True)}, manifest.get("techniques") or []
    file = home / "predictions.jsonl"
    rows = [json.loads(x) for x in file.read_text("utf8").splitlines() if x.strip()]
    moved = []
    for row in rows:
        case = cases.get(row["id"])
        if case is None:  # No longer in the set. Its answer is left exactly as it was found.
            continue
        was = (row.get("score") or {}).get("total")
        verdict = grading.settle(case, row["answer"], techniques)
        failed = row["status"] == "failed"
        if failed and verdict["score"] is not None:
            verdict["score"] = {**verdict["score"], "total": False}
        row.update({k: v for k, v in verdict.items() if k != "error"})
        if not failed:
            row["error"] = verdict["error"]
        if was != (now := (row.get("score") or {}).get("total")):
            moved.append(dict(id=row["id"], was=was, now=now))
    stamp = datetime.now(UTC).isoformat()
    if (old := home / "summary.json").exists():
        write(kept_name(home, stamp), json.loads(old.read_bytes()))
    file.write_text("".join(json.dumps(r) + "\n" for r in rows), "utf8")
    write(home / "summary.json", summarize(task, rows, manifest.get("cases") or len(rows), rid))
    manifest["remarked"] = [*(manifest.get("remarked") or []),
                            dict(at=stamp, why=why.strip() or "not stated", moved=moved, code=commit())]  # fmt: skip
    write(home / "manifest.json", manifest)
    return dict(id=run_id, answers=len(rows), moved=moved,
                summary=json.loads((home / "summary.json").read_bytes()))  # fmt: skip


def look_at(key, rid, count=5):
    """The first questions of a set with their right answers, so that a person knows what will be asked. Not for a final test."""
    experiment = store.load(key)
    task, mark = task_for(key).for_set(rid), experiment.marking(rid)
    split = rid if experiment.plugin else experiment.resource(rid).split
    cases = task.cases(rid, True)
    shown = [] if split == "test" else cases[:count]
    return dict(id=rid, split=split, count=len(cases), draft=any(c.draft for c in cases), scoring=None if experiment.plugin else mark.scoring,
                labels=mark.labels, instructions=mark.instructions, hidden=split == "test",
                questions=[dict(id=c.id, prompt=question(c), expected=expected(c.judge("", []))) for c in shown])  # fmt: skip


def listing(experiment=None, everywhere=False):
    found = places()
    if not everywhere:
        found = [x for x in found if x[1] == experiment]
    items = [load(home.name, place=(home, key)) for home, key in found]
    return sorted(items, key=lambda r: r["created"], reverse=True)


def name_of(r):
    t = r.get("target") or {}
    off = t.get("off") or []
    parts = [CONTROLS.get(r["model"], r["model"]), t.get("precision"), t.get("adapter"),
             *(t.get("optimizations") or []), f"{len(off)} parts off" if off else None]  # fmt: skip
    title = " + ".join(p for p in parts if p) + (" (answers brought in)" if r.get("brought") else "")
    return f"{r['label']} ({title})" if r["label"] else title


def compare(ids):
    """Join runs by case. The first run is the reference for losses, fixes and retention."""
    found = [load(i, rows=True) for i in ids]
    if len(found) < 2:
        raise ValueError("Choose at least two tests")
    first = found[0]
    warnings = []
    for key, text in (("set", "question sets"), ("case_hash", "cases"),
                      ("prompt_hash", "prompts or capabilities"), ("limit", "answer limits")):  # fmt: skip
        if len({r[key] for r in found if r[key] is not None}) > 1:
            warnings.append(f"These tests used different {text}.")
    if any(r["status"] != "complete" for r in found):
        warnings.append("At least one test did not finish.")
    if any(r["draft_keys"] for r in found):
        warnings.append("Some expected answers have not been checked by a person.")

    def verdicts(r):
        """Right or wrong per question. Ungraded answers are left out, not counted as wrong."""
        return {x["id"]: bool(x["score"]["total"]) for x in r.get("rows", [])
                if (x["score"] or {}).get("total") is not None}  # fmt: skip

    base, out = verdicts(first), []
    for r in found:
        mine = verdicts(r)
        shared = base.keys() & mine.keys()
        won = [k for k in shared if base[k]]
        kept = [k for k in won if mine[k]]
        out.append(dict(
            id=r["id"], name=name_of(r), techniques=r["techniques"], summary=r.get("summary"),
            bytes=(r.get("checkpoint") or {}).get("bytes"), load_ms=r.get("load_ms"),
            lost=sorted(set(won) - set(kept)),
            fixed=sorted(k for k in shared if mine[k] and not base[k]),
            retention=dict(hits=len(kept), total=len(won)), experiment=r["experiment"],
            chance=round(metrics.mcnemar(len(won) - len(kept), sum(mine[k] and not base[k] for k in shared)), 4),
            shared=len(shared), model=r["model"], names=r.get("technique_names"),
        ))  # fmt: skip
    rows = [{x["id"]: x for x in r.get("rows", [])} for r in found]
    cases = []
    for c in dict.fromkeys(k for r in rows for k in r):
        held = next(r[c] for r in rows if c in r)
        cases.append(dict(
            id=c, prompt=held.get("prompt") or "", expected=expected(held),
            results=[verdicts(r).get(c) for r in found],
            answers=[r[c]["answer"] if c in r else None for r in rows],
        ))  # fmt: skip
    return dict(created=datetime.now(UTC).isoformat(), set=first["set"], warnings=warnings,
                topics=topics(found), runs=out, cases=cases)  # fmt: skip


def topics(found):
    """Right answers per topic for each test, the largest topics first."""
    held = [(r.get("summary") or {}).get("groups") or {} for r in found]
    size = {name: max(h[name]["total"] for h in held if name in h) for h in held for name in h}
    return [dict(name=n, rates=[h.get(n) for h in held]) for n in sorted(size, key=lambda n: (-size[n], n))]


# --- Tables for a spreadsheet, a notebook or a database


def as_csv(head, rows):
    from .quality import safe  # A cell must never run as a formula.

    out = io.StringIO()
    table = csv.writer(out, lineterminator="\n")
    table.writerow(head)
    table.writerows([safe(x) if isinstance(x, str) else "" if x is None else x for x in row] for row in rows)
    return "\ufeff" + out.getvalue()


def results_table(experiment=None):
    """One row per test, with every measure and its likely range."""
    from . import measures

    tests = [load(r["id"], rows=True) for r in listing(experiment, everywhere=not experiment)]
    found = [measures.values(t) for t in tests]
    names = sorted({n for f in found for n in f})
    head = ["test", "name", "experiment", "created", "status", "model", "precision", "adapter", "optimizations", "techniques",
            "question_set", "questions", "draft_answers", "brought_in"]  # fmt: skip
    head += [x for n in names for x in ((n, f"{n}_low", f"{n}_high") if any("range" in f.get(n, {}) for f in found) else (n,))]
    rows = []
    for t, f in zip(tests, found):
        target = t.get("target") or {}
        row = [t["id"], t["name"], t["experiment"], t["created"], t["status"], t["model"], target.get("precision"),
               target.get("adapter"), " ".join(target.get("optimizations") or []), " ".join(t["techniques"]), t["set"],
               t.get("cases"), t.get("draft_keys"), bool(t.get("brought"))]  # fmt: skip
        for name in head[len(row):]:
            stem, _, edge = name.rpartition("_")
            if name in names:
                row.append(f.get(name, {}).get("value"))
            else:
                row.append((f.get(stem, {}).get("range") or [None, None])[edge == "high"])
        rows.append(row)
    return as_csv(head, rows)


def answers_table(run_id):
    """One row per question of one test."""
    test = load(run_id, rows=True)
    head = ["id", "topic", "question", "right_answer", "answer", "result", "marked_by", "why", "tokens", "ms"]
    return as_csv(head, [(
        r["id"], (r.get("meta") or {}).get("group"), r.get("prompt"), expected(r), r.get("answer"),
        {True: "right", False: "wrong"}.get((r["score"] or {}).get("total"), "not marked"),
        (r.get("grade") or {}).get("by") if r.get("grade") else r.get("scored_by") or "code", r.get("why"),
        r["metrics"].get("output_tokens"), r["metrics"].get("latency_ms"),
    ) for r in test["rows"]])  # fmt: skip


def answers_text(test, wrong=False):
    """The same to read in a terminal, with the reason for every mark."""
    rows = [r for r in test["rows"] if not wrong or (r["score"] or {}).get("total") is False]
    lines = [f"{test['name']}: {len(rows)} of {len(test['rows'])} answers"]
    for r in rows:
        mark = {True: "RIGHT", False: "WRONG"}.get((r["score"] or {}).get("total"), "NOT MARKED")
        topic = (r.get("meta") or {}).get("group")
        lines += ["", f"--- {r['id']} {mark}" + (f" ({topic})" if topic else ""), f"Question: {short(r.get('prompt'), 1500)}",
                  f"Right:    {short(expected(r), 400)}", f"Said:     {short(r.get('answer'), 1500)}"]  # fmt: skip
        why = [r.get("why"), r.get("error"), r["metrics"].get("truncated") and "It was cut off",
               *(f"Check failed: {c['name']}" for c in r.get("checks") or [] if not c["ok"])]  # fmt: skip
        if any(why):
            lines.append("Why:      " + ". ".join(w for w in why if w))
    return "\n".join(lines)


def expected(row):
    value = row.get("expected")
    return None if value is None else resources.as_text(value)


def percent(x):
    return "n/a" if x is None or x["rate"] is None else f"{x['rate']:.1%} ({x['hits']}/{x['total']})"


def short(text, size=600):
    one = re.sub(r"\s+", " ", text or "").strip()
    return one if len(one) <= size else one[:size] + "…"


def markdown(c):
    from . import verdicts  # It reads tests through this module.

    """A plain report to read, copy or print."""
    names = [r["name"] for r in c["runs"]]
    lines = [f"# Model comparison: {c['set']}", "", f"Created {c['created'][:19]} UTC", ""]
    lines += [f"> {w}" for w in c["warnings"]] + [""] * bool(c["warnings"])
    lines += ["| Measure | " + " | ".join(names) + " |", "|---" * (len(names) + 1) + "|"]

    def row(label, get):
        cells = []
        for r in c["runs"]:
            try:
                cells.append(str(get(r)))
            except (KeyError, TypeError):
                cells.append("n/a")
        lines.append(f"| {label} | " + " | ".join(cells) + " |")

    row("Capabilities", lambda r: ", ".join(r["techniques"]) or "none")
    row("Fully correct", lambda r: f"{r['summary']['accuracy']:.1%} "
        f"({r['summary']['correct']}/{r['summary']['graded']})")  # fmt: skip
    row("Likely range (95%)", lambda r: "{:.0%} to {:.0%}".format(*r["summary"]["range"]))
    for key, label in (("macro_precision", "Precision"), ("macro_recall", "Recall"), ("macro_f1", "F1")):
        if any((r["summary"] or {}).get("classes") for r in c["runs"]):
            row(label, lambda r, key=key: f"{r['summary']['classes'][key]:.1%}")
    for key, label in (("content", "Correct, ignoring format"), ("valid", "Valid format"), ("interpretation", "Request understood"),
                       ("decision", "Decision and reason"), ("evidence", "Evidence"),
                       ("eligible_precision", "Eligible precision"),
                       ("eligible_recall", "Eligible recall"),
                       ("assisted_decision", "Decision with symbolic executor"),
                       ("wrong_blocked", "Wrong answers caught"),
                       ("correct_blocked", "Correct answers blocked"),
                       ("pairs_change", "Pairs that should change"),
                       ("pairs_stable", "Pairs that should stay")):  # fmt: skip
        if any(key in ((r["summary"] or {}).get("quality") or {}) for r in c["runs"]):
            row(label, lambda r, key=key: percent(r["summary"]["quality"][key]))
    row("Kept from first test", lambda r: f"{r['retention']['hits']}/{r['retention']['total']}")
    row("Model size", lambda r: f"{r['bytes'] / 1e9:.2f} GB")
    row("Peak GPU memory", lambda r: f"{r['summary']['performance']['peak_gpu_mb']:,} MiB")
    row("Tokens per second", lambda r: r["summary"]["performance"]["tokens_s_median"])
    row("Loading time", lambda r: f"{r['load_ms'] / 1000:.1f} s")
    row("Median response", lambda r: f"{r['summary']['performance']['latency_ms_median']:,} ms")
    if len(c["topics"]) > 1:
        lines += ["", "## By topic", "", "| Topic | " + " | ".join(names) + " |", "|---" * (len(names) + 1) + "|"]
        for t in c["topics"]:
            lines.append(f"| {t['name']} | " + " | ".join(percent(r) if r else "n/a" for r in t["rates"]) + " |")
    lines += ["", "## Changes against the first test", ""]
    for r in c["runs"][1:]:
        luck = "under 1%" if r["chance"] < .01 else f"{r['chance']:.0%}"
        lines += [f"- **{r['name']}** lost: {', '.join(r['lost']) or 'none'}. "
                  f"Fixed: {', '.join(r['fixed']) or 'none'}. "
                  f"Chance of a difference this uneven between equal models: {luck}."]  # fmt: skip
    judged = [(r["name"], verdicts.verdict(c["runs"][0]["id"], r["id"])) for r in c["runs"][1:]]
    if any(v["targets"] for _, v in judged):
        lines += ["", "## Did it work?", "", "Targets come from the library card of each method.", ""]
        for name, v in judged:
            lines += [f"- **{name}**, {v['name'] or 'no single method'}: {v['text']}.",
                      *(f"  - {t['state']}: {verdicts.sentence(t)}" for t in v["targets"]), *(f"  - Note: {n}" for n in v["notes"])]  # fmt: skip
    lines += ["", "## Answers side by side", ""]
    for case in c["cases"]:
        lines += [f"### {case['id']}", "", *(f"> {x}" for x in case["prompt"].splitlines()), "",
                  f"- **Right answer:** {short(case['expected']) or 'graded by a person'}"]  # fmt: skip
        for n, answer, ok in zip(names, case["answers"], case["results"]):
            verdict = {True: "right", False: "wrong", None: "not graded"}[ok]
            lines.append(f"- **{n}** ({verdict}): {short(answer) or 'no answer'}")
        lines.append("")
    return "\n".join(lines) + "\n"


def parser():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = p.add_subparsers(dest="action", required=True)
    r = sub.add_parser("run")
    r.add_argument("--experiment", required=True)
    r.add_argument("--model", required=True, help="model id, or a control: rules, keywords")
    r.add_argument("--precision", default="bf16", choices=["bf16", "nf4", "int8", "gguf"])
    r.add_argument("--adapter")
    r.add_argument("--set", required=True, help="id of a question set in the experiment")
    r.add_argument("--off", default="", help="parts to skip, such as layer:12,mlp:3")
    r.add_argument("--temperature", type=float, default=0)
    r.add_argument("--techniques", default="")
    r.add_argument("--optimizations", default="")
    r.add_argument("--limit", type=int, default=384)
    r.add_argument("--seed", type=int, default=42)
    r.add_argument("--label", default="")
    r.add_argument("--stage", help="the stage of the experiment that this test belongs to")
    r.add_argument("--allow-draft", action="store_true")
    a = sub.add_parser("answers", help="the answers of one test, to read or as CSV")
    a.add_argument("id")
    a.add_argument("--wrong", action="store_true", help="only the wrong ones")
    a.add_argument("--csv", action="store_true")
    c = sub.add_parser("compare")
    c.add_argument("ids", nargs="+")
    s = sub.add_parser("rescore", help="mark a test's saved answers again, without asking the model")
    s.add_argument("id")
    s.add_argument("--why", default="", help="why the marking changed. It is written into the test.")
    return p


if __name__ == "__main__":
    args = parser().parse_args()
    try:
        if args.action == "run":
            run(args)
        elif args.action == "answers" and args.csv:
            print(answers_table(args.id).lstrip("\ufeff"), end="")
        elif args.action == "answers":
            print(answers_text(load(args.id, rows=True), args.wrong))
        elif args.action == "rescore":
            done = rescore(args.id, args.why)
            s = done["summary"]
            print(f"{done['answers']} answers marked again. Right {s['correct']} of {s['graded']}.")
            for m in done["moved"]:
                says = {True: "right", False: "wrong", None: "not graded"}
                print(f"  {m['id']}: {says[m['was']]} -> {says[m['now']]}")
            if not done["moved"]:
                print("  Nothing moved.")
        else:
            print(markdown(compare(args.ids)))
    except (ValueError, KeyError, RuntimeError) as e:
        raise SystemExit(f"Stopped: {e}") from e
