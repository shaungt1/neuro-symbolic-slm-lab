"""The written reference of the addresses an agent or a script can use.

    ./start.sh manual            write docs/guides/API.md again after a change
    ./start.sh manual --check    fail when that file is out of date

The words are not here. They stand beside the code they describe: the `summary` and the text under each route, and a
`description` on every field. The running lab serves the same words at /openapi.json. What is here is the order, and
which areas are finished. `tests/test_apiguide.py` fails when a finished area has an address or a field without words.
To finish another area, describe its routes and fields and add it to AREAS.
"""

import json
from typing import Any

from pydantic import ConfigDict, Field, create_model

from .paths import ROOT

FILE = ROOT / "docs" / "guides" / "API.md"

E = "/api/experiments/{key}"
# (name, what it is for, the addresses in the order somebody needs them)
AREAS = [
    ("Capabilities", "What an experiment adds to a model. Look at what is offered, add one, change it, and see whether it is ready.", [
        "GET /api/framework", "GET /api/framework/recommend", f"GET {E}/cards", f"POST {E}/capabilities/new",
        f"PATCH {E}/capabilities/{{ident}}", f"DELETE {E}/capabilities/{{ident}}", f"POST {E}/capabilities"]),
    ("Trying a capability without a model", "These run only the code of a capability. They show that it works. They do not show that it helps a model.", [
        f"GET {E}/trial/{{rid}}", f"GET {E}/capabilities/{{ident}}/exam", f"POST {E}/capabilities/{{ident}}/what-if"]),
    ("Capabilities for every experiment", "The pool holds capabilities that the owner switched on for every experiment. An agent reads the pool and takes from it. "
     "Only the owner puts something in or takes it back.", [
        "GET /api/pool", f"POST {E}/pool/{{ident}}", f"PUT {E}/capabilities/{{ident}}/shared", "DELETE /api/pool/{ident}"]),
    ("Knowledge graphs", "Draw a graph, change one, or make one for every question from the records behind it.", [
        f"GET {E}/graphs/{{name}}", f"GET {E}/graphs/{{rid}}/edit", f"PUT {E}/graphs", f"GET {E}/files/{{rid}}/graph-map",
        f"POST {E}/graphs/generate", f"POST {E}/graphs"]),
    ("Methods of your own", "A design is a method that one experiment defined for itself. Two shapes run with no code. The others get a Python file to fill in.", [
        "GET /api/shapes", f"POST {E}/designs", f"PATCH {E}/designs/{{ident}}", f"DELETE {E}/designs/{{ident}}",
        f"POST {E}/designs/{{ident}}/starter", "GET /api/shared", f"POST {E}/designs/{{ident}}/share", "DELETE /api/shared/{ident}"]),
    ("Drafts by the connected assistant", "The assistant fills in a form for a person to read. Nothing is saved.", [f"POST {E}/draft"]),
]  # fmt: skip

INTRO = """This is for an agent or a script that works with the lab while it is running. The lab listens on this computer only,
at `http://127.0.0.1:8000`, or at the port in `LAB_API_PORT`. Everything goes in and comes out as JSON.

- `{key}` is the id of an experiment, such as `EXP-001`.
- A field that is not in the table of a request is refused, so a spelling mistake in what you send is never lost in silence.
- **422** means that something in the request is wrong, and `detail` says what. **404** means that it is not there. **409** means that it cannot be done now.
- "The experiment" as an answer is everything its page shows. The definition itself is under `experiment`.
- Use these addresses, or `./start.sh experiment`, and do not edit `experiment.yaml` by hand. Every change is checked before it is kept.
- The running lab gives the same description to programs at `/openapi.json`.
"""


def partial(name, model, leave=()):
    """The same fields, none of them required: what a change to part of something may hold."""
    fields = {k: (f.annotation, Field(default=None, description=f.description)) for k, f in model.model_fields.items() if k not in leave}
    return create_model(name, __config__=ConfigDict(extra="forbid", str_strip_whitespace=True), **fields)


def schema():
    from .api import app

    return app.openapi()


def resolved(spec, part):
    return spec["components"]["schemas"][part["$ref"].rsplit("/", 1)[1]] if "$ref" in part else part


def inside(part):
    """The names of the other forms a field is made of."""
    if isinstance(part, dict):
        return ([part["$ref"].rsplit("/", 1)[1]] if "$ref" in part else []) + [n for k, v in part.items() if k != "description" for n in inside(v)]
    return [n for v in part for n in inside(v)] if isinstance(part, list) else []


def kind(part):
    """What a value looks like, in everyday words."""
    if "$ref" in part:
        return part["$ref"].rsplit("/", 1)[1]
    if "const" in part:
        return f"`{part['const']}`"
    if "enum" in part:
        return " or ".join(f"`{x}`" for x in part["enum"])
    if "anyOf" in part:
        return " or ".join(dict.fromkeys(kind(p) for p in part["anyOf"]))
    if part.get("type") == "array":
        return f"list of {kind(part.get('items', {}))}"
    return {"string": "text", "integer": "whole number", "number": "number", "boolean": "true or false", "null": "nothing", "object": "object"}.get(part.get("type"), "anything")


def cell(text):
    return " ".join(str(text).split()).replace("|", "\\|")


def fields(spec, name):
    """One row for each field of a form: (name, kind, needed, words)."""
    form = spec["components"]["schemas"][name]
    return [(k, kind(p), k in form.get("required", []), p.get("description", "")) for k, p in form.get("properties", {}).items()]


def forms(spec, operation):
    """The forms a request holds, the outer one first, each once."""
    body = ((operation.get("requestBody") or {}).get("content") or {}).get("application/json", {}).get("schema", {})
    found, todo = [], inside(body)
    while todo:
        name = todo.pop(0)
        if name not in found:
            found.append(name)
            todo += inside(spec["components"]["schemas"][name].get("properties", {}))
    return found


def chapter(spec, address):
    method, path = address.split(" ")
    o = spec["paths"][path][method.lower()]
    out = [f"### {o['summary']}", "", f"`{address}`", "", o.get("description", ""), ""]
    if asked := [p for p in o.get("parameters", []) if p["name"] != "key"]:
        out += ["| In the address | What it is |", "|---|---|", *(f"| `{p['name']}`{' (needed)' if p.get('required') else ''} | {cell(p.get('description', ''))} |" for p in asked), ""]
    for n, name in enumerate(forms(spec, o)):
        out += [f"| {'Field' if not n else 'Field of ' + name} | Kind | What it is |", "|---|---|---|"]
        out += [f"| `{k}`{' (needed)' if need else ''} | {cell(what)} | {cell(words)} |" for k, what, need, words in fields(spec, name)]
        out += [""]
        if example := spec["components"]["schemas"][name].get("example"):
            out += ["```json", json.dumps(example, indent=1, ensure_ascii=False), "```", ""]
    return "\n".join(out)


def missing(spec):
    """Every address of a finished area that is not there, and every address or field without words."""
    out = []
    for address in (a for _, _, rows in AREAS for a in rows):
        method, path = address.split(" ")
        o = spec["paths"].get(path, {}).get(method.lower())
        if not o:
            out.append(f"{address} is not an address of the lab")
            continue
        out += [] if o.get("description") else [f"{address} has no text"]
        out += [f"{address}: {p['name']} has no description" for p in o.get("parameters", []) if p["name"] != "key" and not p.get("description")]
        out += [f"{name}.{k} has no description" for name in forms(spec, o) for k, _, _, words in fields(spec, name) if not words]
    return list(dict.fromkeys(out))


def others(spec):
    """Addresses that no finished area holds, so that the reference never looks complete before it is."""
    done = {a for _, _, rows in AREAS for a in rows}
    return [a for path, row in spec["paths"].items() for method in row if (a := f"{method.upper()} {path}") not in done]


def document(spec: dict[str, Any] | None = None):
    spec = spec or schema()
    out = ["# The lab for agents and scripts", "", "<!-- Written by ./start.sh manual from the routes in lab/routes/. Change the words there, not this file. -->", "", INTRO]
    for name, what, rows in AREAS:
        out += [f"## {name}", "", what, "", *(chapter(spec, a) for a in rows)]
    left = others(spec)
    out += ["## Not described yet", "", f"These {len(left)} addresses work, but their fields are not written down here yet. `/openapi.json` shows their names and kinds.", "",
            *(f"- `{a}`" for a in left), ""]  # fmt: skip
    return "\n".join(out)
