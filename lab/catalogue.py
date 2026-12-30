"""The catalogue: every method that can be added to a language model, as reference text.

docs/reference/capabilities.yaml holds one entry per method. An entry is a description, not working code:
it says what a method is, how it works, what it needs and produces, what it costs, how it reaches
production and when not to use it. Nothing here runs a model.

Two different things, often confused:
  the catalogue (this file)  what exists in the world. Reference only. Written from papers and documentation.
  the library (lab/library)  what this lab can actually run. A card points at code and has to be proven.

A catalogue entry becomes a library card when somebody builds it. Until then it is a reading list.

python -m lab.catalogue list                    every entry, one line each
python -m lab.catalogue list --family logic     one family
python -m lab.catalogue find "unit"             search names, plain words and definitions
python -m lab.catalogue show text-to-sql        one entry in full
python -m lab.catalogue places                  how many methods act on each place
python -m lab.catalogue index                   the table for .agents/skills/choose-capabilities
"""

import argparse
import json
import sys
from functools import lru_cache

import yaml

from .paths import ROOT

FILE = ROOT / "docs" / "reference" / "capabilities.yaml"
DOCUMENT = "docs/plans/modular/2-CAPABILITY-CATALOGUE.md"

# Where a method touches the model. The same ten places the modular plan uses.
PLACES = {
    "data": "Training data",
    "objective": "Training goal",
    "weights": "Weights",
    "architecture": "Layers",
    "activations": "Hidden states",
    "decoding": "Decoding",
    "context": "Context",
    "loop": "Loop",
    "output": "Output",
    "evaluation": "Measuring",
}
# What shape a part has. One of these fifteen, never a new one for a single use case.
TEMPLATES = [
    "context-provider", "translator", "engine", "decoder", "verifier", "controller", "trainer",
    "data-maker", "module", "activation-hook", "learner", "measure", "model-operation", "runtime", "packager",
]
FAMILIES = {
    "translate": "Language and symbols",
    "knowledge": "Knowledge",
    "logic": "Logic and solvers",
    "uncertainty": "Uncertainty",
    "training": "Training",
    "inside": "Inside the network",
    "decoding": "Decoding",
    "loops": "Reasoning loops",
    "verify": "Verification",
    "induce": "Learning symbols",
    "world": "The real world",
    "universal": "Universal methods",
    "optimize": "Optimizations",
}
TEXT = ["simple", "what", "how", "needs", "gives", "why", "example", "cost", "ships", "limits"]


@lru_cache(maxsize=1)
def entries() -> tuple[dict, ...]:
    """Every entry, in the order of the file. Empty if the file is not there."""
    if not FILE.exists():
        return ()
    return tuple(yaml.safe_load(FILE.read_text("utf8")) or [])


def by_id(entry_id: str) -> dict | None:
    return next((e for e in entries() if e["id"] == entry_id), None)


def select(family: str | None = None, place: str | None = None, template: str | None = None,
           maturity: str | None = None) -> list[dict]:
    """Entries that match every filter given."""
    return [
        e for e in entries()
        if (family is None or e["family"] == family)
        and (place is None or place in e["attaches"])
        and (template is None or e["template"] == template)
        and (maturity is None or e["maturity"] == maturity)
    ]


def find(words: str) -> list[dict]:
    """Entries whose name, id, plain sentence or definition contains all the words given."""
    wanted = [w for w in words.lower().split() if w]
    out = []
    for e in entries():
        hay = " ".join([e["id"], e["name"], e["simple"], e["what"], e["family"]]).lower()
        if all(w in hay for w in wanted):
            out.append(e)
    return out


def counts() -> dict:
    """How the catalogue is made up. Used by the app and by the documents."""
    rows = entries()
    neuro = [e for e in rows if e["family"] not in ("universal", "optimize")]
    return {
        "total": len(rows),
        "neuro_symbolic": len(neuro),
        "universal": len(select(family="universal")),
        "optimizations": len(select(family="optimize")),
        "on_the_model": sum(
            bool(set(e["attaches"]) & {"weights", "architecture", "activations", "decoding", "objective"})
            for e in neuro
        ),
        "sources": len({s["url"] for e in rows for s in e["sources"]}),
        "by_family": {f: len(select(family=f)) for f in FAMILIES},
        "by_place": {p: len(select(place=p)) for p in PLACES},
        "by_template": {t: len(select(template=t)) for t in TEMPLATES},
        "by_maturity": {m: sum(e["maturity"] == m for e in neuro)
                        for m in ("established", "emerging", "research")},
    }


def one_line(e: dict) -> str:
    return f"{e['id']:<42} {FAMILIES[e['family']]:<20} {e['maturity']:<12} {e['name']}"


def full(e: dict) -> str:
    lines = [e["name"], "=" * len(e["name"]), "",
             f"id {e['id']}   family {FAMILIES[e['family']]}   template {e['template']}",
             f"acts on {', '.join(PLACES[p] for p in e['attaches'])}   state {e['maturity']}", ""]
    labels = {"simple": "In plain words", "what": "What it is", "how": "How it works", "needs": "What it needs",
              "gives": "What it produces", "why": "Why it helps", "example": "Example", "cost": "Cost",
              "ships": "To production", "limits": "When not to use it"}
    for key in TEXT:
        lines += [f"{labels[key]}: {' '.join(e[key].split())}", ""]
    lines += ["How to customize it:"] + [f"  - {' '.join(c.split())}" for c in e["customize"]] + [""]
    if e.get("see_also"):
        lines += ["Related: " + ", ".join(e["see_also"]), ""]
    lines += ["Sources:"] + [f"  {s['title']}  {s['url']}" for s in e["sources"]]
    return "\n".join(lines)


def index_table() -> str:
    """The reference table that the choose-capabilities skill reads."""
    c = counts()
    out = [
        "# Every method in the catalogue, on one table",
        "",
        "Generated from [docs/reference/capabilities.yaml](../../../docs/reference/capabilities.yaml) by",
        "`python -m lab.catalogue index`. Do not edit by hand.",
        "",
        f"{c['total']} methods: {c['neuro_symbolic']} neuro-symbolic, {c['universal']} universal, "
        f"{c['optimizations']} optimizations. The full entry for any id is in",
        f"[{DOCUMENT}](../../../{DOCUMENT}) or `python -m lab.catalogue show ID`.",
        "",
        "**These are descriptions, not working parts.** Nothing here is built, measured or proven in this lab.",
        "",
        "| id | Method | Family | Acts on | Template | State |",
        "|---|---|---|---|---|---|",
    ]
    for e in entries():
        out.append(
            f"| `{e['id']}` | {e['name'].replace('|', '/')} | {FAMILIES[e['family']]} | "
            f"{', '.join(PLACES[p] for p in e['attaches'])} | {e['template']} | {e['maturity']} |"
        )
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="lab.catalogue", description=__doc__.splitlines()[0])
    jobs = parser.add_subparsers(dest="job", required=True)
    listing = jobs.add_parser("list", help="every entry, one line each")
    for name, choices in (("family", FAMILIES), ("place", PLACES), ("template", TEMPLATES),
                          ("maturity", ("established", "emerging", "research"))):
        listing.add_argument(f"--{name}", choices=list(choices))
    listing.add_argument("--json", action="store_true")
    searching = jobs.add_parser("find", help="search names and definitions")
    searching.add_argument("words")
    searching.add_argument("--json", action="store_true")
    showing = jobs.add_parser("show", help="one entry in full")
    showing.add_argument("id")
    showing.add_argument("--json", action="store_true")
    jobs.add_parser("places", help="how many methods act on each place")
    jobs.add_parser("counts", help="how the catalogue is made up")
    jobs.add_parser("index", help="write the table for the choose-capabilities skill")
    args = parser.parse_args(argv)

    if not entries():
        print(f"The catalogue is not there: {FILE}", file=sys.stderr)
        return 1

    if args.job == "list":
        rows = select(args.family, args.place, args.template, args.maturity)
        print(json.dumps(rows, indent=2) if args.json else
              "\n".join(one_line(e) for e in rows) + f"\n{len(rows)} methods")
    elif args.job == "find":
        rows = find(args.words)
        print(json.dumps(rows, indent=2) if args.json else
              ("\n".join(one_line(e) for e in rows) + f"\n{len(rows)} methods" if rows else "nothing found"))
    elif args.job == "show":
        entry = by_id(args.id)
        if not entry:
            near = [e["id"] for e in find(args.id)][:5]
            print(f"No method has the id {args.id}." + (f" Did you mean: {', '.join(near)}" if near else ""),
                  file=sys.stderr)
            return 1
        print(json.dumps(entry, indent=2) if args.json else full(entry))
    elif args.job == "places":
        for key, label in PLACES.items():
            print(f"{label:<16} {len(select(place=key)):>4}")
    elif args.job == "counts":
        print(json.dumps(counts(), indent=2))
    elif args.job == "index":
        out = ROOT / ".agents" / "skills" / "choose-capabilities" / "every-method.md"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(index_table(), "utf8", newline="\n")
        print(f"{out.relative_to(ROOT)}: {counts()['total']} methods")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
