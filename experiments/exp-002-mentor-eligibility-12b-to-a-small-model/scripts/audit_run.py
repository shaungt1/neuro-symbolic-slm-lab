"""Join a real lab.py eval directory to source families without rewriting predictions."""

from pathlib import Path
from collections import Counter
import argparse, json, statistics
from pipeline import check, verify_reply, getlines, unique, save, csvout, digest, sha


def review(b, run, out, release):
    state = json.loads((run / "status.json").read_text())
    check(state["status"] == "complete", "Incomplete experiment")
    report = json.loads((run / "report.json").read_text())
    m = json.loads((run / "manifest.json").read_text())
    check(
        m["prompt"] == report["prompt"] == digest(Path("prompt.txt").read_text()),
        "Prompt drift",
    )
    split = report["split"]
    labels = getlines(b / "runner" / (split + ".jsonl"))
    if split != "demo":
        check(release is not None, "Provide --release for scored splits")
        actual = getlines(release / (split + ".jsonl"))
        check(
            all(r["approved"] is True for r in actual)
            and [dict(r, approved=False) for r in actual] == labels,
            "Release does not match source",
        )
        labels = actual

    def kit_digest(rows):
        return sha(json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode())

    acceptable = {kit_digest(labels)}
    if split == "demo":
        original = getlines(Path("seed/demo.jsonl"))
        check(
            [{k: r[k] for k in ref} for r, ref in zip(labels, original, strict=True)]
            == original,
            "Original demo facts differ",
        )
        acceptable.add(kit_digest(original))
    check(report["dataset"] in acceptable, "Release mismatch")
    idx = unique(labels, "id")
    preds = getlines(run / "predictions.jsonl")
    check(
        preds == report["results"] and idx.keys() == unique(preds, "id").keys(),
        "Unmatched results",
    )
    rows = []
    groups = {}
    pairs = {}
    for pred in preds:
        r = idx[pred["id"]]
        kind = verify_reply(r, pred["text"])
        if kind == "pass" and not pred["valid"]:
            kind = "invalid_or_truncated"
        check(pred["pass"] == (kind == "pass"), "Scorer disagreement")
        check(pred["truth"] == r["gold"]["decision"], "Wrong truth")
        rows.append(
            dict(
                id=r["id"],
                group=r["group"],
                pair=r["pair"],
                expected=pred["truth"],
                observed=pred["pred"],
                first_error=kind,
                passed=pred["pass"],
                seconds=pred["seconds"],
                input_tokens=pred["n_input"],
                generated_ids=len(pred["tokens"]),
            )
        )
        pairs.setdefault(r["pair"], []).append(pred["pass"])
        groups.setdefault(r["group"], Counter())[kind] += 1
    overall = sum(r["passed"] for r in rows)
    tp = sum(r["expected"] == r["observed"] == "eligible" for r in rows)
    na = sum(r["observed"] == "eligible" for r in rows)
    ne = sum(r["expected"] == "eligible" for r in rows)
    ratio = lambda a, b: a / b if b else None
    summary = dict(
        run=str(run),
        split=split,
        dataset=report["dataset"],
        prompt=m["prompt"],
        n=len(rows),
        accuracy=overall / len(rows),
        precision=ratio(tp, na),
        recall=ratio(tp, ne),
        pair_accuracy=sum(len(v) == 2 and all(v) for v in pairs.values()) / len(pairs),
        median_s=statistics.median(r["seconds"] for r in rows),
        by_group=groups,
    )
    for k in ("accuracy", "precision", "recall", "pair_accuracy"):
        check(summary[k] == report["metrics"][k], k + " drift")
    out.mkdir(parents=True, exist_ok=False)
    csvout(out / "by_case.csv", rows)
    save(out / "summary.json", summary)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("build", type=Path)
    p.add_argument("run", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--release", type=Path)
    args = p.parse_args()
    review(args.build, args.run, args.out, args.release)
