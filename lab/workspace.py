"""What the UI and agents can do with an experiment: files, documents, readiness and packages."""

import io
import json
import re
import shutil
import uuid
import zipfile
from pathlib import Path, PurePosixPath

from . import capabilities, designs, grading, paths, resources, store
from .paths import STATE

TOKEN = r"[a-f0-9]{32}"
TEXT = {".md", ".txt", ".csv", ".json", ".jsonl", ".yaml", ".yml", ".html", ".sql", ".graphml"}
SEEN = {".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
        ".webp": "image/webp"}  # fmt: skip


# --- Experiments and their capabilities


def adopt(kind, taken, name="", experiment=None):
    """A new capability of this kind with the kind's default settings.

    An experiment starts with none of the lab's shared kinds. Choosing one for an experiment is
    itself the act of handing it over, so it is written into that experiment's own file and nothing
    is ever offered without a record. Its own kinds need no handing over: they are already its own.
    """
    spec = capabilities.specs(experiment).get(kind) if experiment is not None else capabilities.KINDS.get(kind)
    if not spec and experiment is not None and kind in capabilities.KINDS:
        spec = capabilities.KINDS[kind]  # A shared kind this experiment has not been handed yet.
    if not spec:
        raise ValueError(f"Unknown kind of capability: {kind}")
    settings = {s["name"]: s["default"] for s in spec["settings"] if "default" in s}
    return store.Capability(id=store.unique((name or kind).lower(), taken), kind=kind,
                            name=name or spec["name"], settings=settings)  # fmt: skip


def create(**fields):
    """A new experiment. Capabilities are given as kinds."""
    chosen = {}
    for kind in dict.fromkeys(fields.pop("capabilities", [])):
        c = adopt(kind, chosen)
        chosen[c.id] = c.model_dump()
    return store.create(**fields, capabilities=list(chosen.values()))


def extend(key, kind, name=""):
    """Add a capability to an experiment, recording the handover if it is one of the lab's own."""
    with store.guard:
        e = store.load(key)
        e.capabilities.append(adopt(kind, {c.id for c in e.capabilities}, name, e))
        if kind in capabilities.KINDS and kind not in e.allowed:
            e.allowed = sorted(e.allowed + [kind])  # Written down, so nothing is offered in silence.
        return store.save(e).capabilities[-1]


def checked(experiment, c):
    """Refuse a capability that points at something that is not there, or not of the right kind."""
    from . import framework, pipelines, stages

    capabilities.validate(c, experiment)
    held = {r.id: r for r in experiment.resources}
    spec = capabilities.spec_for(c.kind, experiment)
    for role, rid in c.uses.items():
        want = next(n["kind"] for n in spec["needs"] if n["role"] == role)
        if rid not in held or held[rid].kind != want:
            raise ValueError(f"{c.name}: choose a {resources.KINDS[want]['name'].lower()} of this experiment")
    if len({x.id for x in c.extras}) < len(c.extras):
        raise ValueError(f"{c.name}: two added parts have the same id")
    for x in c.extras:
        if x.type == "resource" and x.value and x.value not in held:
            raise ValueError(f"{c.name}: {x.name} points at a file that is not in this experiment")
    if gone := set(c.families) - set(framework.by_id("families")):
        raise ValueError(f"{c.name}: no such family: {', '.join(sorted(gone))}")
    for limit in c.limits:
        if limit.about == "training" and (gone := set(limit.values) - set(pipelines.BY_ID)):
            raise ValueError(f"{c.name}: no such way of training: {', '.join(sorted(gone))}")
    if c.training:
        way = pipelines.BY_ID.get(c.training.pipeline)
        if not way or way["group"] != "Train" or way["id"] not in stages.CHANGES:
            raise ValueError(f"{c.name}: {c.training.pipeline} is not a way of training")
        fields = {f["name"]: f for f in way["fields"] if f["name"] not in stages.OWN}
        if extra := set(c.training.values) - set(fields):
            raise ValueError(f"{way['name']}: unknown setting {', '.join(sorted(extra))}")
        for name, value in c.training.values.items():
            if fields[name]["kind"] == "data" and value and (value not in held or held[value].kind not in fields[name]["accepts"]):
                raise ValueError(f"{c.name}: {value} cannot be used for {fields[name]['label'].lower()}")
    if wrong := framework.contradictions(experiment, c):
        raise ValueError(f"{c.name}: {'. '.join(wrong)}")


def introduce(key, kind="", template="", **given):
    """Add a whole capability at once. Without a method to run it, the experiment gets one of its own to fill in."""
    from . import framework

    with store.guard:
        e = store.load(key)
        if kind:
            fresh = adopt(kind, {c.id for c in e.capabilities}, given["name"], e)
            if kind in capabilities.KINDS and kind not in e.allowed:
                e.allowed = sorted([*e.allowed, kind])
        else:
            taken = {d.id for d in e.designs} | set(capabilities.KINDS) | set(capabilities.owned(key)[0])
            design = designs.blank(framework.shapes_of(template), given["name"])
            base = designs.slug(given["name"], design.id)[:36]
            design.id = next(x for x in (base, *(f"{base}_{n}" for n in range(2, 999))) if x not in taken)
            design.simple = given.get("description", "")[:600]
            e.designs.append(design)
            store.save(e)  # The kind has to be there before a capability of it can be checked.
            e = store.load(key)
            fresh = adopt(design.id, {c.id for c in e.capabilities}, given["name"], e)
        try:
            c = store.Capability.model_validate(fresh.model_dump() | given | dict(settings=fresh.settings | given.get("settings", {})))
            checked(e, c)
        except ValueError:
            if not kind:  # Nothing half-made stays behind.
                e.designs = [d for d in e.designs if d.id != fresh.kind]
                store.save(e)
            raise
        e.capabilities.append(c)
        store.save(e)
        return c.id


def adjust(key, ident, changes):
    """Change one capability and leave the others as they are, whatever another window did meanwhile."""
    if {"id", "kind"} & set(changes):
        raise ValueError("What a capability runs on cannot be swapped. Add a new one and remove this one")
    with store.guard:
        e = store.load(key)
        found = next((c for c in e.capabilities if c.id == ident), None)
        if not found:
            raise ValueError(f"{key} has no capability called {ident}")
        new = store.Capability.model_validate(found.model_dump() | changes)
        checked(e, new)
        e.capabilities = [new if c.id == ident else c for c in e.capabilities]
        store.save(e)


def discard(key, ident):
    """Take a capability out of an experiment and out of the stages that are still open."""
    with store.guard:
        e = store.load(key)
        if not any(c.id == ident for c in e.capabilities):
            raise ValueError(f"{key} has no capability called {ident}")
        if closed := [s.name for s in e.stages if s.done and ident in s.capabilities]:
            raise ValueError(f"Used by a finished stage: {', '.join(closed)}. Reopen that stage first")
        others = [c for c in e.capabilities if c.id != ident]
        if needed := [c.name for c in others if any(x.about == "capability" and x.says != "never" and ident in x.values for x in c.limits)]:
            raise ValueError(f"{', '.join(needed)} can only work with it. Change what it needs there first")
        for c in others:  # Keeping two things apart is settled when one of them is gone.
            c.limits = [x for x in (x.model_copy(update=dict(values=[v for v in x.values if v != ident])) for x in c.limits) if x.values or x.about == "written"]
        for s in e.stages:
            s.capabilities = [x for x in s.capabilities if x != ident]
        e.capabilities = [c for c in e.capabilities if c.id != ident]
        store.save(e)


# --- Files


def attach(key, name, data, kind, *, split=None, title="", source="", made_by="", about=(), note="", marking=None):
    """Check one file and add it to an experiment. A file with errors is never added."""
    if why := resources.refuse(name):
        raise ValueError(why)
    report = resources.inspect(kind, name, data)
    if report["errors"]:
        raise ValueError(f"{name}: " + ". ".join(report["errors"][:5]))
    spec = resources.KINDS[kind]
    if spec["split"] and split not in resources.SPLITS:
        raise ValueError(f"{name}: choose what this question set is for")
    file, body = resources.clean(kind, name, data)
    with store.guard:
        experiment = store.load(key)
        overlap(experiment, kind, file, body, split)
        home = store.folder(key)
        stem, suffix = PurePosixPath(file).stem, PurePosixPath(file).suffix.lower()
        rid = store.unique(stem, {r.id for r in experiment.resources})
        path = home / spec["folder"] / (rid + suffix)
        n = 2
        while path.exists():
            path = home / spec["folder"] / f"{rid}-{n}{suffix}"
            n += 1
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
        found = store.Resource(
            id=rid, kind=kind, name=title or stem, path=path.relative_to(home).as_posix(),
            sha256=store.digest(path), bytes=len(body), added=store.now(),
            split=split if spec["split"] else None, count=report["count"], source=source,
            made_by=made_by, about=list(about), note=note, marking=marking if kind == "questions" else None,
        )  # fmt: skip
        experiment.resources.append(found)
        store.save(experiment)
    return found


def reseal(key, only=()):
    """Read an experiment's own files again and record what they now hold.

    A file of an experiment can be rewritten by a script that experiment owns. Until the lab reads
    it again it reports the file as changed outside the lab and keeps the old count, so nothing the
    script produced can be used. This checks each file exactly as an upload is checked: a file that
    no longer fits its kind is refused and left alone, and the experiment keeps the old record.

    Returns one entry per file looked at, saying what changed and why it was refused if it was.
    """
    with store.guard:
        experiment = store.load(key)
        out, touched = [], False
        for r in experiment.resources:
            if only and r.id not in only:
                continue
            path = store.locate(experiment, r)
            if not path.exists():
                out.append(dict(id=r.id, name=r.name, state="missing", why=f"{r.path} is not there"))
                continue
            body = path.read_bytes()
            digest = store.digest(path)
            if digest == r.sha256:
                out.append(dict(id=r.id, name=r.name, state="unchanged"))
                continue
            report = resources.inspect(r.kind, path.name, body)
            if report["errors"]:
                out.append(dict(id=r.id, name=r.name, state="refused", why=". ".join(report["errors"][:5])))
                continue
            # Exactly what an upload does, so a file a script wrote is held to the same standard and
            # is given the same things an uploaded one gets, such as an id for a row that has none.
            _, body = resources.clean(r.kind, path.name, body)
            path.write_bytes(body)
            was, digest = r.count, store.digest(path)
            r.sha256, r.bytes, r.count = digest, len(body), report["count"]
            touched = True
            out.append(dict(id=r.id, name=r.name, state="resealed", was=was, now=r.count))
        if touched:
            experiment.updated = store.now()
            store.save(experiment)
        return out


def overlap(experiment, kind, name, data, split=None):
    """The same question in two places makes a score meaningless, so it is refused."""
    if kind not in resources.ROWS:
        return

    def questions(file, body):
        rows = [r for _, r in resources.records(file, body)]
        return {resources.same(r["prompt"]) + "|" + resources.same(str(r.get("context", "")))
                + json.dumps(r.get("facts"), sort_keys=True) for r in rows}  # fmt: skip

    def families(file, body):
        return {str(r["family"]) for _, r in resources.records(file, body) if r.get("family")}

    mine, stories = questions(name, data), families(name, data)
    for other in experiment.of(*resources.ROWS):
        if kind != "questions" and other.kind != "questions":
            continue
        body = store.locate(experiment, other).read_bytes()
        if both := stories & families(other.path, body):
            raise ValueError(f"Family {min(both)} is also in {other.name}. Keep each family in one file")
        shared = mine & questions(other.path, body)
        if shared:
            raise ValueError(f"{len(shared)} questions are also in {other.name}. A question may be in one set only")


def receive(key, token, name, data):
    """Hold one uploaded file for review. Nothing joins the experiment yet."""
    store.folder(key)
    token = token or uuid.uuid4().hex
    if not re.fullmatch(TOKEN, token):
        raise ValueError("Invalid upload")
    folder = STATE / "uploads" / token
    folder.mkdir(parents=True, exist_ok=True)
    found, manifest = resources.unpack(name, data)
    stated = {str(f.get("path")): f for f in manifest.get("files", []) if isinstance(f, dict)}
    index = folder / "index.json"
    rows = json.loads(index.read_text("utf8")) if index.exists() else []
    for path, body in found:
        why = resources.refuse(path)
        told = stated.get(path, {})
        kind = told.get("kind") if told.get("kind") in resources.KINDS else resources.detect(path, body)
        row = dict(id=uuid.uuid4().hex, path=path, title=str(told.get("name") or PurePosixPath(path).stem)[:200],
                   kind=kind, split=told.get("split") or resources.guess_split(path), refused=why)  # fmt: skip
        if not why:
            (folder / row["id"]).write_bytes(body)
            row["report"] = resources.inspect(kind, path, body)
        rows.append(row)
    store.write(index, json.dumps(rows))
    return dict(token=token, files=rows)


def held(token):
    if not re.fullmatch(TOKEN, token):
        raise KeyError(token)
    folder = STATE / "uploads" / token
    if not (folder / "index.json").exists():
        raise KeyError(token)
    return folder, {r["id"]: r for r in json.loads((folder / "index.json").read_text("utf8"))}


def recheck(token, file, kind):
    folder, rows = held(token)
    row = rows[file]
    if row["refused"]:
        raise ValueError(row["refused"])
    return resources.inspect(kind, row["path"], (folder / file).read_bytes())


def commit(key, token, choices, source="", made_by="", vouched=""):
    """Add the confirmed files. Each one succeeds or explains why it did not."""
    folder, rows = held(token)
    added, failed = [], []
    for c in choices:
        row = rows[c["id"]]
        try:
            if row["refused"]:
                raise ValueError(row["refused"])
            added.append(attach(
                key, row["path"], (folder / row["id"]).read_bytes(), c["kind"], split=c.get("split"),
                title=c.get("title") or row["title"], source=source, made_by=made_by, about=c.get("about") or [],
                marking=row.get("marking"),
            ))  # fmt: skip
            if vouched and c["kind"] in resources.ROWS:
                added[-1] = change(key, added[-1].id, dict(reviewed_by=vouched))
        except ValueError as e:
            failed.append(dict(id=c["id"], error=str(e)))
    if not failed:
        shutil.rmtree(folder, ignore_errors=True)
    return dict(added=added, failed=failed)


def write_text(key, name, text, kind, split=None, about=()):
    """A file typed in the browser."""
    suffix = PurePosixPath(name).suffix
    file = name if suffix else name + resources.KINDS[kind]["extensions"][0]
    return attach(key, file, text.encode(), kind, split=split, title=PurePosixPath(name).stem,
                  source="Written in the lab", about=about)  # fmt: skip


def change(key, rid, changes):
    """Edit what is known about a file. Changing its text makes it unreviewed again."""
    allowed = {"name", "note", "about", "split", "reviewed_by", "source", "text", "marking", "collection", "records"}
    if extra := set(changes) - allowed:
        raise ValueError("Cannot be edited: " + ", ".join(sorted(extra)))
    with store.guard:
        experiment = store.load(key)
        r = experiment.resource(rid)
        text = changes.pop("text", None)
        if text is not None:
            path = store.locate(experiment, r)
            report = resources.inspect(r.kind, path.name, text.encode())
            if report["errors"]:
                raise ValueError(". ".join(report["errors"][:5]))
            if experiment.plan_lock and r.kind == "questions" and r.split == "test":
                raise ValueError("The final test has been opened, so its questions are fixed. Add a new set instead")
            keep = path.with_name(f"{path.stem}.{store.now()[:19].replace(':', '')}{path.suffix}")
            old = store.folder(key) / "trash" / keep.name
            old.parent.mkdir(exist_ok=True)
            shutil.copy2(path, old)
            _, body = resources.clean(r.kind, path.name, text.encode())
            path.write_bytes(body)
            r.sha256, r.bytes, r.count = store.digest(path), len(body), report["count"]
            r.reviewed_by = r.reviewed_at = ""
        if "marking" in changes:
            if r.kind != "questions":
                raise ValueError("Only a question set has a way of marking")
            changes["marking"] = store.Task(**changes["marking"]) if changes["marking"] else None
        if "records" in changes:
            changes["records"] = behind(experiment, r, changes["records"])
        for name, value in changes.items():
            setattr(r, name, value)
        if "reviewed_by" in changes:
            r.reviewed_at = store.now() if changes["reviewed_by"] else ""
        return store.save(experiment).resource(rid)


def behind(experiment, questions, link):
    """Check the records somebody wants to put behind a question set. They may never hold the answers."""
    if not link or not link.get("file"):
        return None
    from .tasks import ANSWERS, ExperimentTask

    if questions.kind != "questions":
        raise ValueError("Only a question set can have records behind it")
    link = store.Records.model_validate(link)
    held = experiment.resource(link.file)
    if link.field.split(".")[0] in ANSWERS:
        raise ValueError(f"{link.field} holds the answer. Choose the part of each row that holds the facts")
    probe, task = questions.model_copy(update=dict(records=link)), ExperimentTask(experiment)
    found = task.behind(probe)
    asked = [str(row["id"]) for row in task.read(questions.id)]
    if not (both := [x for x in asked if x in found]):
        raise ValueError(f"No row of {held.name} has the id of a question in {questions.name}"
                         + (f", or none has a part called {link.field}" if link.field else ""))  # fmt: skip
    if len(both) < len(asked):
        raise ValueError(f"{held.name} has records for {len(both)} of {len(asked)} questions. "
                         f"Missing: {', '.join(x for x in asked if x not in found)[:200]}")  # fmt: skip
    return link


def users_of(experiment, rid):
    """Everything in an experiment that would break if this file went away, by name."""
    from . import stages  # It builds on the jobs, which build on this file.

    data = lambda c: [v for v in c.training.values.values() if isinstance(v, str)] if c.training else []  # noqa: E731
    out = [c.name for c in experiment.capabilities if rid in [*c.uses.values(), *data(c),
           *(x.value for x in c.extras if x.type == "resource")]]  # fmt: skip
    out += [s.name for s in experiment.stages if rid in stages.files_of(s)]
    return out + [r.name for r in experiment.resources if r.records and r.records.file == rid]


def remove(key, rid):
    """Take a file out of an experiment. It moves to the experiment's trash folder."""
    with store.guard:
        experiment = store.load(key)
        r = experiment.resource(rid)
        if users := users_of(experiment, rid):
            raise ValueError(f"Used by {', '.join(users)}. Choose another file there first")
        home = store.folder(key)
        path = home / r.path
        if path.is_file():
            bin = home / "trash"
            bin.mkdir(exist_ok=True)
            shutil.move(path, bin / f"{store.now()[:19].replace(':', '')}-{path.name}")
        experiment.resources = [x for x in experiment.resources if x.id != rid]
        store.save(experiment)


def docx_text(data):
    """The words of a Word file, one paragraph per line."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            info = z.getinfo("word/document.xml")
            if info.file_size > 40 * 2**20:
                raise ValueError("This document is too large to show")
            xml = z.read(info).decode("utf8")
    except (KeyError, zipfile.BadZipFile) as e:
        raise ValueError("Not a readable Word file") from e
    out = []
    for p in re.findall(r"<w:p[ >].*?</w:p>", xml, re.S):
        text = "".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", p))
        head = re.search(r'<w:pStyle w:val="Heading(\d)"', p)
        out.append(("#" * int(head[1]) + " " if head and text else "") + text)
    joined = "\n\n".join(t for t in out if t.strip())
    for a, b in (("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"'), ("&apos;", "'"), ("&amp;", "&")):
        joined = joined.replace(a, b)
    return joined


def read(key, rid):
    """A file for the reader: text to render, or the bytes of a PDF or picture."""
    experiment = store.load(key)
    r = experiment.resource(rid)
    path = store.locate(experiment, r)
    suffix = path.suffix.lower()
    if suffix in SEEN:
        return dict(type=SEEN[suffix], path=path)
    if suffix in TEXT:
        data = path.read_bytes()
        return dict(type="text", format="markdown" if suffix == ".md" else suffix[1:],
                    text=data[: 4 * 2**20].decode("utf8", "replace"), cut=len(data) > 4 * 2**20)  # fmt: skip
    if suffix == ".docx":
        return dict(type="text", format="markdown", text=docx_text(path.read_bytes()), cut=False)
    return dict(type="other", path=path)


def thumbnail(key, rid, width=480):
    """The first page of a PDF, or a picture, as a small PNG. Kept in the state folder."""
    experiment = store.load(key)
    r = experiment.resource(rid)
    path = store.locate(experiment, r)
    suffix = path.suffix.lower()
    if suffix not in SEEN:
        raise KeyError(rid)
    small = STATE / "thumbnails" / f"{r.sha256[:32]}.png"
    if not small.exists():
        small.parent.mkdir(parents=True, exist_ok=True)
        if suffix == ".pdf":
            import pypdfium2

            pdf = pypdfium2.PdfDocument(path)
            page = pdf[0]
            image = page.render(scale=width / page.get_width()).to_pil()
        else:
            from PIL import Image

            image = Image.open(path)
        image = image.convert("RGB")
        image.thumbnail((width, width * 2))
        temp = small.with_suffix(f".{uuid.uuid4().hex}.tmp")
        image.save(temp, "PNG")
        temp.replace(small)
    return small


# --- Capabilities


def borrow(key, source, capability):
    """Copy a capability and its files from another experiment."""
    with store.guard:
        origin, mine = store.load(source), store.load(key)
        c = next((c for c in origin.capabilities if c.id == capability), None)
        if not c:
            raise KeyError(capability)
        if c.kind in capabilities.owned(source)[0]:
            raise ValueError(
                f"{c.name} runs on code that belongs to {source} alone. Copy the file in its "
                f"extensions folder into this experiment first, or make the kind shared."
            )
        if not capabilities.spec_for(c.kind, mine):
            raise ValueError(f"{c.name} is a kind this experiment does not allow. Add it to the allowed list first")

        def bring(rid):
            r = origin.resource(rid)
            path = store.locate(origin, r)
            same = next((x for x in store.load(key).resources if x.sha256 == r.sha256 and x.kind == r.kind), None)
            return same.id if same else attach(
                key, path.name, path.read_bytes(), r.kind, split=r.split, title=r.name,
                source=f"{source}: {r.name}", made_by=r.made_by,
            ).id  # fmt: skip

        uses = {role: bring(rid) for role, rid in c.uses.items()}
        extras = [x.model_copy(update=dict(value=bring(x.value))) if x.type == "resource" and x.value else x for x in c.extras]
        mine = store.load(key)
        # The training points at files of the other experiment, and examples are chosen on purpose, so it starts open.
        copy = c.model_copy(update=dict(id=store.unique(c.id, {x.id for x in mine.capabilities}), uses=uses, extras=extras, training=None))
        mine.capabilities.append(copy)
        store.save(mine)
        return copy


# --- What is still missing


def readiness(experiment, models):
    """Each step that this goal needs, whether it is done, and where to do it."""
    ready = {m["id"] for m in models if m["ready"]}
    goal, plugin = experiment.goal, bool(experiment.plugin)
    steps = []

    def step(label, done, why, tab, optional=False):
        steps.append(dict(label=label, done=bool(done), why=why, tab=tab, optional=optional))

    step("Say what you want to find out", experiment.question, "One sentence is enough.", "overview")
    chosen = [m for m in experiment.models if m in ready]
    gone = [m for m in experiment.models if m not in ready]
    need = 2 if goal == "compare" else 1
    step(f"Choose {'at least two models' if need > 1 else 'a model'}", len(chosen) >= need and not gone,
         f"Not on this computer: {', '.join(gone)}" if gone else "The models this experiment works with.", "models")
    sets = experiment.of("questions")
    working = [r for r in sets if r.split in ("development", "demo")]
    step("Add questions with answers", plugin or working,
         "Every score comes from these. 20 is a start, 100 or more gives firm results.", "data")
    if sets and not plugin:
        open_sets = [r.name for r in sets if not r.reviewed_by]
        step("Say whether the answers are right", not open_sets,
             f"Open for: {', '.join(open_sets)}. If you provided them and they are right, one click says so."
             if open_sets else "Every set is confirmed.", "data")
    if goal == "train":
        step("Add training examples", experiment.of("training"),
             "Examples of exactly what you want. They must be different from the test questions.", "data")
    if goal in ("capability",):
        step("Add a capability", experiment.capabilities or plugin, "What the model should be able to do.", "capabilities")
    for c in experiment.capabilities:
        lacks = capabilities.missing(experiment, c)
        if lacks:
            step(f"Finish {c.name}", False, "Needs " + "; ".join(lacks), "capabilities")
    if goal == "optimize":
        step("Choose how to make it smaller", experiment.optimizations or any(s.changes for s in experiment.stages),
             "For example quantization or pruning. You choose it in a stage. Each one makes a new copy.", "stages", True)
        step("Add calibration prompts", experiment.of("calibration"),
             "Pruning needs them. Quantization can use them.", "data", True)
    step("Plan the stages", experiment.stages,
         "Each stage is one step of the work: what is done to the model, with which data, and how it is measured.", "stages", True)
    step("Fill in the scorecard", experiment.scorecard,
         "What you measure in every stage, and what is good enough. Decide it before you see a result.", "stages", True)
    if goal != "open":
        step("Set a target", experiment.success.target is not None,
             "The score that would count as success, decided before you see results.", "overview", True)
    places = dict(model="models", data="data", capability="capabilities", optimization="stages", other="overview")
    for w in experiment.wanted:
        step(w.name, w.done, w.note or "You planned this. Mark it as done on the Overview.", places[w.kind], True)
    step("Add a final test set", plugin or any(r.split == "test" for r in sets),
         "Questions you do not look at until the end.", "data", True)
    return steps


# --- Handing work to another AI or person


def brief(key):
    """Everything someone else needs to prepare the missing files, without access to this computer."""
    e = store.load(key)
    wanted = {"questions"}
    if e.goal == "train":
        wanted.add("training")
    if e.goal == "optimize":
        wanted.add("calibration")
    lines = [
        f"# Data brief: {e.name}", "",
        "Please prepare the files described below for a test of a language model. Software checks them "
        "when they come back, and then a person reviews them.", "",
        "## The experiment", "",
        f"- **Goal:** {store.GOALS[e.goal][0]}. {store.GOALS[e.goal][1]}",
        *([f"- **What it is about:** {e.description}"] if e.description else []),
        f"- **Question to answer:** {e.question or 'Not decided yet. Ask me first.'}",
        f"- **What I expect:** {e.expectation or 'Not decided yet. Ask me first.'}",
        f"- **Models:** {', '.join(e.models) or 'Not decided yet'}", "",
    ]  # fmt: skip
    t = e.task
    lines += ["## How the model is asked and marked", "",
              f"- **Instructions given with every question:** {t.instructions or 'None yet. Suggest some.'}",
              f"- **An answer is right when:** {SCORING[t.scoring]}"]  # fmt: skip
    if t.labels:
        lines.append(f"- **Allowed answers:** {', '.join(t.labels)}")
    if t.fields:
        lines.append(f"- **Answer fields that must match:** {', '.join(t.fields)}")
    lines.append("")
    if e.capabilities:
        lines += ["## Capabilities to support", ""]
        for c in e.capabilities:
            spec = capabilities.spec_for(c.kind, e)
            if not spec:
                continue
            lines += [f"### {c.name}", "", c.description or spec["summary"], ""]
            if c.expected:
                lines += [f"Expected effect: {c.expected}", ""]
            lines += [f"Good test questions: {spec['proof']}", ""]
            for n in spec["needs"]:
                wanted.add(n["kind"])
                state = "already added" if c.uses.get(n["role"]) else "needed" if n["required"] else "optional"
                lines.append(f"- {resources.KINDS[n['kind']]['name']} ({state}): {n['why']}")
            lines.append("")
    if planned := [w for w in e.wanted if not w.done]:
        lines += ["## Still to be found or made", "",
                  *(f"- {w.name} ({w.kind}){': ' + w.note if w.note else ''}" for w in planned), ""]  # fmt: skip
    have = [r for r in e.resources if r.kind != "document"]
    if have:
        lines += ["## Already in the experiment", "", *(
            f"- {r.name}: {resources.KINDS[r.kind]['name']}, {r.count or 0} items"
            + (f", {r.split}" if r.split else "") for r in have), ""]  # fmt: skip
    lines += [
        "## Before you start", "",
        "Ask me short questions, one group at a time, until you know:", "",
        "1. what counts as a correct answer, with one right and one wrong example",
        "2. the kinds of things involved and how they are linked",
        "3. the rules, their order, their limits and their exceptions",
        "4. when the model should ask back or say that it cannot know", "",
        "## Rules for the data", "",
        "- Use only facts from my sources. Never fill a gap with a guess. List gaps in `problems.md`.",
        "- Unknown is not the same as false.",
        "- Do not hint at the answer in a question or an id.",
        "- Include every possible outcome, and cases just below, at and just above every limit.",
        "- Include facts that look relevant but belong to someone or something else.",
        "- Include pairs of questions that differ by exactly one fact.",
        "- Keep development, test and training questions about different names and facts.",
        "- Use fictional people. No real personal information.",
        "- The answers are drafts until a person has checked them.", "",
        "## Files to send back", "",
    ]  # fmt: skip
    for kind in resources.KINDS:
        if kind in wanted:
            lines.append(resources.describe(kind, "###"))
    lines.append(resources.package_help())
    return "\n".join(lines).rstrip() + "\n"


SCORING = grading.METHODS


def export(key, models=False):
    """The whole experiment as a zip. Model weights are left out because they are very large."""
    home, out = store.folder(key), io.BytesIO()
    skip = {"trash", "models", "adapters"}
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for path in sorted(home.rglob("*")):
            part = path.relative_to(home)
            if path.is_file() and part.parts[0] not in skip and not path.name.endswith(".tmp"):
                z.write(path, f"{home.name}/{part.as_posix()}")
        for kind in ("models", "adapters"):
            for note in sorted((home / kind).glob("*/model.json")) + sorted((home / kind).glob("*/experiment.json")):
                z.write(note, f"{home.name}/{note.relative_to(home).as_posix()}")
    return out.getvalue()


# --- Saved settings


def configs(key):
    out = []
    for f in sorted((store.folder(key) / "configs").glob("*.json")):
        out.append(json.loads(f.read_text("utf8")))
    return out


def save_config(key, name, pipeline, values):
    if not re.fullmatch(store.NAME, name):
        raise ValueError("Name: use letters, numbers, - and _")
    data = dict(name=name, pipeline=pipeline, values=values, saved=store.now())
    store.write(store.folder(key) / "configs" / f"{pipeline}-{name}.json", json.dumps(data, indent=2))
    return data


def drop_config(key, pipeline, name):
    if not re.fullmatch(store.NAME, name) or not re.fullmatch(store.NAME, pipeline):
        raise KeyError(name)
    path = store.folder(key) / "configs" / f"{pipeline}-{name}.json"
    if not path.exists():
        raise KeyError(name)
    path.unlink()


# --- The same steps from a terminal, for people and coding agents


def main(words=None):
    import argparse

    p = argparse.ArgumentParser(prog="./start.sh experiment", description="Create an experiment and fill it.")
    sub = p.add_subparsers(dest="action", required=True)
    sub.add_parser("list", help="every experiment")
    n = sub.add_parser("create", help="make the next experiment")
    n.add_argument("name")
    n.add_argument("--goal", choices=list(store.GOALS), default="open")
    n.add_argument("--question", default="", help="what you want to find out")
    n.add_argument("--expect", default="", help="what you think will happen")
    n.add_argument("--models", nargs="*", default=[])
    n.add_argument("--capabilities", nargs="*", default=[], help="kinds, see: ./start.sh experiment kinds")
    kk = sub.add_parser("kinds", help="capabilities an experiment can add")
    kk.add_argument("--experiment", default="", help="only what this experiment may use, its own included")
    s = sub.add_parser("show", help="what it holds and what is missing")
    a = sub.add_parser("add", help="check a file and copy it in")
    c = sub.add_parser("capability", help="add a capability")
    b = sub.add_parser("brief", help="instructions for whoever prepares the missing data")
    rs = sub.add_parser("reseal", help="read this experiment's files again after a script rewrote one")
    for x in (s, a, c, b, rs):
        x.add_argument("experiment", help="for example EXP-003")
    rs.add_argument("--only", nargs="*", default=(), help="file ids; every file when left out")
    a.add_argument("file", type=Path)
    a.add_argument("--kind", choices=list(resources.KINDS), help="found from the contents when left out")
    a.add_argument("--split", choices=list(resources.SPLITS), help="what a question set is for")
    a.add_argument("--title", default="")
    a.add_argument("--source", required=True, help="where the contents come from")
    a.add_argument("--made-by", required=True, help="who or what wrote it")
    a.add_argument("--about", nargs="*", default=[], help="models a document describes")
    c.add_argument("kind", help="see: ./start.sh experiment kinds --experiment EXP-003")
    c.add_argument("--name", default="")
    c.add_argument("--use", nargs="*", default=[], metavar="ROLE=FILE_ID", help="files it works with")
    g = sub.add_parser("plugin", help="choose how this experiment asks and grades")
    g.add_argument("experiment", help="for example EXP-003")
    g.add_argument("name", nargs="?", default=None,
                   help="a file in its plugins/ folder, without .py. Leave it out to list them, or "
                        "give 'none' to go back to the lab's own task")  # fmt: skip
    o = sub.add_parser("offers", help="which shared capabilities this experiment offers")
    o.add_argument("experiment", help="for example EXP-003")
    o.add_argument("--only", nargs="*", default=None, metavar="KIND",
                   help="narrow it to these shared kinds. Give nothing after --only to offer them all")  # fmt: skip
    d = sub.add_parser("design", help="capabilities this experiment defined for itself")
    d.add_argument("experiment", help="for example EXP-003")
    d.add_argument("--from", dest="source", default="", metavar="METHOD",
                   help="start from a described method, by its catalogue id")  # fmt: skip
    d.add_argument("--shape", default="", help=f"or define your own: one of {', '.join(designs.SHAPES)}")
    d.add_argument("--name", default="", help="what to call it")
    d.add_argument("--starter", default="", metavar="ID", help="write the Python starter for one of them")
    d.add_argument("--share", default="", metavar="ID", help="hand one to every experiment")
    k = sub.add_parser("backup", help="save every experiment as a zip, without model weights")
    k.add_argument("folder", help="best on another drive")
    r = sub.add_parser("restore", help="bring back an experiment from its zip")
    r.add_argument("zip", type=Path)
    args = p.parse_args(words)
    if args.action == "backup":
        from .backup import save_all

        rows = save_all(args.folder)
        for x in rows:
            print(f"{x['id']}  {x['bytes'] / 1e6:8.1f} MB  {x['file']}")
        if left := [f"{x['id']} {m}" for x in rows for m in x["left_out"]]:
            print("\nNot saved, because weights are large. Copy these folders yourself if you cannot make them again:")
            print("\n".join("  " + m for m in left))
    elif args.action == "restore":
        from .backup import restore

        x = restore(args.zip)
        print(f"{x['id']}  {x['name']}  {x['files']} files" + (f". It was {x['was']}, which is taken here" if x["was"] != x["id"] else ""))
        for name in x["changed"]:
            print(f"  Changed since it was added: {name}")
    elif args.action == "list":
        for e in store.listing():
            print(f"{e.id}  {e.status:<10} {e.name}")
    elif args.action == "kinds":
        for k in capabilities.listing(getattr(args, "experiment", None) or None):
            print(f"{k['id']:<20} {k['place']:<18} {k['status']:<9} {k['summary']}")
    elif args.action == "create":
        from .models import registry

        if gone := set(args.models) - {m["id"] for m in registry()}:
            raise ValueError(f"Unknown model: {', '.join(sorted(gone))}")
        e = create(name=args.name, goal=args.goal, question=args.question, expectation=args.expect,
                   models=args.models, capabilities=args.capabilities)  # fmt: skip
        print(f"{e.id}  {store.folder(e.id)}")
    elif args.action == "show":
        from .models import registry

        e = store.load(args.experiment)
        print(f"{e.id}  {e.name}  ({e.status})\n{store.folder(e.id)}\n")
        for r in e.resources:
            print(f"  {r.id:<28} {r.kind:<12} {r.split or '':<12} {r.name}")
        for x in e.capabilities:
            print(f"  {x.id:<28} capability   {x.kind}")
        print()
        for x in readiness(e, registry()):
            print(f"  [{'x' if x['done'] else ' '}] {x['label']}{' (optional)' if x['optional'] else ''}"
                  + ("" if x["done"] else f". {x['why']}"))  # fmt: skip
    elif args.action == "reseal":
        rows = reseal(args.experiment, tuple(args.only))
        for r in rows:
            if r["state"] == "resealed":
                print(f"  resealed   {r['name']} ({r['was']} -> {r['now']} items)")
            elif r["state"] == "refused":
                print(f"  REFUSED    {r['name']}: {r['why']}")
            elif r["state"] == "missing":
                print(f"  MISSING    {r['name']}: {r['why']}")
        kept = sum(1 for r in rows if r["state"] == "unchanged")
        print(f"  {kept} unchanged, {sum(1 for r in rows if r['state'] == 'resealed')} resealed, "
              f"{sum(1 for r in rows if r['state'] in ('refused', 'missing'))} not usable")
    elif args.action == "add":
        data = args.file.read_bytes()
        kind = args.kind or resources.detect(args.file.name, data)
        r = attach(args.experiment, args.file.name, data, kind, split=args.split, title=args.title,
                   source=args.source, made_by=args.made_by, about=args.about)  # fmt: skip
        print(f"Added {r.id} as {kind}. No person has reviewed it yet.")
    elif args.action == "capability":
        uses = dict(u.partition("=")[::2] for u in args.use)
        with store.guard:
            e = store.load(args.experiment)
            spec = capabilities.spec_for(args.kind, e)
            if not spec:
                raise ValueError(f"{args.experiment} cannot use {args.kind}. See: experiment kinds --experiment {args.experiment}")
            wanted = {n["role"]: n["kind"] for n in spec["needs"]}
            for role, rid in uses.items():
                if role not in wanted:
                    raise ValueError(f"Roles of {args.kind}: {', '.join(wanted) or 'none'}")
                if e.resource(rid).kind != wanted[role]:
                    raise ValueError(f"{rid} is not a {wanted[role]} file")
            c = adopt(args.kind, {x.id for x in e.capabilities}, args.name, e)
            c.uses = uses
            e.capabilities.append(c)
            store.save(e)
        lacks = capabilities.missing(e, c)
        print(f"Added {c.id}." + (f" Still needs {'; '.join(lacks)}" if lacks else " Ready to test."))
    elif args.action == "plugin":
        from .usecases import classes as plugin_names

        mine, shared_plugins = plugin_names(args.experiment)
        if args.name is None:
            held = store.load(args.experiment).plugin
            print("Now: " + (held or "the lab's own task, which reads this experiment's files"))
            for name in mine:
                print(f"  {name:<24} {store.folder(args.experiment).name}/plugins/{name}.py")
            for name in shared_plugins:
                print(f"  {name:<24} shared by every experiment")
            if not mine and not shared_plugins:
                print(f"  No plug-in yet. Write {store.folder(args.experiment).name}/plugins/<name>.py, "
                      "ending with TASK = YourClass. See docs/EXTENDING.md")  # fmt: skip
            return
        chosen = None if args.name.lower() in ("none", "off", "-") else args.name
        if chosen and chosen not in mine + shared_plugins:
            raise ValueError(f"{args.experiment} has no plug-in called {chosen}. Put it in "
                             f"{store.folder(args.experiment).name}/plugins/{chosen}.py first")  # fmt: skip
        store.update(args.experiment, {"plugin": chosen})
        print(f"{args.experiment} now asks and grades through "
              + (f"plugins/{chosen}.py" if chosen else "the lab's own task"))  # fmt: skip
    elif args.action == "offers":
        e = store.load(args.experiment)
        if args.only is None:
            for spec in capabilities.listing(e):
                print(f"{spec['id']:<20} {'its own' if spec['owner'] else 'shared':<9} {spec['summary']}")
            return
        if gone := set(args.only) - set(capabilities.KINDS):
            raise ValueError(f"Not a shared kind of capability: {', '.join(sorted(gone))}")
        store.update(args.experiment, {"allowed": sorted(dict.fromkeys(args.only))})
        print(f"{args.experiment} offers "
              + (", ".join(sorted(args.only)) if args.only else f"all {len(capabilities.KINDS)} shared kinds")
              + ". Its own kinds are always offered.")  # fmt: skip
    elif args.action == "design":
        e = store.load(args.experiment)
        if args.starter:
            design = next((x for x in e.designs if x.id == args.starter), None)
            if not design:
                raise ValueError(f"{args.experiment} has no capability of its own called {args.starter}")
            if design.runs_itself():
                raise ValueError(f"{design.name} needs no code. The lab runs it from the design itself")
            place = store.folder(args.experiment) / "extensions"
            place.mkdir(exist_ok=True)
            file = place / f"{design.id}.py"
            if file.exists():
                raise ValueError(f"{file.name} is already there. Open it and fill it in")
            file.write_text(designs.starter(design, args.experiment), encoding="utf-8")
            print(f"Written: {file.relative_to(paths.ROOT)}. Open it and fill in the method.")
        elif args.share:
            design = next((x for x in e.designs if x.id == args.share), None)
            if not design:
                raise ValueError(f"{args.experiment} has no capability of its own called {args.share}")
            file = designs.hand_over(design, args.experiment)
            print(f"Written: {file.relative_to(paths.ROOT)}. Every experiment may now be handed it. "
                  f"Delete that file to take it back.")  # fmt: skip
        elif args.source or args.shape:
            taken = {x.id for x in e.designs} | set(capabilities.KINDS)
            made = (designs.from_catalogue(args.source, taken) if args.source
                    else designs.blank(args.shape, args.name))  # fmt: skip
            while made.id in taken:
                made.id = (made.id + "_2")[:40]
            if wrong := made.check():
                raise ValueError(". ".join(wrong))
            store.update(args.experiment, dict(designs=[x.model_dump() for x in e.designs] + [made.model_dump()]))
            runs = "the lab runs it from the design" if made.runs_itself() else "needs code: use --starter " + made.id
            print(f"{made.id}: {made.name} ({made.shape}). {runs}. It belongs to {args.experiment} alone.")
        else:
            for x in e.designs:
                how = "runs from its design" if x.runs_itself() else "needs code"
                print(f"{x.id:<22} {x.shape:<18} {how:<20} {x.simple[:60]}")
            if not e.designs:
                print(f"{args.experiment} has defined none. Use --from METHOD or --shape SHAPE to define one.")
    else:
        print(brief(args.experiment))


if __name__ == "__main__":
    import sys

    try:
        main()
    except KeyError as error:
        sys.exit(f"Not found: {error.args[0]}")
    except (ValueError, OSError) as error:
        sys.exit(str(error))
