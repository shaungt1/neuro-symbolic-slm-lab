"""What a pipeline would do, before it is started: is it valid, does it fit, how long did it take before, what appears.

Every number comes from this computer: the size of the files, the free space, the graphics card, and earlier runs.
When something is not known, it says so and does not guess.
"""

import shutil
import statistics

from . import benchmark, devices, export, jobs, metrics, pipelines, store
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


def tests(items, experiment):
    """The same for a plan of tests: may they start, how sure will the score be, does it fit, how long will it take."""
    about, models, stop, lines, checks = store.load(experiment), {m["id"]: m for m in registry()}, None, [], []

    def say(state, title, text):
        checks.append(dict(state=state, title=title, text=text))

    try:
        for v in items:
            lines.append(pipelines.command("benchmark", v, experiment)[1][2:])
        say("ok", "The settings are complete", "Every model and every question set can be used for a test.")
    except (ValueError, KeyError) as e:
        stop = str(e.args[0]) if isinstance(e, ValueError) else "A model or file in these settings is not there any more"
        say("stop", "Something has to be corrected first", stop.rstrip(".") + ".")
    sets, known = {}, {s["id"]: s for s in pipelines.sets_of(about)}
    for rid in dict.fromkeys(v.get("set") for v in items):
        if rid not in known:
            continue
        try:
            found = benchmark.look_at(experiment, rid, 0)
        except (ValueError, KeyError, OSError) as e:
            stop = stop or f"{known[rid]['name']}: {e.args[0] if e.args else e}"
            say("stop", "The questions cannot be read", f"{known[rid]['name']}: {e.args[0] if e.args else e}.")
            continue
        sets[rid] = found
        name, n = known[rid]["name"], found["count"]
        if not n:
            stop = stop or f"{name} has no questions"
            say("stop", "No questions", f"{name} is empty.")
            continue
        if found["draft"]:
            allowed = all(v.get("allow-draft") for v in items if v.get("set") == rid)
            say("note" if allowed else "stop", "Nobody has confirmed the right answers", f"{name}: the score will be labelled as a draft."
                if allowed else f"{name}: confirm them on the Data tab of the experiment, or allow a draft score below.")  # fmt: skip
            if not allowed:
                stop = stop or f"Nobody has confirmed the right answers of {name}"
        if found["split"] == "test" and not about.plan_lock:
            say("note", "This is the final test", f"{name}: starting it fixes the plan of the experiment. The report shows everything that is changed later. Run it only when you have finished building.")
        low, high = metrics.wilson(round(n / 2), n)
        gap = ((1.96 + 0.84) ** 2 * 0.1 / n) ** 0.5
        say("note" if n < 50 else "ok", "How sure the score will be",
            f"{name} has {n} {'question' if n == 1 else 'questions'}. A score of about 50% would then mean: the true share is probably between {low:.0%} and {high:.0%}. "
            + (f"Between two tests, a difference of less than about {gap * 100:.0f} points would probably stay undecided, if one answer in ten changes." if gap < 0.6 else "That is far too few to compare two models."))  # fmt: skip
    for (ident, precision) in dict.fromkeys((v.get("model"), v.get("precision") or "bf16") for v in items):
        model = models.get(ident)
        mb, card = model and (model.get("memory_mb") or {}).get(precision), max(devices.nvidia(), key=lambda g: g["total_mb"], default=None)
        if not model:
            continue
        if not mb or not card:
            say("note", "Graphics card", f"The lab does not know how much graphics memory {model['name']} needs." if card else "No NVIDIA graphics card was found. The model runs on the processor, which is slow.")
        elif mb > card["total_mb"] * 0.9:
            say("note", "Graphics card", f"{model['name']} takes about {amount(mb * 2**20)}, and your {card['name']} has {card['total_mb'] / 1024:.0f} GB. Parts will move to normal memory, and every answer will be slow.")
        else:
            say("ok", "Graphics card", f"{model['name']} takes about {amount(mb * 2**20)} of the {card['total_mb'] / 1024:.0f} GB on your {card['name']}.")
    total, answers, unknown = duration(items, sets, experiment)
    if total:
        say("ok", "Time", f"About {spell(total)} for {answers} answers, going by earlier tests in this experiment."
            + (f" {unknown} of the tests have never run here and are not counted." if unknown else ""))  # fmt: skip
    else:
        say("note", "Time", "These models were not tested in this experiment yet, so there is no time to go by. You see the progress as soon as it runs, and can stop it.")
    if waiting := sum(j["status"] in ("queued", "running") for j in jobs.listing(limit=400) if j.get("lane", "model") == "model"):
        say("note", "Queue", f"{waiting} other {'job is' if waiting == 1 else 'jobs are'} waiting or running. This starts after them.")
    return dict(stop=stop, checks=checks, commands=lines)


def duration(items, sets, experiment):
    """(seconds, answers counted, tests without an earlier time). Uses the median answer time of earlier tests of the same model."""
    before = {}
    for t in benchmark.listing(experiment):
        speed = (t.get("summary") or {}).get("performance")
        if speed:
            key = (t["model"], (t.get("target") or {}).get("precision"))
            before.setdefault(key, []).append((speed["latency_ms_median"], t.get("load_ms") or 0))
    offered, total, answers, unknown = benchmark.controls(store.load(experiment)), 0, 0, 0
    for v in items:
        n = (sets.get(v.get("set")) or {}).get("count") or 0
        if v.get("model") in offered:
            continue
        if found := before.get((v.get("model"), v.get("precision") or "bf16")):
            total += (statistics.median(x[0] for x in found) * n + statistics.median(x[1] for x in found)) / 1000
            answers += n
        else:
            unknown += 1
    return total, answers, unknown


def amount(size):
    """A size in the unit that reads best."""
    return f"{size / 2**30:.1f} GB" if size >= 2**30 / 10 else f"{max(1, round(size / 2**20))} MB"


def spell(seconds):
    if seconds < 90:
        return f"{round(seconds)} seconds"
    if seconds < 5400:
        return f"{round(seconds / 60)} minutes"
    return f"{seconds / 3600:.1f} hours"
