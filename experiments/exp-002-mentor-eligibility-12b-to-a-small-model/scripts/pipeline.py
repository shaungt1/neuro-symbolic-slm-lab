"""Build immutable, scoped data from facts and independently supplied interpretations."""

from pathlib import Path
from collections import Counter, defaultdict
import argparse, sqlite3, hashlib, json, re, copy, sys
import networkx as nx
from synthesize import table, csvout, jlines, getlines
from contract import Prediction, Criteria
from typing import Literal
from pydantic import BaseModel, ConfigDict

VOC = json.loads(Path("ontology.json").read_text())
SPLITS = {"demo": 4, "train": 100, "development": 20, "calibration": 20, "test": 100}


def check(v, msg):
    if not v:
        raise ValueError(msg)


def sha(x):
    return hashlib.sha256(x).hexdigest()


def digest(x):
    return sha(
        json.dumps(
            x, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        ).encode()
    )


def save(p, obj):
    p.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def valid(s):
    return re.fullmatch(r"[a-z0-9][a-z0-9_-]*", s)


def unique(items, key):
    d = {r[key]: r for r in items}
    check(len(d) == len(items), "Duplicate " + key)
    return d


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    id: str
    split: Literal["demo", "train", "development", "calibration", "test"]
    pair: str
    family: str
    group: Literal["demo", "context", "links", "policy", "uncertainty", "stability"]
    change: str
    org: str
    snapshot: str
    member: str
    reverse_events: bool
    turns: list[str]


def database(src, path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript(Path("schema.sql").read_text())
    for t in ["associations", "policies", "members", "companies", "expansions"]:
        rows = table(src / (t + ".csv"))
        cols = [r[1] for r in db.execute("pragma table_info(" + t + ")")]
        for r in rows:
            check(
                set(r) == set(cols)
                and all(isinstance(x, str) and x.strip() for x in r.values()),
                "Invalid row " + str(r),
            )
            for k in set(cols) & {
                "org",
                "snapshot",
                "member",
                "company",
                "leader",
                "event",
                "version",
            }:
                check(valid(r[k]), "Bad id " + r[k])
            if t == "policies":
                for field in ("mentoring_roles", "consultation_roles"):
                    roles = r[field].split("|")
                    check(
                        len(roles) == len(set(roles))
                        and set(roles) <= set(VOC["vocabulary"]["role"]),
                        "Illegal roles",
                    )
            db.execute(
                "INSERT INTO " + t + " VALUES (" + ",".join("?" for _ in cols) + ")",
                [r[x] for x in cols],
            )
    db.commit()
    check(not db.execute("pragma foreign_key_check").fetchall(), "Orphan fact")
    return db


def fetch(db, sql, args):
    return [dict(r) for r in db.execute(sql, args)]


def graph(db, org, snap):
    g = nx.DiGraph(org=org, snapshot=snap, ontology=VOC["version"])

    def node(kind, k, label, desc, attrs=None):
        uid = org + "/" + ("event" if kind == "Expansion" else kind.lower()) + "/" + k
        g.add_node(uid, kind=kind, label=label, description=desc, **(attrs or {}))
        return uid

    def edge(a, r, b):
        check(
            [g.nodes[a]["kind"], g.nodes[b]["kind"]] == VOC["relations"][r],
            "Wrong ontology edge",
        )
        g.add_edge(a, b, relation=r)

    def rows(t):
        for r in fetch(
            db, "SELECT * FROM " + t + " WHERE org=? AND snapshot=?", (org, snap)
        ):
            r.pop("org")
            r.pop("snapshot")
            yield r

    nm = db.execute("select name from associations where org=?", (org,)).fetchone()[0]
    root = node("Association", org, nm, nm, {"org": org, "name": nm})
    pol = list(rows("policies"))
    check(len(pol) == 1, "No unique policy")
    r = pol[0]
    edge(
        root,
        "USES_POLICY",
        node(
            "Policy",
            r["version"],
            "Policy " + r["version"],
            "Rules for both services",
            r,
        ),
    )
    for r in rows("members"):
        edge(
            root,
            "HAS_MEMBER",
            node(
                "Member",
                r["member"],
                r["name"],
                r["role"] + " | " + str(r["years"]) + " years",
                r,
            ),
        )
    for r in rows("companies"):
        k = r.pop("industry")
        edge(
            node("Company", r["company"], r["name"], k, r),
            "IN_INDUSTRY",
            node("Industry", k, k.title(), k, {"code": k}),
        )
    for r in rows("expansions"):
        e = node(
            "Expansion",
            r["event"],
            "Event " + r["event"],
            "Market entry led by member",
            {"event": r["event"]},
        )
        edge(org + "/member/" + r["leader"], "LED", e)
        edge(e, "FOR_COMPANY", org + "/company/" + r["company"])
        k = r["market"]
        edge(
            e,
            "IN_MARKET",
            node("Market", k, VOC["vocabulary"]["market"][k], k, {"code": k}),
        )
    kinds = [
        "Association",
        "Policy",
        "Member",
        "Expansion",
        "Company",
        "Market",
        "Industry",
    ]
    for i, kind in enumerate(kinds):
        for j, key in enumerate(
            sorted(k for k, v in g.nodes(data=True) if v["kind"] == kind)
        ):
            g.nodes[key].update(
                x=95 + 175 * [0, 1, 1, 2, 3, 3, 4][i],
                y=60
                + j * 80
                + (100 if kind == "Member" else 300 if kind == "Market" else 0),
            )
    return g


def targets(g, n, rel):
    return sorted(v for _, v, d in g.out_edges(n, data=True) if d["relation"] == rel)


def one(g, n, rel):
    vs = targets(g, n, rel)
    check(len(vs) == 1, "Need one " + rel)
    return vs[0]


def validate(g):
    for id, v in g.nodes(data=True):
        check(
            id.startswith(
                g.graph["org"]
                + "/"
                + ("event" if v["kind"] == "Expansion" else v["kind"].lower())
                + "/"
            ),
            "Bad scope or kind",
        )
        check(set(VOC["kinds"][v["kind"]]["fields"]) <= set(v), "Missing attributes")
        need = {
            "Association": ["USES_POLICY"],
            "Expansion": ["IN_MARKET", "FOR_COMPANY"],
            "Company": ["IN_INDUSTRY"],
        }.get(v["kind"], [])
        for rel in need:
            one(g, id, rel)
        if v["kind"] != "Association":
            check(g.in_degree(id) > 0, "Unlinked node")
            if v["kind"] in ("Expansion", "Member", "Policy"):
                check(g.in_degree(id) == 1, "Ambiguous parent")
    for u, v, d in g.edges(data=True):
        check(
            VOC["relations"].get(d["relation"])
            == [g.nodes[u]["kind"], g.nodes[v]["kind"]],
            "Invalid edge type",
        )
    check(nx.is_directed_acyclic_graph(g), "Cycle")


def scope(g, r):
    org = r["org"]
    check(
        (org, r["snapshot"]) == (g.graph["org"], g.graph["snapshot"]), "Scope mismatch"
    )
    root = org + "/association/" + org
    mid = org + "/member/" + r["member"]
    check(mid in targets(g, root, "HAS_MEMBER"), "Member outside graph")
    m = g.nodes[mid]
    pid = one(g, root, "USES_POLICY")
    p = g.nodes[pid]
    member = dict(
        org=org,
        member=m["member"],
        name=m["name"],
        role=m["role"],
        available=VOC["vocabulary"]["available"][m["available"]],
        years=m["years"],
        history_complete=m["history_complete"] == "true",
        ref=mid,
    )

    def svc(k):
        return dict(roles=p[k + "_roles"].split("|"), min_years=p[k + "_min"])

    pol = dict(
        version=p["version"],
        mentoring=svc("mentoring"),
        consultation=svc("consultation"),
        requires_available=True,
        ref=pid,
    )
    es = []
    cs = {}
    for e in targets(g, mid, "LED"):
        c = one(g, e, "FOR_COMPANY")
        v = g.nodes[c]
        es.append(
            dict(
                org=org,
                event=g.nodes[e]["event"],
                leader=m["member"],
                company=v["company"],
                market=g.nodes[one(g, e, "IN_MARKET")]["code"],
                ref=e,
            )
        )
        cs[c] = dict(
            org=org,
            company=v["company"],
            name=v["name"],
            industry=g.nodes[one(g, c, "IN_INDUSTRY")]["code"],
            ref=c,
        )
    if r["reverse_events"]:
        es.reverse()
    return dict(
        turns=r["turns"],
        member=member,
        events=es,
        companies=[cs[k] for k in sorted(cs)],
        policy=pol,
    )


def gold(db, r, crit):
    org = r["org"]
    key = (org, r["snapshot"], r["member"])
    m = fetch(
        db, "select * from decision_facts where org=? and snapshot=? and member=?", key
    )[0]
    base = [org + "/member/" + m["member"], org + "/policy/" + m["version"]]

    def answer(d, reason, refs, ask=None, alts=None):
        pred = Prediction(
            criteria=Criteria(**crit),
            decision=d,
            reason=reason,
            ask_for=ask,
            evidence=refs,
        )
        return pred.model_dump(), alts or []

    for fld in ["mode", "industry", "market"]:
        if crit[fld] is None:
            return answer("clarify", "request", [], fld)
    mode = crit["mode"]
    if m["role"] not in m[mode + "_roles"].split("|"):
        return answer("ineligible", "role", base)
    if m["years"] < m[mode + "_min"]:
        return answer("ineligible", "years", base)
    if m["available"] == "false":
        return answer("ineligible", "unavailable", base)
    paths = fetch(
        db,
        "select * from evidence_paths where org=? and snapshot=? and leader=? order by event",
        key,
    )
    good = [
        x
        for x in paths
        if x["market"] == crit["market"] and x["industry"] == crit["industry"]
    ]

    def evidence(xs):
        return list(
            dict.fromkeys(
                base
                + [org + "/event/" + x["event"] for x in xs]
                + [org + "/company/" + x["company"] for x in xs]
            )
        )

    if not good and m["history_complete"] == "true":
        return answer("ineligible", "experience", evidence(paths))
    if m["available"] == "unknown":
        return answer("insufficient", "availability_unknown", base)
    if not good:
        return answer("insufficient", "history_unknown", evidence(paths))
    return answer(
        "eligible", "match", evidence(good[:1]), alts=[evidence([x]) for x in good[1:]]
    )


def independent(ctx, c):
    # Recheck using the rendered graph rows rather than SQL joins.
    m = ctx["member"]
    a = ctx["policy"]
    service = a.get(c["mode"])
    companies = {v["company"]: v for v in ctx["companies"]}
    matches = any(
        companies[e["company"]]["industry"] == c["industry"]
        and e["market"] == c["market"]
        for e in ctx["events"]
    )
    if None in c.values():
        return "clarify", "request"
    checks = [
        (m["role"] not in service["roles"], "role"),
        (m["years"] < service["min_years"], "years"),
        (m["available"] is False, "unavailable"),
        (not matches and m["history_complete"], "experience"),
    ]
    for bad, why in checks:
        if bad:
            return "ineligible", why
    if m["available"] is None:
        return "insufficient", "availability_unknown"
    return ("eligible", "match") if matches else ("insufficient", "history_unknown")


def validate_row(row):
    ctx = row["input"]
    c = row["gold"]["criteria"]
    d = row["gold"]
    check(independent(ctx, c) == (d["decision"], d["reason"]), "Decision mismatch")
    refs = {ctx["member"]["ref"], ctx["policy"]["ref"]}
    if d["reason"] == "request":
        refs = set()
        check(
            d["ask_for"]
            == next(k for k in ("mode", "industry", "market") if c[k] is None),
            "Wrong question",
        )
    if d["reason"] in ("experience", "history_unknown"):
        refs.update(v["ref"] for v in ctx["events"] + ctx["companies"])
    allowed = [refs]
    if d["reason"] == "match":
        allowed = [
            refs | {e["ref"], v["ref"]}
            for e in ctx["events"]
            for v in ctx["companies"]
            if e["company"] == v["company"]
            and e["market"] == c["market"]
            and v["industry"] == c["industry"]
        ]
    paths = [d["evidence"]] + row.get("alternatives", [])
    check(all(len(path) == len(set(path)) for path in paths), "Repeated reference")
    check(
        sorted(sorted(path) for path in paths)
        == sorted(sorted(path) for path in allowed),
        "Wrong evidence " + row["id"],
    )


def same(g, h):
    check(dict(g.nodes(data=True)) == dict(h.nodes(data=True)), "Graph nodes changed")
    check(dict(g.edges) == dict(h.edges), "Graph links changed")


def project(g, folder, kind):
    folder.mkdir(exist_ok=True, parents=True)
    nx.write_graphml(g, folder / (kind + ".graphml"))
    same(g, nx.read_graphml(folder / (kind + ".graphml")))
    csvout(
        folder / "entities.csv",
        [
            dict(id=x, **{k: r[k] for k in ["label", "kind", "description", "x", "y"]})
            for x, r in g.nodes(data=True)
        ],
    )
    csvout(
        folder / "relationships.csv",
        [
            dict(source=u, target=v, relation=d["relation"])
            for u, v, d in g.edges(data=True)
        ],
    )


def changed(a, b):
    def walk(u, v, p):
        if isinstance(u, dict):
            return [f for k in u for f in walk(u[k], v[k], p + [k])]
        if isinstance(u, list) and p != ["turns"] and len(u) == len(v):
            return [f for i in range(len(u)) for f in walk(u[i], v[i], p + [str(i)])]
        return [] if u == v else [".".join(p)]

    if (
        a["events"] == b["events"][::-1]
        and a["events"] != b["events"]
        and dict(a, events=b["events"]) == b
    ):
        return ["event_order"]
    return walk(a, b, [])


def verify_reply(row, raw):
    def uniq(items):
        check(len(items) == len(dict(items)), "duplicate key")
        return dict(items)

    try:
        pred = Prediction.model_validate(
            json.loads(raw, object_pairs_hook=uniq)
        ).model_dump()
    except ValueError:
        return "format"
    g = row["gold"]
    for field in ["criteria", "decision", "reason", "ask_for"]:
        if pred[field] != g[field]:
            return field
    e = pred["evidence"]
    if len(set(e)) != len(e) or not any(
        set(e) == set(a) for a in [g["evidence"]] + row.get("alternatives", [])
    ):
        return "evidence"
    return "pass"


def challenges(rows):
    out = []
    for row in rows:
        g = row["gold"]

        def add(kind, text, want):
            got = verify_reply(row, text)
            check(got == want, (got, want))
            out.append(dict(id=row["id"], mutation=kind, response=text, expected=want))

        add("control", json.dumps(g), "pass")
        add("incomplete", '{"criteria":', "format")
        add(
            "foreign",
            json.dumps(dict(g, evidence=["outsider/member/fake"])),
            "evidence",
        )
        add("missing_support", json.dumps(dict(g, evidence=[])), "evidence")
        add("extra_field", json.dumps(dict(g, debug="ok")), "format")
        add(
            "wrong_reason",
            json.dumps(dict(g, reason="role" if g["reason"] == "match" else "match")),
            "reason",
        )
        add(
            "wrong_mode",
            json.dumps(dict(g, criteria=dict(g["criteria"], mode="consultation"))),
            "criteria",
        )
        add("duplicate", json.dumps(dict(g, evidence=g["evidence"] * 2)), "evidence")
    return out


def build(src, out):
    out.mkdir(parents=True, exist_ok=False)
    for sub in ["inputs", "keys", "runner", "review", "graphs", "checks", "schemas"]:
        (out / sub).mkdir()
    db = database(src, out / "mentor.sqlite")
    req = unique(getlines(src / "requests.jsonl"), "id")
    lab = unique(getlines(src / "intent.jsonl"), "id")
    check(req.keys() == lab.keys(), "Mismatched labels")
    save(out / "schemas/request.schema.json", Request.model_json_schema())
    save(out / "schemas/prediction.schema.json", Prediction.model_json_schema())
    save(out / "schemas/criteria.schema.json", Criteria.model_json_schema())
    records = defaultdict(list)
    pairs = defaultdict(list)
    seen = set()
    families = {}
    owners = {}
    review = []
    summary = []
    for ident, r in req.items():
        Request.model_validate(r)
        check(
            all(
                valid(r[f])
                for f in ["id", "pair", "family", "org", "snapshot", "member"]
            ),
            "Malformed identifiers",
        )
        check(
            1 <= len(r["turns"]) <= 8
            and all(0 < len(x.strip()) <= 2000 for x in r["turns"]),
            "Invalid turns",
        )
        s = r["split"]
        org = r["org"]
        snap = r["snapshot"]
        check(
            families.setdefault(r["family"], s) == s and owners.setdefault(org, s) == s,
            "Split leakage",
        )
        c = Criteria(**{k: v for k, v in lab[ident].items() if k != "id"}).model_dump()
        g = graph(db, org, snap)
        validate(g)
        if s == "demo":
            folder = out / "graphs" / org
            project(g, folder, "association")
            core = g.subgraph(
                [
                    n
                    for n, d in g.nodes(data=True)
                    if d["kind"] not in ["Association", "Policy"]
                ]
            ).copy()
            nx.write_graphml(core, folder / "core.graphml")
            same(core, nx.read_graphml(folder / "core.graphml"))
        else:
            folder = out / "graphs" / "snapshots" / s
            folder.mkdir(exist_ok=True, parents=True)
            path = folder / (ident + ".graphml")
            nx.write_graphml(g, path)
            same(g, nx.read_graphml(path))
        ctx = scope(g, r)
        answer, alts = gold(db, r, c)
        check(digest(ctx) not in seen, "Duplicate context")
        seen.add(digest(ctx))
        row = dict(
            id=ident,
            pair=r["pair"],
            family=r["family"],
            group=r["group"],
            approved=False,
            input=ctx,
            gold=answer,
            alternatives=alts,
        )
        check(
            len(ctx["events"])
            == db.execute(
                "SELECT count(*) FROM expansions WHERE org=? AND snapshot=? AND leader=?",
                (org, snap, r["member"]),
            ).fetchone()[0],
            "Bad scope",
        )
        validate_row(row)
        records[s].append(row)
        pairs[r["pair"]].append(row)
        review.append(
            dict(
                id=ident,
                split=s,
                row_hash=digest(row),
                reader="",
                mode="",
                industry="",
                market="",
                decision="",
                reason="",
                ask_for="",
                evidence="",
                checker="",
                verdict="",
                note="",
            )
        )
        summary.append(
            dict(
                split=s,
                id=ident,
                pair=r["pair"],
                group=r["group"],
                change=r["change"],
                org=org,
                snapshot=snap,
                member=r["member"],
                turns=" / ".join(r["turns"]),
                mode=c["mode"],
                industry=c["industry"],
                market=c["market"],
                decision=answer["decision"],
                reason=answer["reason"],
                ask_for=answer["ask_for"],
                evidence="|".join(answer["evidence"]),
            )
        )
    check({s: len(rs) for s, rs in records.items()} == SPLITS, "Wrong split sizes")
    diffs = []
    for k, rs in pairs.items():
        check(len(rs) == 2 and rs[0]["family"] == rs[1]["family"], "Bad pair")
        x, y = rs
        request = req[x["id"]]
        s = request["split"]
        if s != "demo":
            edits = changed(x["input"], y["input"])
            check(len(edits) == 1, (k, edits))
            check(
                x["group"] == y["group"]
                and request["change"] == req[y["id"]]["change"],
                "Mixed groups",
            )
            if x["group"] == "stability":
                check(x["gold"] == y["gold"], "Unstable control")
            if x["group"] in ["links", "uncertainty", "policy"]:
                check(x["gold"]["decision"] != y["gold"]["decision"], "Broken contrast")
        else:
            edits = ["demo_context"]
        diffs.append(
            dict(
                split=s,
                pair=k,
                first=x["id"],
                second=y["id"],
                group=x["group"],
                change=request["change"],
                field=edits[0],
                decision_changed=x["gold"]["decision"] != y["gold"]["decision"],
                evidence_changed=set(x["gold"]["evidence"])
                != set(y["gold"]["evidence"]),
                interpretation_changed=x["gold"]["criteria"] != y["gold"]["criteria"],
            )
        )
    for s, rows in records.items():
        if s != "demo":
            check(
                Counter(r["group"] for r in rows)
                == {
                    g: len(rows) // 5
                    for g in ["context", "links", "policy", "uncertainty", "stability"]
                },
                "Group imbalance",
            )
        jlines(out / "runner" / (s + ".jsonl"), rows)
        jlines(
            out / "inputs" / (s + ".jsonl"),
            [dict(id=r["id"], input=r["input"]) for r in rows],
        )
        jlines(
            out / "keys" / (s + ".jsonl"),
            [
                dict(id=r["id"], gold=r["gold"], alternatives=r["alternatives"])
                for r in rows
            ],
        )
    for old, new in zip(getlines(Path("seed/demo.jsonl")), records["demo"]):
        check(
            old["input"] == new["input"] and old["gold"] == new["gold"], "Changed demo"
        )
    csvout(out / "review/worksheet.csv", review)
    blind = []
    for rs in records.values():
        for r in rs:
            ctx = r["input"]
            m = ctx["member"]
            blind.append(
                dict(
                    id=r["id"],
                    turns=" / ".join(ctx["turns"]),
                    member=m["ref"],
                    name=m["name"],
                    role=m["role"],
                    years=m["years"],
                    available=json.dumps(m["available"]),
                    history_complete=json.dumps(m["history_complete"]),
                    events=" | ".join(
                        e["ref"] + " -> " + e["company"] + " in " + e["market"]
                        for e in ctx["events"]
                    ),
                    companies=" | ".join(
                        e["ref"] + " = " + e["industry"] for e in ctx["companies"]
                    ),
                    policy=json.dumps(ctx["policy"], separators=(",", ":")),
                )
            )
    csvout(out / "review/blind.csv", sorted(blind, key=lambda x: digest(x["id"])))
    csvout(out / "checks/casebook.csv", summary)
    csvout(out / "checks/pairs.csv", diffs)
    jlines(out / "checks/verifier.jsonl", challenges(records["demo"]))
    stats = {
        s: {
            key: dict(Counter(r["gold"][key] for r in rows))
            for key in ["decision", "reason"]
        }
        for s, rows in records.items()
    }
    save(out / "checks/distribution.json", stats)
    db.close()
    saved = {
        str(f.relative_to(out)): sha(f.read_bytes())
        for f in sorted(out.rglob("*"))
        if f.is_file()
    }
    save(
        out / "manifest.json",
        dict(
            code={
                name: sha(Path(name).read_bytes())
                for name in [
                    "pipeline.py",
                    "contract.py",
                    "synthesize.py",
                    "schema.sql",
                ]
            },
            files=saved,
            source={f.name: sha(f.read_bytes()) for f in src.iterdir() if f.is_file()},
            ontology=sha(Path("ontology.json").read_bytes()),
            prompt=sha(Path("prompt.txt").read_bytes()),
            counts=SPLITS,
        ),
    )
    print(len(req), "rows;", len(diffs), "pairs;", len(saved), "hashed files")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    a = parser.parse_args()
    build(a.source, a.output)
