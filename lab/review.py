"""What a pipeline would do, before it is started: is it valid, does it fit, how long did it take before, what appears.

Every number comes from this computer: the size of the files, the free space, the graphics card, and earlier runs.
When something is not known, it says so and does not guess.
"""

import shutil
import statistics

from . import devices, export, jobs, pipelines, store
from .models import locate, registry

ADAPTERS = ("qlora", "lora", "dora", "distill", "dpo")
QUIET = ("check", "look", "benchmark")  # They write a small report and no model.


def need(name, values, size):
    """Bytes on the drive while it works. The same rules that the pipelines check when they start."""
    if name in ADAPTERS or name in QUIET:
        return 0
    if name == "quantize":
        return round(size * 0.6)
    if name == "gguf":  # A 16-bit file is made first and deleted at the end.
        return export.room(size, values.get("quant") or "Q4_K_M")
    if name == "format":  # Some tools write the whole model once more on the way.
        return size * (3 if values.get("format") == "gguf" else 2)
    if name == "handover" and not values.get("with-model"):
        return 0
    return round(size * 1.05)


def weigh(model):
    folder = locate(model["id"])
    return sum(f.stat().st_size for f in folder.glob("*") if f.is_file()) if folder.is_dir() else model["bytes"]


def history(name, model):
    """How long this took before, from the finished jobs of this lab."""
    done = [j for j in jobs.listing(limit=400) if j["pipeline"] == name and j["status"] == "complete" and j.get("seconds")]
    same = [j for j in done if j["values"].get("model") == model]
    rows = same or done
    if not rows:
        return None
    return dict(runs=len(rows), seconds=round(statistics.median(j["seconds"] for j in rows)), same_model=bool(same))


def weight(name, values):
    """The precision the model has in graphics memory during this work, or nothing when it stays in normal memory."""
    if not pipelines.BY_ID[name]["gpu"] or name in ("gguf", "format", "handover", "onnx"):
        return None
    if name in ("qlora", "quantize", "distill", "dpo"):
        return "nf4" if name == "qlora" else values.get("precision") or "nf4"
    return "nf4" if name == "prune" else "bf16"


def look(name, values, experiment):
    """`stop` is a sentence when it cannot start. `checks` are facts, each ok, note or stop."""
    spec = pipelines.BY_ID.get(name)
    if not spec:
        raise ValueError(f"Unknown pipeline: {name}")
    stop, line, checks = None, None, []
    try:
        _, args = pipelines.command(name, values, experiment)
        line = args[2:]
        checks.append(dict(state="ok", title="The settings are complete", text="Every setting has an allowed value, and this model can do this work."))
    except (ValueError, KeyError) as e:
        stop = str(e.args[0]) if isinstance(e, ValueError) else "A file or model in these settings is not there any more"
        checks.append(dict(state="stop", title="Something has to be corrected first", text=stop.rstrip(".") + "."))
    model = next((m for m in registry() if m["id"] == values.get("model")), None)
    out = values.get("out")
    if experiment and out and any(out in (p.name for p in (store.folder(experiment) / k).glob("*")) for k in ("models", "adapters")):
        stop = stop or f"The name {out} is already used. Choose another"
        checks.append(dict(state="stop", title="The name is taken", text=f"There is already a result called {out} in this experiment. Choose another name."))
    if model:
        size = weigh(model)
        if name == "combine":  # Every expert is stored in the result.
            chosen = {values.get(k) for k in ("second", "third", "fourth")} - {model["id"]}
            size += sum(weigh(m) for m in registry() if m["id"] in chosen)
        wanted, free = need(name, values, size), shutil.disk_usage(store.folder(experiment) if experiment else locate(model["id"]).parent).free
        gb = 2**30
        if wanted:
            short = wanted + 2 * gb > free
            checks.append(dict(state="stop" if short else "ok", title="Space on the drive", text=f"It can need up to {amount(wanted)} while it works. {free / gb:.0f} GB is free"
                               + (", and 2 GB must stay free. Remove something first." if short else ".")))  # fmt: skip
            if short:
                stop = stop or "There is not enough space on the drive"
        else:
            checks.append(dict(state="ok", title="Space on the drive", text=f"The result is small. {free / gb:.0f} GB is free."))
        precision = weight(name, values)
        card = max(devices.nvidia(), key=lambda g: g["total_mb"], default=None)
        mb = (model.get("memory_mb") or {}).get(precision or "")
        if not precision:
            checks.append(dict(state="ok", title="Graphics card", text="This work runs mostly in normal memory, so the size of your graphics card does not limit it."))
        elif card and mb:
            tight, trains = mb > card["total_mb"] * 0.9, spec["group"] == "Train"
            text = f"The model alone takes about {amount(mb * 2**20)} of the {card['total_mb'] / 1024:.0f} GB on your {card['name']}"
            if tight:
                text += ". That is too much to work comfortably. Parts would move to normal memory, which is very slow, or it stops with an error."
            else:
                text += (". Training needs more on top, depending on the length of your examples and the rank." if trains else ".")
            checks.append(dict(state="note" if tight else "ok", title="Graphics card", text=text))
        else:
            checks.append(dict(state="note", title="Graphics card", text="The lab does not know how much graphics memory this needs."))
    before = history(name, values.get("model"))
    if before:
        checks.append(dict(state="ok", title="Time", text=f"{'The same work on this model' if before['same_model'] else 'This work on other models'} took about {spell(before['seconds'])} "
                           f"({before['runs']} earlier {'run' if before['runs'] == 1 else 'runs'} on this computer). Other settings or data change that."))  # fmt: skip
    else:
        checks.append(dict(state="note", title="Time", text="This was never finished on this computer, so there is no time to go by. You can watch the progress and stop it at any moment."))
    waiting = sum(j["status"] in ("queued", "running") for j in jobs.listing(limit=400) if j.get("lane", "model") == "model")
    if waiting:
        checks.append(dict(state="note", title="Queue", text=f"{waiting} other {'job is' if waiting == 1 else 'jobs are'} waiting or running. This one starts after them."))
    steps = [s.strip().rstrip(".") for s in spec["steps"].split(",")]
    return dict(stop=stop, checks=checks, steps=[s[0].upper() + s[1:] for s in steps if s], makes=spec["makes"],
                kind="adapter" if name in ADAPTERS else "report" if name in QUIET else "folder" if name == "handover" else "model", command=line)  # fmt: skip


def amount(size):
    """A size in the unit that reads best."""
    return f"{size / 2**30:.1f} GB" if size >= 2**30 / 10 else f"{max(1, round(size / 2**20))} MB"


def spell(seconds):
    if seconds < 90:
        return f"{round(seconds)} seconds"
    if seconds < 5400:
        return f"{round(seconds / 60)} minutes"
    return f"{seconds / 3600:.1f} hours"
