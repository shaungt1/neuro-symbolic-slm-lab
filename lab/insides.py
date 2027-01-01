"""Deeper than a layer: its channels and heads, and what a pipeline changed compared with the model before.

Nothing here loads a model or uses the graphics card. One layer is read from disk at a time, so a page
can ask for layer after layer, show each answer as it comes, and stop whenever it likes.
"""

import json
import re
import threading
from functools import lru_cache

from . import layers, workbench
from .models import locate, manifest

# Reading weights is heavy on the disk and on memory, so one layer is read at a time.
READING = threading.Lock()
PARTS = {"Attention": "attention", "Feed-forward": "mlp"}
PLACE = re.compile(r"^(?:.*\.)?layers\.(\d+)\.")


def loaded(name):
    """A tensor of a part that the lab leaves out, such as vision, is never compared."""
    return "not loaded" not in layers.part(name)


@lru_cache(64)
def index(folder, stamp):
    """{layer: {short name: (file, full name)}} of a folder with safetensors."""
    out = {}
    for file in sorted(folder.glob("*.safetensors")):
        for t in _names(file):
            m = PLACE.match(t)
            if m and loaded(t) and not layers.EXTRA.search(t):
                out.setdefault(int(m[1]), {})[t[m.end():]] = (file, t)
    return out


def _names(file):
    import struct

    with file.open("rb") as f:
        return [n for n in json.loads(f.read(struct.unpack("<Q", f.read(8))[0])) if n != "__metadata__"]


def stamp(folder):
    return max((f.stat().st_mtime_ns for f in folder.glob("*.safetensors")), default=0)


def where(folder):
    return index(folder, stamp(folder))


def fetch(places, short):
    from safetensors import safe_open

    file, name = places[short]
    with safe_open(file, "pt") as f:
        return f.get_tensor(name)


def weight_rank(up, gate, down):
    """How strong each feed-forward channel is, by the size of its numbers. The prune pipeline uses this too."""
    return up.float().norm(dim=1) * gate.float().norm(dim=1) * down.float().norm(dim=0)


def cut_width(old, fraction):
    """The width that is left. Compressed files pack rows in groups of 256, so the width stays a multiple of it."""
    block = 256 if old % 256 == 0 else 1
    width = round(old * (1 - fraction) / block) * block
    if not 0 < width < old:
        raise ValueError(f"This share leaves {width} of {old} channels. Choose another share")
    return width


def record(model):
    """What the prune pipeline wrote down about this model: {layer: channels it removed or silenced}."""
    file = locate(model) / "pruning.json"
    rows = json.loads(file.read_bytes()) if file.exists() else []
    return {r["layer"]: r for r in rows if "removed" in r and "layer" in r}


def closed(model):
    about = workbench.item(model)
    if about.get("fixed"):
        return "This file is compressed, so its numbers are packed together. Open the model it was made from"
    return None


def units(model, number):
    """The channels and heads of one layer with the strength of each, from the size of their numbers."""
    if why := closed(model):
        raise ValueError(why)
    folder = locate(model)
    return _units(folder, stamp(folder), model, number)


@lru_cache(512)
def _units(folder, at, model, number):
    places = index(folder, at).get(number)
    if not places:
        raise KeyError(f"layer {number}")
    config = workbench.text_config(model)
    out = dict(layer=number, channels=None, heads=None, basis="size of the numbers")
    need = [f"mlp.{p}_proj.weight" for p in ("up", "gate", "down")]
    with READING:
        if all(n in places for n in need):
            rank = weight_rank(*(fetch(places, n) for n in need))
            mean = float(rank.mean()) or 1
            past = record(model).get(number)
            made = manifest(folder)
            quiet = past["removed"] if past and made.get("masked") else []
            out["channels"] = dict(count=len(rank), scores=[round(x, 3) for x in (rank / mean).tolist()], silenced=quiet)
        name, count = "self_attn.o_proj.weight", config.get("num_attention_heads") or 0
        if name in places and count:
            t = fetch(places, name).float()
            if t.shape[1] % count == 0:
                size = t.reshape(t.shape[0], count, -1).norm(dim=(0, 2))
                mean = float(size.mean()) or 1
                out["heads"] = dict(count=count, width=t.shape[1] // count, scores=[round(x, 3) for x in (size / mean).tolist()])
    return out


def cut(model, fraction):
    """What pruning this share would remove, from the shapes alone. The prune pipeline works out the same width."""
    if not 0 < fraction < 1:
        raise ValueError("The share must be between 0 and 100 percent")
    seen = workbench.look(model)
    old = workbench.text_config(model).get("intermediate_size")
    if not isinstance(old, int):
        raise ValueError("The layers of this model have different widths, so the lab cannot cut them evenly")
    width = cut_width(old, fraction)
    rows = [t for layer in seen["layers"] for t in layer["tensors"]
            if re.search(r"mlp\.(up|gate|down)_proj\.weight$", t["name"])]  # fmt: skip
    if not rows:
        raise ValueError("This model has no plain feed-forward part to cut")
    whole = size(seen)["parameters"]
    gone = sum(t["parameters"] * (1 - width / old) for t in rows)
    bytes_ = sum(t["bytes"] * (1 - width / old) for t in rows)
    return dict(before=old, after=width, layers=len(seen["layers"]), parameters=round(gone), bytes=round(bytes_),
                share=gone / whole if whole else 0)  # fmt: skip


def origins(model, count, base_count):
    """Where each layer came from: (another model or None, its number there). None when it was not written down."""
    info = manifest(locate(model))
    if info.get("design"):
        return workbench.parse(info["design"])
    gone = set(info.get("removed_layers") or ())
    order = [(None, i) for i in range(base_count) if i not in gone]
    return order if len(order) == count else None


def bits(layer):
    """The average number of bits for each weight, from the size on disk."""
    big = [t for t in layer["tensors"] if len(t["shape"]) > 1 and t["parameters"]]
    total = sum(t["parameters"] for t in big)
    return round(8 * sum(t["bytes"] for t in big) / total, 1) if total else None


def wide(layer):
    for t in layer["tensors"]:
        # A 4-bit file for PyTorch stores one long row, so its width cannot be read from the shape.
        if re.search(r"mlp\.down_proj\.weight$|ffn_down\.weight$", t["name"]) and len(t["shape"]) == 2 and t["shape"][1] > 1:
            return t["shape"][1]
    return None


def about(layer):
    return dict(index=layer["index"], bytes=layer["bytes"], parameters=layer["parameters"], bits=bits(layer),
                channels=wide(layer), type=layer["type"])  # fmt: skip


def adapter_info(name, model):
    folder = locate(name, "adapters")
    if manifest(folder).get("base") != model:
        raise ValueError(f"The adapter {name} was not made for {model}")
    return folder, json.loads((folder / "adapter_config.json").read_bytes())


def difference(model, adapter=None):
    """The model next to the one it was made from, or next to itself with an adapter. Reads file headers only."""
    here = workbench.look(model)
    made = manifest(locate(model))
    if adapter:
        folder, config = adapter_info(adapter, model)
        info = manifest(folder)
        touched = set(where(folder))
        rows = [dict(before=about(x), after=about(x), donor=None, off=[], silenced=0, touched=x["index"] in touched) for x in here["layers"]]
        return dict(model=model, base=model, adapter=adapter, method=info.get("method"), reason=info.get("reason"), created=info.get("created"),
                    measurable=None if not closed(model) else closed(model), rows=rows, removed=[],
                    before=size(here), after=dict(size(here), bytes=size(here)["bytes"] + sum(f.stat().st_size for f in folder.glob("*.safetensors"))),
                    detail=f"rank {config.get('r')}" + (", with DoRA" if config.get("use_dora") else ""))  # fmt: skip
    base = made.get("base")
    if not base or base == model:
        raise ValueError("This is an original. Nothing was changed in it, so there is nothing to compare")
    if not locate(base).exists():
        raise ValueError(f"It was made from {base}, which is not on this computer any more")
    old = workbench.look(base)
    order = origins(model, len(here["layers"]), len(old["layers"]))
    if order is None:
        raise ValueError(f"The record of this model does not say which layers of {base} it kept")
    others = {d: {x["index"]: x for x in workbench.look(d)["layers"]} for d in {d for d, _ in order if d}}
    mine = {x["index"]: x for x in old["layers"]}
    off, past, rows = {}, record(model), []
    for x in made.get("switched_off") or ():
        kind, i = x.split(":")
        off.setdefault(int(i), []).append(kind)
    for layer, (donor, i) in zip(here["layers"], order):
        n = len(past.get(layer["index"], {}).get("removed", ()))
        rows.append(dict(before=about((others[donor] if donor else mine)[i]), after=about(layer), donor=donor,
                         off=off.get(layer["index"], []), silenced=n if made.get("masked") else 0, touched=True))  # fmt: skip
    used = {i for d, i in order if d is None}
    packed = closed(model) or (f"{base} is compressed itself, so there is nothing exact to compare with" if closed(base) else None)
    return dict(model=model, base=base, adapter=None, method=made.get("method"), reason=made.get("reason"), created=made.get("created"),
                measurable=packed, rows=rows, removed=[about(mine[i]) for i in sorted(set(mine) - used)],
                before=size(old), after=size(here), detail="")  # fmt: skip


def size(seen):
    """Without the parts for pictures and sound, which the lab does not use and some formats leave out."""
    parts = [p for p in seen["parts"] if "not loaded" not in p["name"]]
    return dict(layers=len(seen["layers"]), parameters=sum(p["parameters"] for p in parts), bytes=sum(p["bytes"] for p in parts))


def moved(model, number, adapter=None):
    """How far the numbers of one layer moved. Reads that layer, and the one it came from, from disk."""
    if why := closed(model):
        raise ValueError(why)
    folder = locate(model)
    if adapter:
        side, config = adapter_info(adapter, model)
        with READING:
            return _adapted(folder, stamp(folder), side, stamp(side), json.dumps(config), number)
    info = manifest(folder)
    base = info.get("base")
    if not base:
        raise ValueError("This is an original. There is nothing to compare")
    if why := closed(base):
        raise ValueError(why)
    here, there = where(folder), where(locate(base))
    order = origins(model, len(here), len(there))
    if order is None or not 0 <= number < len(order):
        raise KeyError(f"layer {number}")
    donor, i = order[number]
    other = locate(donor or base)
    past = record(model).get(number, {}).get("removed", []) if not info.get("masked") else []
    with READING:
        return _moved(folder, stamp(folder), other, stamp(other), number, i, tuple(past))


def summary(number, rows):
    """Per tensor, and for attention, feed-forward and the whole layer: size of the change over size before."""
    out = dict(layer=number, tensors=[], attention=None, mlp=None, whole=None)
    sums = {}
    for name, part, change, before, shape in rows:
        out["tensors"].append(dict(name=name, part=part, change=round((change / before) ** 0.5, 6) if before else None, shape=shape))
        for key in ("whole", PARTS.get(part)):
            if key:
                a, b = sums.get(key, (0, 0))
                sums[key] = (a + change, b + before)
    for key, (a, b) in sums.items():
        out[key] = round((a / b) ** 0.5, 6) if b else None
    return out


@lru_cache(2048)
def _moved(folder, at, other, was, number, i, removed):
    import torch

    new, old = index(folder, at)[number], index(other, was)[i]
    rows = []
    for name in sorted(set(new) & set(old)):
        b = fetch(new, name)
        if b.dim() < 2 or not b.is_floating_point():
            continue
        a, b = fetch(old, name).float(), b.float()
        if a.shape != b.shape:
            # A pruned model is narrower. The channels that stayed are compared with themselves.
            dim = next((d for d in range(2) if a.shape[d] - b.shape[d] == len(removed)), None) if removed else None
            if dim is None or a.shape[1 - dim] != b.shape[1 - dim]:
                continue
            keep = torch.ones(a.shape[dim], dtype=torch.bool)
            keep[list(removed)] = False
            a = a.index_select(dim, keep.nonzero().flatten())
        rows.append((name, layers.part("mlp" if "mlp." in name else "self_attn" if "self_attn." in name else name),
                     float((b - a).pow(2).sum()), float(a.pow(2).sum()), list(b.shape)))  # fmt: skip
    return summary(number, rows)


@lru_cache(2048)
def _adapted(folder, at, side, was, config, number):
    """The change an adapter makes when it is merged. LoRA adds B x A. DoRA then sets the length of every row."""
    c = json.loads(config)
    if c.get("rank_pattern") or c.get("alpha_pattern"):
        raise ValueError("This adapter has a different strength for each part, which the lab cannot compare yet")
    base, extra, rows = index(folder, at).get(number), index(side, was).get(number, {}), []
    if base is None:
        raise KeyError(f"layer {number}")
    for name in sorted(n for n in extra if n.endswith("lora_A.weight")):
        stem = name[: -len(".lora_A.weight")]
        if stem + ".weight" not in base:
            continue
        w = fetch(base, stem + ".weight").float()
        a, b = fetch(extra, name).float(), fetch(extra, stem + ".lora_B.weight").float()
        rank = a.shape[0]
        new = w + (b @ a) * (c["lora_alpha"] / (rank**0.5 if c.get("use_rslora") else rank))
        length = next((extra[k] for k in (stem + ".lora_magnitude_vector", stem + ".lora_magnitude_vector.weight") if k in extra), None)
        if length:
            m = fetch({"m": length}, "m").float()
            new = new * (m / new.norm(dim=1).clamp_min(1e-12)).unsqueeze(1)
        rows.append((stem + ".weight", layers.part(stem), float((new - w).pow(2).sum()), float(w.pow(2).sum()), list(w.shape)))
    # Parts without an adapter did not change, and still belong to the size of the layer.
    seen = {r[0] for r in rows}
    for name in sorted(set(base) - seen):
        t = fetch(base, name)
        if t.dim() == 2 and t.is_floating_point():
            rows.append((name, layers.part(name), 0.0, float(t.float().pow(2).sum()), list(t.shape)))
    return summary(number, rows)


