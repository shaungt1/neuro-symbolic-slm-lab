"""Validate, inspect, stage signed data, and check actual teacher artifacts."""

import sys, math, argparse
from pathlib import Path
from pipeline import *


def validate_pack(src, b):
    m = json.loads((b / "manifest.json").read_text())
    for folder, files in [(b, m["files"]), (src, m["source"]), (Path("."), m["code"])]:
        for f, h in files.items():
            check(
                sha((folder / f).read_bytes()) == h,
                "Modified artifact: " + str(folder / f),
            )
    for f, key in [("ontology.json", "ontology"), ("prompt.txt", "prompt")]:
        check(sha(Path(f).read_bytes()) == m[key], "Changed " + f)
    db = sqlite3.connect(
        (b / "mentor.sqlite").resolve().as_uri() + "?mode=ro", uri=True
    )
    db.row_factory = sqlite3.Row
    check(db.execute("pragma integrity_check").fetchone()[0] == "ok", "Bad database")
    check(not list(db.execute("pragma foreign_key_check")), "Broken reference")
    req = unique(getlines(src / "requests.jsonl"), "id")
    intent = unique(getlines(src / "intent.jsonl"), "id")
    allrows = {}
    for s, total in SPLITS.items():
        rows = getlines(b / "runner" / (s + ".jsonl"))
        check(len(rows) == total, "Wrong count")
        for row in rows:
            i = row["id"]
            r = req[i]
            check(
                r["split"] == s and i not in allrows and row["approved"] is False,
                "Invalid row " + i,
            )
            path = (
                b / "graphs" / r["org"] / "association.graphml"
                if s == "demo"
                else b / "graphs" / "snapshots" / s / (i + ".graphml")
            )
            g = nx.read_graphml(path)
            validate(g)
            same(g, graph(db, r["org"], r["snapshot"]))
            check(scope(g, r) == row["input"], "Context drift " + i)
            check(
                gold(db, r, {k: v for k, v in intent[i].items() if k != "id"})
                == (row["gold"], row["alternatives"]),
                "Answer drift " + i,
            )
            validate_row(row)
            allrows[i] = row
    for q in getlines(b / "checks/verifier.jsonl"):
        check(
            verify_reply(allrows[q["id"]], q["response"]) == q["expected"],
            "Bad negative test",
        )
    db.close()
    print(
        "PASS: source hashes, SQLite, graph scopes, answers and replay tests for",
        len(allrows),
        "cases",
    )
    return allrows


def release(allrows, review, out, include_test):
    byid = unique(table(review), "id")
    check(set(byid) == set(allrows), "Review coverage")
    splits = ["demo", "train", "development", "calibration"] + (
        ["test"] if include_test else []
    )
    final = {s: [] for s in splits}
    for i, row in allrows.items():
        q = byid[i]
        s = q["split"]
        check(q["row_hash"] == digest(row), "Changed row " + i)
        if s not in splits:
            continue
        if s != "demo":
            for k in [
                "reader",
                "checker",
                "mode",
                "industry",
                "market",
                "decision",
                "reason",
                "ask_for",
            ]:
                check(q[k].strip(), "Missing " + k + " " + i)
            check(
                q["reader"].strip().casefold() != q["checker"].strip().casefold()
                and q["verdict"] == "approve",
                "Needs independent approval: " + i,
            )
            answer = {
                k: (None if q[k] == "null" else q[k])
                for k in ("decision", "reason", "ask_for")
            }
            answer["criteria"] = {
                k: (None if q[k] == "null" else q[k])
                for k in ("mode", "industry", "market")
            }
            answer["evidence"] = q["evidence"].split("|") if q["evidence"] else []
            status = verify_reply(row, json.dumps(answer))
            check(status == "pass", "Resolve " + status + " for " + i)
        final[s].append(dict(row, approved=s != "demo"))
    out.mkdir(parents=True, exist_ok=False)
    for s, rows in final.items():
        check(len(rows) == SPLITS[s], "Wrong split")
        jlines(out / (s + ".jsonl"), rows)
    save(
        out / "release.json",
        dict(
            review_sha256=sha(review.read_bytes()),
            files={f.name: sha(f.read_bytes()) for f in out.glob("*.jsonl")},
            prompt_sha256=sha(Path("prompt.txt").read_bytes()),
        ),
    )
    print("Staged in", out)


def teacher(train, teacherfile):
    rows = getlines(train)
    d = json.loads(teacherfile.read_text())
    check(all(x["approved"] is True for x in rows), "Unapproved train set")
    for x in rows:
        x["gold"] = Prediction.model_validate(x["gold"]).model_dump()
    # Order-sensitive digest, exactly as used by the Gemma lab.py runner.
    check(
        d["rows"]
        == sha(json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode()),
        "Teacher training rows mismatch",
    )
    check(
        d["order"] == ["eligible", "ineligible", "clarify", "insufficient"]
        and d["temperature"] == 2,
        "Teacher settings",
    )
    check(set(d["records"]) == {x["id"] for x in rows}, "Teacher IDs")
    n = 0
    for r in rows:
        v = d["records"][r["id"]]
        p = v["prob"]
        check(
            len(p) == 4
            and all(math.isfinite(z) and 0 <= z <= 1 for z in p)
            and abs(sum(p) - 1) < 1e-5,
            "Invalid probabilities",
        )
        check(
            v["use"] is (d["order"][p.index(max(p))] == r["gold"]["decision"]),
            "Teacher selection inconsistent",
        )
        n += int(v["use"])
    print("Usable teacher rows", n, "of", len(rows))
    check(n > 0, "No valid teacher signal")


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("action", choices=["check", "show", "release", "teacher"])
    cli.add_argument("--build", type=Path, default=Path("build"))
    cli.add_argument("--source", type=Path, default=Path("source"))
    cli.add_argument("--case", default="demo-03")
    cli.add_argument("--review", type=Path)
    cli.add_argument("--output", type=Path)
    cli.add_argument("--include-test", action="store_true")
    cli.add_argument("--train", type=Path)
    cli.add_argument("--teacher", type=Path)
    a = cli.parse_args()
    if a.action == "teacher":
        teacher(a.train, a.teacher)
    else:
        rows = validate_pack(a.source, a.build)
        if a.action == "show":
            print(json.dumps(rows[a.case], indent=2))
        if a.action == "release":
            index = unique(table(a.review), "id")
            for split in SPLITS:
                for r in getlines(a.build / "runner" / (split + ".jsonl")):
                    check(index[r["id"]]["split"] == split, "Review split changed")
            release(rows, a.review, a.output, a.include_test)
