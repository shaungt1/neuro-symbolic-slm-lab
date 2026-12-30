"""Papers for one model: a card for people, and a parts list for programs that check where software comes from.

Both are put together from what the lab recorded. What nobody recorded is named as missing, never filled in.
The parts list follows CycloneDX 1.7 (https://cyclonedx.org), which security and compliance tools can read.

python -m lab.passport card MODEL > model-card.md
python -m lab.passport parts MODEL > model.cdx.json
"""

import argparse
import json
import sys
import uuid
from functools import lru_cache
from pathlib import PurePath

from . import benchmark, originals, store
from .models import ggufs, lineage, locate, manifest, registry
from .pipelines import BY_ID

LEFT_OUT = ("model", "out", "reason", "data", "adapter")
DEFAULT = (None, "", False, 0, 0.0, [])


@lru_cache(maxsize=512)
def digest(path, size, changed):
    """A file is read once, as long as its size and date stay the same."""
    return store.digest(path)


def item(model):
    found = next((m for m in registry() if m["id"] == model), None)
    if not found:
        raise KeyError(model)
    return found


def weights(model):
    """{file: checksum} of everything the model consists of."""
    if known := originals.record(model):
        return {n: f["sha256"] for n, f in known["files"].items()}
    folder = locate(model)
    found = sorted(folder.rglob("*")) if folder.is_dir() else ggufs(model)
    return {(f.relative_to(folder).as_posix() if folder.is_dir() else f.name): digest(f, f.stat().st_size, f.stat().st_mtime_ns)
            for f in found if f.is_file() and f.name not in originals.NOTES}  # fmt: skip


def source(model):
    file = locate(model) / "source.json"
    return json.loads(file.read_bytes()) if file.is_file() else {}


def made(model):
    return manifest(locate(model)) if locate(model).is_dir() else {}


def settings(info):
    """Only what this method uses. The record also holds the defaults of all others."""
    used = {f["name"].replace("-", "_") for f in BY_ID.get(info.get("method"), {}).get("fields", [])} - {*LEFT_OUT}
    return {k: v for k, v in (info.get("options") or {}).items() if k in used and v not in DEFAULT}


def inherited(chain, field):
    """A converted file does not repeat what its original says about itself."""
    rows = {m["id"]: m for m in registry()}
    return next((v for m in chain if (v := rows.get(m, {}).get(field))), None)


def tests(model):
    return [t for t in benchmark.listing(everywhere=True) if (t.get("target") or {}).get("model") == model and t.get("summary")]


def data_of(info):
    """The training or calibration file: its name without the folder, and its checksum."""
    path = (info.get("options") or {}).get("data")
    return (PurePath(str(path).replace("\\", "/")).name, info.get("data_sha256")) if path else None


def card(model):
    this, chain, info = item(model), lineage(model), made(model)
    root = chain[-1]
    origin = source(root) if any(m["id"] == root for m in registry()) else {}
    line = lambda name, value: f"| {name} | {str(value).replace('|', '/') if value not in (None, '') else '*not recorded*'} |"  # noqa: E731
    out = [f"# {this['name']}", "", this["reason"] or this.get("note") or "", "", "## What it is", "", "| | |", "|---|---|",
           line("Identifier", model), line("Kind", "Original" if this["original"] else f"Made in this lab by {this['method']}"),
           line("Family", inherited(chain, "family")), line("Layers", this["layers"] or info.get("layers_after") or inherited(chain, "layers")), line("Stored as", this.get("quant") or this.get("fixed") or "bf16"),
           line("Size", f"{this['bytes'] / 1e9:.2f} GB"), line("Reads up to", this["context"] and f"{this['context']:,} tokens"),
           line("Original", origin.get("repo") or this["repo"]), line("Version of the original", origin.get("revision") or info.get("revision")),
           line("Licence of the original", origin.get("licence")), ""]  # fmt: skip
    if len(chain) > 1:
        out += ["## How it was made", "", "| Step | Method | Why | Settings | Data |", "|---|---|---|---|---|"]
        for n, step in enumerate(reversed(chain[:-1]), 1):
            i = made(step)
            d = data_of(i)
            chosen = ", ".join(f"{k} {v}" for k, v in settings(i).items())
            out.append(f"| {n}. {step} | {i.get('method', '')} | {i.get('reason') or '*not recorded*'} | {chosen} | "
                       f"{f'{d[0]} ({str(d[1])[:12]}…)' if d else 'none'} |".replace("\n", " "))  # fmt: skip
        out.append("")
    if this["experiment"]:
        e = store.load(this["experiment"])
        out += ["## What it is for", "", f"Made in **{e.name}**.", "", f"- Question: {e.question or '*not recorded*'}",
                f"- Conclusion: {e.conclusion or '*none yet*'}", ""]  # fmt: skip
    out += ["## Tests", ""]
    if found := tests(model):
        out += ["| Question set | With | Right | Likely range | Questions | Answers checked by a person |", "|---|---|---|---|---|---|"]
        for t in found:
            s = t["summary"]
            r = s.get("range")
            out.append(f"| {t.get('set_name') or t['set']} ({t.get('split')}) | {', '.join(t.get('technique_names') or []) or 'plain model'} | "
                       f"{'not graded' if s.get('accuracy') is None else format(s['accuracy'], '.0%')} | {f'{r[0]:.0%} to {r[1]:.0%}' if r else ''} | {s['cases']} | "
                       f"{'no, draft' if t.get('draft_keys') else 'yes'} |")  # fmt: skip
    else:
        out.append("**This model has not been tested in this lab.** Nothing is known about its quality.")
    out += ["", "## Limits", "", "- Scores hold for the question sets above and for nothing else.",
            "- The lab does not test for harmful, biased or private content.",
            *([] if origin.get("licence") else ["- The licence of the original is not recorded here. Look it up before you share this model."]),
            "", "## Files", "", "| File | SHA-256 |", "|---|---|", *(f"| {n} | `{h}` |" for n, h in weights(model).items()), "",
            f"*Put together by NeuroSLM Lab on {store.now()[:10]} from its own records. No part was written by a model.*", ""]  # fmt: skip
    return "\n".join(out)


def component(model, full=False):
    """One model as a CycloneDX component. `full` adds how it was made and what it scored."""
    known = next((m for m in registry() if m["id"] == model), None)
    out = {"type": "machine-learning-model", "bom-ref": "model:" + model, "name": known["name"] if known else model}
    if not known or not locate(model).exists():
        return out
    origin, info = source(model), made(model)
    if version := origin.get("revision") or info.get("id") or known.get("revision"):
        out["version"] = str(version)
    if known["original"]:
        if origin.get("licence"):
            out["licenses"] = [{"license": {"name": origin["licence"]}}]
        if repo := origin.get("repo") or known.get("repo"):
            if "/" in repo:
                out["externalReferences"] = [{"type": "distribution", "url": f"https://huggingface.co/{repo}"}]
    if full or known["original"] and originals.record(model):
        out["components"] = [{"type": "file", "name": n, "hashes": [{"alg": "SHA-256", "content": h}]} for n, h in weights(model).items()]
    out["properties"] = [{"name": f"neuroslm:{k}", "value": str(v)} for k, v in dict(
        method=known.get("method"), reason=known.get("reason"), quantization=known.get("quant") or known.get("fixed"), layers=known.get("layers"),
        experiment=known.get("experiment"), torch=info.get("torch"), transformers=info.get("transformers"),
        **{"setting:" + k: v for k, v in settings(info).items()}).items() if v not in DEFAULT]  # fmt: skip
    if not out["properties"]:
        del out["properties"]
    about = {"task": "text-generation"}
    if family := inherited(lineage(model), "family"):
        about["architectureFamily"] = family
    if d := data_of(info):
        about["datasets"] = [{"ref": "data:" + (d[1] or d[0])}]
    out["modelCard"] = {"modelParameters": about}
    scores = [{"type": "accuracy", "value": str(t["summary"]["accuracy"]), "slice": f"{t.get('set_name') or t['set']}, "
               f"{t['summary']['cases']} questions, {', '.join(t.get('technique_names') or []) or 'plain model'}"}
              | ({"confidenceInterval": {"lowerBound": str(r[0]), "upperBound": str(r[1])}} if (r := t["summary"].get("range")) else {})
              for t in tests(model) if t["summary"].get("accuracy") is not None]  # fmt: skip
    if scores:
        out["modelCard"]["quantitativeAnalysis"] = {"performanceMetrics": scores}
    return out


def parts(model):
    item(model)
    chain = lineage(model)
    models = [component(m, n == 0) for n, m in enumerate(chain)]
    data = {d[1] or d[0]: d for m in chain if (d := data_of(made(m)))}
    files = [{"type": "data", "bom-ref": "data:" + k, "name": d[0], "data": [{"type": "dataset", "name": d[0]}]}
             | ({"hashes": [{"alg": "SHA-256", "content": d[1]}]} if d[1] else {}) for k, d in data.items()]  # fmt: skip
    needs = [{"ref": "model:" + m, "dependsOn": [*(["model:" + chain[n + 1]] if n + 1 < len(chain) else []),
              *(["data:" + (d[1] or d[0])] if (d := data_of(made(m))) else [])]} for n, m in enumerate(chain)]  # fmt: skip
    code = benchmark.commit()
    return {
        "$schema": "http://cyclonedx.org/schema/bom-1.7.schema.json", "bomFormat": "CycloneDX", "specVersion": "1.7",
        "serialNumber": f"urn:uuid:{uuid.uuid4()}", "version": 1,
        "metadata": {"timestamp": store.now(), "component": models[0], "tools": {"components": [
            {"type": "application", "name": "NeuroSLM Lab", "version": str(code["commit"] or "unknown")}]}},
        "components": [*models[1:], *files], "dependencies": needs,
    }  # fmt: skip


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["card", "parts"])
    p.add_argument("model")
    a = p.parse_args()
    sys.stdout.reconfigure(encoding="utf8")
    try:
        print(card(a.model) if a.what == "card" else json.dumps(parts(a.model), indent=2))
    except KeyError:
        raise SystemExit(f"There is no model called {a.model}") from None
