"""Design a changed model before making it: which layers, in which order, and what that would mean.

A design is text, so a person, the browser, a terminal and an agent all use the same one:
    0-11,13,12,20-47        leave out 14 to 19, and swap 12 and 13
    0-20,20,21-47           use layer 20 twice
    0-10,other@11,12-47     take layer 11 from the model called other
Sizes are calculated from the files. What happens to the answers is never calculated here. It is
taken from your own measurements, and clearly marked when it is only an expectation.
"""

import argparse
import json
import re
from collections import Counter

from . import layers, surgery
from .models import LAST, ggufs, locate, registry

ENTRY = re.compile(r"(?:(?P<model>[a-zA-Z0-9][a-zA-Z0-9_-]{0,63})@)?(?P<a>\d{1,4})(?:-(?P<b>\d{1,4}))?")
LIMIT = 400
# Settings that may differ between a model and a donor of the same shape.
FREE = {"num_hidden_layers", "layer_types", "per_layer_config", "max_position_embeddings", "torch_dtype", "dtype",
        "_name_or_path", "transformers_version", "use_cache", "max_window_layers"}  # fmt: skip
PAPERS = dict(
    painters=dict(name="Transformer Layers as Painters", url="https://arxiv.org/abs/2407.09298"),
    deeper=dict(name="The Unreasonable Ineffectiveness of the Deeper Layers", url="https://arxiv.org/abs/2403.17887"),
)


def parse(text):
    """The layers of a design in order, as (donor or None, number)."""
    out = []
    for entry in str(text).replace(" ", "").split(","):
        m = ENTRY.fullmatch(entry)
        if not m:
            raise ValueError(f"Cannot read '{entry[:40]}'. Write layers such as 0-11,13,12 or other@5")
        a, b = int(m["a"]), int(m["b"] or m["a"])
        if b < a:
            raise ValueError(f"{entry}: the first number must be the smaller one")
        out += [(m["model"], i) for i in range(a, b + 1)]
        if len(out) > LIMIT:
            raise ValueError(f"A design can have up to {LIMIT} layers")
    return out


def text(order):
    """The shortest text for a design. The opposite of parse."""
    runs = []
    for donor, i in order:
        if runs and runs[-1][0] == donor and runs[-1][2] == i - 1:
            runs[-1][2] = i
        else:
            runs.append([donor, i, i])
    return ",".join((f"{d}@" if d else "") + (f"{a}-{b}" if b > a else str(a)) for d, a, b in runs)


def fits(config, other):
    """Why a layer of another model cannot be used here, or an empty list."""
    keys = (set(config) | set(other)) - FREE
    return sorted(k for k in keys if config.get(k) != other.get(k) and not k.endswith("token_id"))


def text_config(model):
    file = locate(model) / "config.json"
    if not file.exists():
        return {}
    config = json.loads(file.read_bytes())
    return config.get("text_config", config)


def donors(model):
    """Models whose layers fit into this one."""
    mine, out = text_config(model), []
    if not mine:
        return out
    for m in registry():
        if m["id"] != model and m["ready"] and "remove_layers" in m["can"] and not fits(mine, text_config(m["id"])):
            out.append(dict(id=m["id"], name=m["name"], layers=m["layers"], experiment=m["experiment"]))
    return out


def item(model):
    found = next((m for m in registry() if m["id"] == model), None)
    if not found:
        raise KeyError(model)
    return found


def look(model):
    """The layers of any model on this computer, also of a GGUF file on another drive."""
    return layers.describe(locate(model), ggufs(model) if item(model).get("fixed") == "gguf" else ())


def layer_types(model):
    return text_config(model).get("layer_types")


def refusal(model, order):
    """Why this design cannot be built, or nothing."""
    about = item(model)
    if order == [(None, i) for i in range(about["layers"] or 0)]:
        return None
    if "remove_layers" not in about["can"]:
        reason = "It is a compressed copy, so start from the original" if about.get("fixed") else (
            about.get("cannot") or {}).get("remove_layers", "They share information. Switch them off instead")  # fmt: skip
        return f"The layers of this model cannot be deleted, moved or repeated. {reason}."
    known = {d["id"] for d in donors(model)} if any(d for d, _ in order) else set()
    for donor in sorted({d for d, _ in order if d} - known):
        return f"Layers of {donor} do not fit into {model}. The shapes or settings differ."
    if (about.get("family") or "").startswith("gemma4"):
        donor, i = order[-1]
        kinds = layer_types(donor or model)
        if kinds and kinds[i] != "full_attention":
            return LAST + "."
    return None


def check(model, order):
    """Refuse a design that cannot be built, and say why."""
    if not order:
        raise ValueError("Keep at least one layer")
    tops = {d: item(d or model)["layers"] or 0 for d in {d for d, _ in order}}
    for donor, i in order:
        if i >= tops[donor]:
            raise ValueError(f"{donor or model} has layers 0 to {tops[donor] - 1}")
    if why := refusal(model, order):
        raise ValueError(why)


def width(layer, part):
    """How many numbers this layer remembers for every token of the conversation."""
    found = next((t for t in layer["tensors"] if re.search(rf"(?:{part}_proj|attn_{part})\.weight$", t["name"])), None)
    if not found:
        return None
    return found["shape"][0] if len(found["shape"]) == 2 and found["shape"][1] > 1 else None


def remembered(layer, config, tokens):
    """Bytes of attention memory (KV cache, 16-bit) one layer needs for a conversation this long."""
    if layer["borrows"]:
        return 0
    k = width(layer, "k")
    if k is None:
        return 0
    window = config.get("sliding_window")
    held = min(tokens, window) if layer["type"] == "sliding_attention" and window else tokens
    return (k + (width(layer, "v") or k)) * 2 * held


def totals(rows, off, outside, config, tokens):
    """Size, work and memory of a list of layers. Switched-off parts still take their space."""
    quiet = Counter()
    for name in off:
        kind, i = name.split(":")
        quiet[(kind, int(i))] += 1
    inside = sum(r["bytes"] for r in rows)
    table = sum(t["bytes"] for t in outside if t["part"] == "Per-layer lookup table")
    fixed = sum(t["bytes"] for t in outside) - table
    head = max((t["parameters"] for t in outside if t["part"] in ("Output head", "Token embeddings")), default=0)
    return dict(
        layers=len(rows), parameters=sum(r["parameters"] for r in rows) + sum(t["parameters"] for t in outside),
        bytes=inside + fixed + table, core=inside + fixed, work=sum(r["parameters"] for r in rows) + head,
        cache=sum(remembered(r, config, tokens) for r in rows),
        full=sum(r["type"] == "full_attention" for r in rows), silenced=len(quiet),
    )  # fmt: skip


def scans(model, experiment=None):
    """The newest measurement of every single part of this model, from the lab's own studies."""
    from . import index

    known = {}
    for s in reversed(index.studies(model)):
        if s.get("scan") and not s.get("off") and s.get("status") == "complete":
            for r in s["rows"]:
                known[r["part"]] = dict(r, own_texts=s.get("own_texts"), created=s["created"])
    return known


def expectations(order, off, count, before, after, known, sliding):
    """Plain statements about a design. `basis` says where each one comes from."""
    out = []

    def say(level, title, detail, basis, paper=None):
        out.append(dict(level=level, title=title, detail=detail, basis=basis, paper=PAPERS.get(paper)))

    own = [i for d, i in order if d is None]
    gone = sorted(set(range(count)) - set(own))
    repeated = sorted(i for i, n in Counter(own).items() if n > 1)
    borrowed = [(d, i) for d, i in order if d]
    firsts = list(dict.fromkeys(own))
    moved = firsts != sorted(firsts)
    silent = [x for x in off]
    if gone or silent:
        parts = [f"layer:{i}" for i in gone] + silent
        have = [known[p] for p in parts if p in known]
        missing = [p for p in parts if p not in known]
        if have:
            together = 1.0
            for r in have:
                together *= r["agreement"]
            worst = min(have, key=lambda r: r["agreement"])
            level = "ok" if together >= 0.95 else "note" if together >= 0.8 else "problem"
            say(level, f"Expect the same next word in roughly {together:.0%} of places, or less",
                f"Multiplied from {len(have)} measured on their own. The most important one is "
                f"{worst['part'].replace(':', ' ')} ({worst['agreement']:.0%} without it). Parts can depend on each "
                "other, so measure the design itself.", "expectation from your scans")  # fmt: skip
        if missing:
            say("note", f"{len(missing)} of these parts were never measured",
                "Try every layer in turn first. It takes one run and shows which layers matter for your texts.",
                "missing measurement")  # fmt: skip
    edge = [i for i in gone if i < 3 or i == count - 1]
    if edge:
        say("problem", f"Layer {', '.join(map(str, edge))} is at the edge of the model",
            "Published tests on Llama 2 found that skipping the first layers breaks a model, while middle layers are "
            "much safer to skip. The very last layer also differs strongly from the others.", "published research",
            "painters" if min(edge) < 3 else "deeper")  # fmt: skip
    if len(gone) > count * 0.25:
        say("note", f"This removes {len(gone) / count:.0%} of the layers",
            "In published tests, scores on question sets often held until a point and then fell suddenly. A small "
            "amount of training after the cut helped. Reasoning and maths suffered from any cut.",
            "published research", "deeper")  # fmt: skip
    if repeated:
        say("note", f"Layer {', '.join(map(str, repeated))} is used more than once",
            "This adds size and time. In published tests, repeating one middle layer many times was the most harmful "
            "change of all. Without training afterwards, do not expect better answers.", "published research",
            "painters")  # fmt: skip
    if moved:
        say("note", "The layers are in a new order",
            "Published tests found that changing the order of middle layers hurts gradually, not at once. It does not "
            "make a model smaller or faster.", "published research", "painters")  # fmt: skip
    if borrowed:
        names = ", ".join(sorted({d for d, _ in borrowed}))
        say("note", f"{len(borrowed)} from another model ({names})",
            "The shapes fit. Whether the layers understand each other can only be measured after the model is made.",
            "needs a test")  # fmt: skip
    if sliding and before["full"] and not after["full"]:
        say("problem", "No layer can see the whole conversation any more",
            f"Every full-attention layer is gone. The others only look back {sliding:,} tokens.",
            "calculated from the model's settings")  # fmt: skip
    elif after["full"] < before["full"]:
        say("note", f"{before['full'] - after['full']} of {before['full']} full-attention layers are gone",
            "These are the layers that can see far back. Test with long prompts.",
            "calculated from the model's settings")  # fmt: skip
    if silent and not gone and after["bytes"] == before["bytes"]:
        say("ok", "Switching off does not make the model smaller",
            "The parts stay in the file and are skipped. Use it to find out what matters.", "how it works")
    if not out:
        say("ok", "Nothing is changed yet", "Click a layer, drag it, or switch part of it off.", "how it works")
    return out


def estimate(model, design="", off=(), tokens=8192):
    """Before and after, in numbers, with what to expect. Reads file headers only."""
    about = item(model)
    seen = look(model)
    rows = {i["index"]: i for i in seen["layers"]}
    count = about["layers"] or len(rows)
    start = [(None, i) for i in range(count)]
    order = parse(design) if design else start
    surgery.check(off)
    for donor, i in order:
        if donor and donor not in {d["id"] for d in donors(model)}:
            raise ValueError(refusal(model, order) or f"Layers of {donor} do not fit into {model}")
        if not donor and i not in rows:
            raise ValueError(f"{model} has layers 0 to {count - 1}")
    if any(int(x.split(":")[1]) >= len(order) for x in off):
        raise ValueError(f"This design has layers 0 to {len(order) - 1}")
    other = {d: {i["index"]: i for i in look(d)["layers"]} for d in {d for d, _ in order if d}}
    picked = [(other[d] if d else rows)[i] for d, i in order]
    config, outside = seen["config"], seen["outside"]
    before = totals(list(rows.values()), (), outside, config, tokens)
    after = totals(picked, off, outside, config, tokens)
    for t in (before, after):
        share = t["core"] / before["core"] if before["core"] else 1
        t["memory_mb"] = {k: round(v * share) for k, v in (about.get("memory_mb") or {}).items()}
        t["speed"] = round(before["work"] / t["work"], 3) if t["work"] else None
    # Switched-off parts are numbered in the new design. Measurements use the original numbers.
    named = []
    for x in off:
        kind, i = x.split(":")
        donor, was = order[int(i)]
        if donor is None:
            named.append(f"{kind}:{was}")
    notes = expectations(order, named, count, before, after, scans(model), config.get("sliding_window"))
    return dict(model=model, design=text(order), changed=order != start, blocked=refusal(model, order), tokens=tokens, before=before, after=after,
                notes=notes)  # fmt: skip


def statistics(model, index):
    """Facts about the numbers inside one layer: spread, outliers, and what rounding would cost."""
    import torch
    from safetensors import safe_open

    folder, out = locate(model), []
    if not any(folder.glob("*.safetensors")):
        raise ValueError("The numbers of a GGUF file are packed. Look at the original model instead")
    for file in sorted(folder.glob("*.safetensors")):
        with safe_open(file, "pt") as f:
            for name in f.keys():  # noqa: SIM118 - safe_open is not a dictionary.
                m = re.search(r"layers\.(\d+)\.", name)
                if not m or int(m[1]) != index or "vision" in name or "audio" in name or layers.EXTRA.search(name):
                    continue
                t = f.get_tensor(name)
                if t.dim() != 2 or not t.is_floating_point() or t.shape[1] < 2:
                    continue
                t = t.float()
                spread = float(t.std())
                limit = 6 * spread or 1
                size = t.abs()
                row = dict(name=name, part=layers.part(name), shape=list(t.shape), spread=round(spread, 6),
                           largest=round(float(size.max()), 5), near_zero=round(float((size < spread / 100).float().mean()), 5),
                           outliers=round(float((size > limit).float().mean()), 7))  # fmt: skip
                for bits in (8, 4, 3):
                    row[f"error_{bits}"] = round(rounding(t, bits), 5)
                bars = torch.histc((t / (spread or 1)).clamp(-4, 4), 33, -4, 4)
                row["bars"] = [round(x, 4) for x in (bars / bars.max()).tolist()]
                out.append(row)
    if not out:
        raise KeyError(f"layer {index}")
    return out


def rounding(t, bits, group=32):
    """Relative error when every 32 numbers share one scale. A simple method, for comparing layers."""
    usable = t.shape[1] - t.shape[1] % group
    if not usable:
        return 0.0
    blocks = t[:, :usable].reshape(-1, group)
    top = 2 ** (bits - 1) - 1
    scale = blocks.abs().amax(1, keepdim=True).clamp_min(1e-12) / top
    back = (blocks / scale).round().clamp(-top, top) * scale
    return float((back - blocks).norm() / blocks.norm().clamp_min(1e-12))


def main():
    p = argparse.ArgumentParser(description="Look at a model's layers and calculate a changed design.")
    p.add_argument("model")
    p.add_argument("--design", default="", help="for example 0-11,13,12,20-47")
    p.add_argument("--off", default="", help="for example layer:3,mlp:7")
    p.add_argument("--layer", type=int, help="show facts about the numbers in one layer")
    a = p.parse_args()
    try:
        if a.layer is not None:
            print(json.dumps(statistics(a.model, a.layer), indent=1))
        else:
            print(json.dumps(estimate(a.model, a.design, [x for x in a.off.split(",") if x]), indent=1))
    except (ValueError, KeyError) as e:
        raise SystemExit(f"Stopped: {e}") from e


if __name__ == "__main__":
    main()
