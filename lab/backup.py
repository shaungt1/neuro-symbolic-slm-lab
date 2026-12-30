"""Save experiments as zip files, and bring them back, here or on another computer.

A zip holds the definition, documents, data, results and chats. Model weights are left out because they are very
large. The note of every model is kept, so it stays known how each one was made and it can be made again.
"""

import json
import os
import re
import shutil
import uuid
import zipfile
import zlib
from pathlib import Path, PurePosixPath

import yaml

from . import paths, resources, store, workspace

FILES, BYTES = 50_000, 4_000_000_000  # Of what comes out of a zip. More than this is not one experiment.
WEIGHTS = ("models", "adapters")


def save_all(target):
    """One zip per experiment, in a new folder. Returns what was written and which models were left out."""
    home = Path(target).expanduser() / f"neuroslm-{re.sub('[^0-9]', '', store.now())[:14]}"
    inside = paths.EXPERIMENTS.resolve()
    if inside in [home.resolve(), *home.resolve().parents]:
        raise ValueError("Choose a folder outside the experiments, best on another drive")
    home.mkdir(parents=True)
    out = []
    for key, folder in store.folders().items():
        file = home / f"{folder.name}.zip"
        file.write_bytes(workspace.export(key))
        with zipfile.ZipFile(file) as z:
            if z.testzip():
                raise OSError(f"{file} was not written correctly. Check the drive")
        left = [f"{kind}/{p.name}" for kind in WEIGHTS for p in sorted((folder / kind).glob("*")) if p.is_dir()]
        out.append(dict(id=key, file=str(file), bytes=file.stat().st_size, left_out=left))
    return out


def inner(entries):
    """The files of the one experiment in a zip, by their path inside it. Refuses names that lead elsewhere."""
    found, roots = {}, set()
    for e in entries:
        parts = PurePosixPath(e.filename.replace("\\", "/")).parts
        if e.is_dir() or parts[0] == "__MACOSX":
            continue
        if e.flag_bits & 1:
            raise ValueError("The zip is protected with a password")
        if len(parts) < 2 or any(p in ("..", "/") or re.search(r'[:*?"<>|\x00-\x1f]|[. ]$', p) for p in parts):
            raise ValueError(f"This zip was not saved by the lab. Unexpected file: {e.filename[:120]}")
        if why := resources.refuse(e.filename):
            raise ValueError(f"{e.filename[:120]}: {why}")
        roots.add(parts[0])
        found["/".join(parts[1:])] = e
    if len(roots) != 1 or "experiment.yaml" not in found:
        raise ValueError("This is not a saved experiment. Use the zip from Export on the experiment page")
    if len({p.lower() for p in found}) != len(found):
        raise ValueError("Two files in this zip have the same name")
    return found


def renamed(value, old, new):
    """Records name their experiment. After a change of its number they must name the new one."""
    if isinstance(value, dict):
        return {k: new if k == "experiment" and v == old else renamed(v, old, new) for k, v in value.items()}
    return [renamed(v, old, new) for v in value] if isinstance(value, list) else value


def restore(file):
    """Bring back one experiment. It never replaces one that is here: if its number is taken, it gets the next one."""
    try:
        return unpack(file)
    except (zipfile.BadZipFile, zlib.error, EOFError) as e:
        raise ValueError("Not a zip file, or a damaged one. Nothing was brought back") from e


def unpack(file):
    with zipfile.ZipFile(file) as archive:
        entries = archive.infolist()
        if len(entries) > FILES or sum(e.file_size for e in entries) > BYTES:
            raise ValueError("The zip is too large for one experiment")
        found = inner(entries)
        try:
            e = store.Experiment.model_validate(yaml.safe_load(archive.read(found["experiment.yaml"])))
        except (ValueError, yaml.YAMLError) as error:
            raise ValueError(f"The definition in this zip cannot be read: {str(error)[:200]}") from error
        staging = paths.EXPERIMENTS / f".restore-{uuid.uuid4().hex}"
        try:
            for path, entry in found.items():
                # A folder with only a note would look like a model. The notes are kept beside them.
                if path.split("/")[0] in WEIGHTS:
                    path = f"left-out/{path}"
                target = staging / path
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(entry) as source, target.open("wb") as out:
                    shutil.copyfileobj(source, out, 1 << 20)
            changed = [r.name for r in e.resources if not same(staging, r)]
            with store.guard:
                taken, old = store.folders(), e.id
                if old in taken:
                    e.id = f"EXP-{max(int(k.split('-')[1]) for k in taken) + 1:03d}"
                    for record in [*staging.glob("runs/**/*.json"), *staging.glob("surgery/*.json")]:
                        record.write_text(json.dumps(renamed(json.loads(record.read_bytes()), old, e.id), ensure_ascii=False), "utf8")
                    (staging / "experiment.yaml").write_text(
                        yaml.dump(e.model_dump(), Dumper=store.Dumper, sort_keys=False, allow_unicode=True, width=100), "utf8")
                os.replace(staging, paths.EXPERIMENTS / f"exp-{e.id.split('-')[1]}-{store.slug(e.name)}")
        finally:
            shutil.rmtree(staging, ignore_errors=True)
    return dict(id=e.id, was=old, name=e.name, files=len(found), changed=changed)


def same(home, resource):
    """Is this file still the one the experiment was tested with?"""
    path = (home / resource.path).resolve()
    if home.resolve() not in path.parents:
        raise ValueError(f"{resource.name}: path leaves the experiment folder")
    return path.is_file() and store.digest(path) == resource.sha256
