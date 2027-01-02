"""Reproducible fiction. Never reads your live graph or customer data."""

from pathlib import Path
import csv, json, random, sys, copy


def table(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def csvout(path, rows, fields=None):
    with path.open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields or list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def jlines(path, rows):
    path.write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf8"
    )


def getlines(path):
    return [
        json.loads(s)
        for s in path.read_text(encoding="utf-8-sig").splitlines()
        if s.strip()
    ]


def policy(org, snap, roles, years):
    return dict(
        org=org,
        snapshot=snap,
        version="1",
        mentoring_roles=roles,
        mentoring_min=years,
        consultation_roles="expert|mentor",
        consultation_min=0,
        requires_available="true",
    )


def craft(out):
    out.mkdir(parents=True, exist_ok=False)
    rng = random.Random(1942)
    a = []
    p = []
    req = []
    labels = []
    ms, cs, es = [
        [dict(snapshot="base", **r) for r in table(Path("seed") / (n + ".csv"))]
        for n in ["members", "companies", "expansions"]
    ]
    for org, name in [
        ("itla", "International Technology Leadership Association"),
        ("guild", "Guild"),
    ]:
        a.append(dict(org=org, name=name))
        p.append(
            policy(
                org,
                "base",
                "mentor" if org == "itla" else "expert|mentor",
                0 if org == "itla" else 5,
            )
        )
    for r in getlines(Path("seed/demo.jsonl")):
        m = r["input"]["member"]
        req.append(
            dict(
                id=r["id"],
                split="demo",
                pair=r["pair"],
                family=r["family"],
                group="demo",
                change="association" if r["pair"] == "demo0" else "correction",
                org=m["org"],
                snapshot="base",
                member=m["member"],
                reverse_events=False,
                turns=r["input"]["turns"],
            )
        )
        labels.append(dict(id=r["id"], **r["gold"]["criteria"]))
    first = "Anika Ben Cora Dante Elena Farah Gabe Hana Imani Jules Kit Lin Mira Nia Omar Paz Quincy Remy Sasha Tomas Uri Vera Wei Xia Yara Zuri".split()
    last = "Ash Brooks Cruz Dinh Evans Fox Gray Hsu Ito James Klein Long Moss Noor Ortiz Patel Quinn Rios Shaw Tan Umar Vale Wu Yu Zane".split()
    people = [x + " " + y for x in first for y in last]
    rng.shuffle(people)
    # No split-specific identifier prefixes are presented to the model.
    roots = "Alto Beacon Cedar Delta Echo Flint Grove Harbor Ivory Juniper Kite Laurel Maple Nimbus Orion Peak".split()
    suffix = "Cove Bay Glen Ridge Field Park Forge Point Hill Trail Wells Falls Pine Bend Plain Vale".split()
    names = [x + " " + y for x in roots for y in suffix]
    rng.shuffle(names)
    codes = rng.sample(range(1100, 9900), 120)
    modes = ["mentoring", "consultation"]
    templates = {
        "train": [
            "Could {n} provide {h} as we expand a {b} company into {d}?",
            "Our {b} firm is entering {d}. Can {n} offer {h}?",
            "I am considering {n} for {h} on a {b} launch in {d}. Is that a fit?",
            "For {h}, would {n} qualify? We are taking a {b} business into {d}.",
            "Would {n} be able to give us {h} for a {b} expansion into {d}?",
        ],
        "test": [
            "I run a {b} business. Would {n} qualify for {h} with our move into {d}?",
            "We plan to open in {d}. Could {n} give our {b} firm {h}?",
            "My company operates in {b} and wants to enter {d}. Is {n} suitable for {h}?",
            "I need {h} for our {b} market entry in {d}. Does {n} qualify?",
            "For a {b} business entering {d}, could I turn to {n} for {h}?",
        ],
        "development": [
            "Would {n} be eligible to give us {h} with taking a {b} company into {d}?",
            "Is {n} a candidate for {h} as our {b} firm launches in {d}?",
        ],
        "calibration": [
            "We need {h} to bring our {b} business to {d}. Could {n} assist?",
            "We are considering {n} for {h} on entry into {d} in the {b} sector. Is this allowed?",
        ],
    }
    plans = {
        "context": [
            "country",
            "industry",
            "mode",
            "country",
            "country",
            "mode",
            "industry",
            "country",
            "industry",
            "mode",
        ],
        "links": ["market_link", "company_link"] * 5,
        "policy": [
            "years",
            "role",
            "availability",
            "permission",
            "years",
            "role",
            "availability",
            "permission",
            "role",
            "years",
        ],
        "uncertainty": [
            "missing_mode",
            "unknown",
            "missing_market",
            "missing_industry",
            "history",
            "conflict",
            "unknown",
            "history",
            "missing_mode",
            "missing_market",
        ],
        "stability": [
            "order",
            "distractor",
            "above_minimum",
            "order",
            "distractor",
            "above_minimum",
            "order",
            "distractor",
            "order",
            "above_minimum",
        ],
    }
    for split, n in [
        ("train", 10),
        ("development", 2),
        ("calibration", 2),
        ("test", 10),
    ]:
        for group, variants in plans.items():
            for j, kind in enumerate(variants[:n]):
                name = people.pop()
                other_name = people.pop()
                org = "o" + str(codes.pop())
                a.append(dict(org=org, name=names.pop() + " Leadership Association"))
                fam = "case-" + org
                sector = rng.choice(["manufacturing", "software"])
                different = "software" if sector == "manufacturing" else "manufacturing"
                country = rng.choice(["FR", "DE"])
                other = "DE" if country == "FR" else "FR"
                nation = {"DE": "Germany", "FR": "France"}
                mode = (
                    rng.choice(modes)
                    if kind
                    not in [
                        "years",
                        "role",
                        "permission",
                        "above_minimum",
                        "mode",
                        "conflict",
                    ]
                    else "mentoring"
                )
                main, alt = rng.sample(["iris", "opal"], 2)
                who, otherid = rng.sample(["m7", "m4"], 2)
                ev1, ev2 = rng.sample(["e6", "e3"], 2)
                # A stable negative can still have both desired terms on different paths.
                neg = kind == "history" or (group == "stability" and j % 2 == 1)
                template = rng.choice(templates[split])
                terms = {
                    "mentoring": rng.choice(
                        [
                            "an ongoing mentorship",
                            "long-term mentoring",
                            "monthly mentoring",
                        ]
                    ),
                    "consultation": rng.choice(
                        [
                            "one advisory call",
                            "a single consultation",
                            "one meeting only",
                        ]
                    ),
                    None: "help",
                }
                act = (
                    "expert"
                    if kind in ("mode", "permission", "above_minimum", "years")
                    else "mentor"
                )
                coin = rng.randint(0, 1)
                for index in range(2):
                    second = index if group == "context" else index ^ coin
                    snap = fam + "-" + str(index)
                    label_mode = mode
                    label_market = country
                    label_sector = sector
                    role = act
                    available = "true"
                    complete = "true"
                    years = 7
                    allowed = "mentor"
                    minimum = 0
                    if kind == "years":
                        allowed = "expert|mentor"
                        minimum = 5
                        years = 4 + second
                    if kind == "above_minimum":
                        allowed = "expert|mentor"
                        minimum = 5
                        years = 5 + second
                    if kind == "role" and second:
                        role = "expert"
                    if kind == "permission" and second:
                        allowed = "expert|mentor"
                    if kind == "availability" and second:
                        available = "false"
                    if kind == "unknown" and second:
                        available = "unknown"
                    if kind == "history" and second:
                        complete = "false"
                    if n == 2 and group == "stability":
                        if j == 0:
                            available = "false"
                        if j == 1:
                            complete = "false"
                    p.append(policy(org, snap, allowed, minimum))

                    def mem(k, person, r, av, yr, hist):
                        ms.append(
                            dict(
                                snapshot=snap,
                                org=org,
                                member=k,
                                name=person,
                                role=r,
                                available=av,
                                years=yr,
                                history_complete=hist,
                            )
                        )

                    mem(who, name, role, available, years, complete)
                    mem(otherid, other_name, "mentor", "true", 8, "true")
                    for code in ["iris", "opal"]:
                        cs.append(
                            dict(
                                snapshot=snap,
                                org=org,
                                company=code,
                                name=code.title() + " Works",
                                industry=sector if code == main else different,
                            )
                        )

                    def evt(k, lead, firm, dest):
                        es.append(
                            dict(
                                snapshot=snap,
                                org=org,
                                event=k,
                                leader=lead,
                                company=firm,
                                market=dest,
                            )
                        )

                    evt(
                        ev1,
                        who,
                        alt if kind == "company_link" and second else main,
                        other if neg or (kind == "market_link" and second) else country,
                    )
                    evt(
                        ev2,
                        who,
                        alt,
                        other if kind == "distractor" and second else country,
                    )
                    if kind == "company_link":
                        evt("e1", who, main, other)
                    if group == "stability" and j == 6:
                        evt("e1", who, main, country)
                    evt("e9", otherid, main, country)
                    wording = template.format(
                        n=name, h=terms[mode], b=sector, d=nation[country]
                    )
                    turns = [wording]
                    if second:
                        if kind == "country":
                            turns.append("Actually, make that " + nation[other] + ".")
                            label_market = other
                        if kind == "industry":
                            turns.append(
                                "Correction: the business is in " + different + "."
                            )
                            label_sector = different
                        if kind == "mode":
                            turns.append("I only want one call instead.")
                            label_mode = "consultation"
                        if kind == "missing_mode":
                            turns = [wording.replace(terms[mode], "help")]
                            label_mode = None
                        if kind == "missing_market":
                            turns = [wording.replace(nation[country], "a new country")]
                            label_market = None
                        if kind == "missing_industry":
                            turns = [
                                f"Can {name} provide {terms[mode]} as we enter {nation[country]}?"
                            ]
                            label_sector = None
                        if kind == "conflict":
                            turns.append(
                                "I am undecided between one call and ongoing mentoring."
                            )
                            label_mode = None
                    req.append(
                        dict(
                            id=snap,
                            split=split,
                            pair=fam,
                            family=fam,
                            group=group,
                            change=kind,
                            org=org,
                            snapshot=snap,
                            member=who,
                            reverse_events=kind == "order" and bool(second),
                            turns=turns,
                        )
                    )
                    labels.append(
                        dict(
                            id=snap,
                            mode=label_mode,
                            industry=label_sector,
                            market=label_market,
                        )
                    )
    for key, rows in [
        ("associations", a),
        ("members", ms),
        ("companies", cs),
        ("expansions", es),
        ("policies", p),
    ]:
        csvout(out / (key + ".csv"), rows)
    jlines(out / "requests.jsonl", req)
    jlines(out / "intent.jsonl", labels)


if __name__ == "__main__":
    craft(Path(sys.argv[1]))
