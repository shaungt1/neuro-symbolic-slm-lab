"""Repeatable scoring. Every answer is saved as it arrives, so a crash keeps what finished.

python -m lab.benchmark run --model e2b --set mentor:demo --techniques rules --allow-draft
python -m lab.benchmark compare RUN_ID RUN_ID
"""

import argparse
import hashlib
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

from . import runs
from .download import ROOT
from .models import Selection, resolve
from .usecases import get
from .usecases.mentor import keyword_criteria, reference

CONTROLS = ("rules", "keywords")


def folder():
    return runs.RUNS / "benchmarks"


def control(name, case):
    """Ordinary software, for comparison: perfect criteria, or a keyword parser, then rules."""
    fields = case.key.expected.criteria if name == "rules" else keyword_criteria(case.record.turns)
    return reference(case.tables, case.org, case.member, fields)[0].model_dump_json()


def commit():
    def git(*args):
        out = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
        return out.stdout.strip()

    return dict(commit=git("rev-parse", "HEAD"), dirty=bool(git("status", "--porcelain")))


def write(path, data):
    path.write_text(json.dumps(data, indent=2, default=str), encoding="utf8")


def percentile(values, share):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, round(share * (len(ordered) - 1)))]


def summarize(usecase, rows, scheduled):
    scored = [r for r in rows if r["score"] and r["score"]["total"] is not None]
    hits = sum(r["score"]["total"] for r in scored)
    out = dict(cases=scheduled, answered=len(rows), correct=hits,
               accuracy=round(hits / scheduled, 4) if scheduled else None,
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
            output_tokens=sum(m["output_tokens"] for m in timed),
        )
    out["quality"] = usecase.summarize(rows)
    return out


def run(opts):
    usecase_id, split = opts.set.split(":", 1)
    usecase, names = get(usecase_id), [t for t in opts.techniques.split(",") if t]
    tuned = [o for o in opts.optimizations.split(",") if o]
    cases = usecase.cases(split, opts.allow_draft)
    is_control = opts.model in CONTROLS
    if is_control and usecase_id != "mentor":
        raise ValueError("Software controls exist for the mentor use case only")
    target = checkpoint = None
    if not is_control:
        target = Selection(model=opts.model, precision=opts.precision,
                           adapter=opts.adapter, optimizations=tuned)  # fmt: skip
        checkpoint = resolve(target)
    run_id = uuid.uuid4().hex
    home = folder() / run_id
    home.mkdir(parents=True)
    drafts = sum(getattr(c.key, "review_status", None) == "draft" for c in cases)
    questions = json.dumps([c.messages(names)[0] for c in cases], sort_keys=True)
    manifest = dict(
        id=run_id, pid=os.getpid(), label=opts.label or "", created=datetime.now(UTC).isoformat(),
        status="running", model=opts.model, target=target and target.model_dump(),
        checkpoint=checkpoint, set=opts.set, techniques=names, draft_keys=drafts,
        limit=opts.limit, seed=opts.seed, code=commit(),
        case_hash=hashlib.sha256(json.dumps([c.id for c in cases]).encode()).hexdigest(),
        prompt_hash=hashlib.sha256(questions.encode()).hexdigest(),
        lock_hash=hashlib.sha256((ROOT / "uv.lock").read_bytes()).hexdigest(),
    )  # fmt: skip
    write(home / "manifest.json", manifest)
    rows, stop = [], threading.Event()
    try:
        if target:
            began = time.perf_counter()
            runs.engine.prepare(target)
            manifest["load_ms"] = round((time.perf_counter() - began) * 1000)
            # One short unscored answer, so first-use setup does not count as response time.
            runs.engine.generate(target, cases[0].messages(names)[0], 4, opts.seed, 0, stop,
                                 lambda text: None)  # fmt: skip
        with (home / "predictions.jsonl").open("w", encoding="utf8") as out:
            for i, case in enumerate(cases, 1):
                began = time.perf_counter()
                if is_control:
                    result = dict(status="complete", answer=control(opts.model, case),
                                  metrics={}, trace=[])  # fmt: skip
                else:
                    messages, facts = case.messages(names)
                    request = runs.Request(prompt="benchmark", targets=[target],
                                           limit=opts.limit, seed=opts.seed, techniques=names)  # fmt: skip
                    result = runs.run_one(request, run_id, i, target, None, facts, messages,
                                          stop, lambda e: None, case, save=False)  # fmt: skip
                    manifest.setdefault("environment", result.get("environment"))
                    manifest.setdefault("placement", result.get("placement"))
                verdict = case.judge(result["answer"], names)
                failed = result["status"] == "failed"
                row = dict(id=case.id, status=result["status"], answer=result["answer"],
                           error=result["trace"][-1]["detail"] if failed else verdict["error"],
                           metrics=result["metrics"], meta=case.meta,
                           **{k: v for k, v in verdict.items() if k != "error"})  # fmt: skip
                rows.append(row)
                out.write(json.dumps(row) + "\n")
                out.flush()
                mark = {True: "pass", False: "FAIL", None: "unscored"}[
                    (row["score"] or {}).get("total")
                ]
                print(f"{i}/{len(cases)} {case.id} {mark} "
                      f"{time.perf_counter() - began:.1f}s {row['error'] or ''}", flush=True)  # fmt: skip
                if failed and i == 1:
                    raise RuntimeError(row["error"])
        manifest["status"] = "complete"
    except BaseException:
        manifest["status"] = "partial"
        raise
    finally:
        if rows:
            write(home / "summary.json", summarize(usecase, rows, len(cases)))
        write(home / "manifest.json", manifest)
        runs.engine.clear()
    print("Benchmark", run_id, flush=True)
    return run_id


def load(run_id, rows=False):
    if not re.fullmatch(r"[a-f0-9]{32}", run_id) or not (folder() / run_id).is_dir():
        raise KeyError(run_id)
    home = folder() / run_id
    data = json.loads((home / "manifest.json").read_bytes())
    if data["status"] == "running" and not psutil.pid_exists(data.get("pid", -1)):
        data["status"] = "interrupted"
    if (home / "summary.json").exists():
        data["summary"] = json.loads((home / "summary.json").read_bytes())
    if rows and (home / "predictions.jsonl").exists():
        lines = (home / "predictions.jsonl").read_text("utf8").splitlines()
        data["rows"] = [json.loads(x) for x in lines]
    return data


def listing():
    if not folder().is_dir():
        return []
    items = [load(p.parent.name) for p in folder().glob("*/manifest.json")]
    return sorted(items, key=lambda r: r["created"], reverse=True)


def name_of(r):
    t = r.get("target") or {}
    parts = [r["model"], t.get("precision"), t.get("adapter"), *(t.get("optimizations") or [])]
    title = " + ".join(p for p in parts if p)
    return f"{r['label']} ({title})" if r["label"] else title


def compare(ids):
    """Join runs by case. The first run is the reference for losses, fixes and retention."""
    found = [load(i, rows=True) for i in ids]
    if len(found) < 2:
        raise ValueError("Choose at least two benchmarks")
    first = found[0]
    warnings = []
    for key, text in (("set", "question sets"), ("case_hash", "cases"),
                      ("prompt_hash", "prompts or techniques"), ("limit", "answer limits")):  # fmt: skip
        if len({r[key] for r in found}) > 1:
            warnings.append(f"These runs used different {text}.")
    if any(r["status"] != "complete" for r in found):
        warnings.append("At least one run did not finish.")
    if any(r["draft_keys"] for r in found):
        warnings.append("Some expected answers have not been reviewed by a person.")

    def verdicts(r):
        return {x["id"]: bool(x["score"] and x["score"]["total"]) for x in r.get("rows", [])}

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
            retention=dict(hits=len(kept), total=len(won)),
        ))  # fmt: skip
    ids_seen = sorted({k for r in found for k in verdicts(r)})
    cases = [dict(id=c, results=[verdicts(r).get(c) for r in found]) for c in ids_seen]
    return dict(created=datetime.now(UTC).isoformat(), set=first["set"], warnings=warnings,
                runs=out, cases=cases)  # fmt: skip


def percent(x):
    return "n/a" if x is None or x["rate"] is None else f"{x['rate']:.1%} ({x['hits']}/{x['total']})"


def markdown(c):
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

    row("Techniques", lambda r: ", ".join(r["techniques"]) or "none")
    row("Fully correct", lambda r: f"{r['summary']['accuracy']:.1%} "
        f"({r['summary']['correct']}/{r['summary']['cases']})")  # fmt: skip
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
    row("Kept from first run", lambda r: f"{r['retention']['hits']}/{r['retention']['total']}")
    row("Model size", lambda r: f"{r['bytes'] / 1e9:.2f} GB")
    row("Peak GPU memory", lambda r: f"{r['summary']['performance']['peak_gpu_mb']:,} MiB")
    row("Tokens per second", lambda r: r["summary"]["performance"]["tokens_s_median"])
    row("Loading time", lambda r: f"{r['load_ms'] / 1000:.1f} s")
    row("Median response", lambda r: f"{r['summary']['performance']['latency_ms_median']:,} ms")
    lines += ["", "## Changes against the first run", ""]
    for r in c["runs"][1:]:
        lines += [f"- **{r['name']}** lost: {', '.join(r['lost']) or 'none'}. "
                  f"Fixed: {', '.join(r['fixed']) or 'none'}."]  # fmt: skip
    return "\n".join(lines) + "\n"


def parser():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = p.add_subparsers(dest="action", required=True)
    r = sub.add_parser("run")
    r.add_argument("--model", required=True, help="model id, or a control: rules, keywords")
    r.add_argument("--precision", default="bf16", choices=["bf16", "nf4", "int8", "gguf"])
    r.add_argument("--adapter")
    r.add_argument("--set", default="mentor:demo", help="usecase:split")
    r.add_argument("--techniques", default="")
    r.add_argument("--optimizations", default="")
    r.add_argument("--limit", type=int, default=384)
    r.add_argument("--seed", type=int, default=42)
    r.add_argument("--label", default="")
    r.add_argument("--allow-draft", action="store_true")
    c = sub.add_parser("compare")
    c.add_argument("ids", nargs="+")
    return p


if __name__ == "__main__":
    args = parser().parse_args()
    try:
        if args.action == "run":
            run(args)
        else:
            print(markdown(compare(args.ids)))
    except (ValueError, KeyError, RuntimeError) as e:
        raise SystemExit(f"Stopped: {e}") from e
