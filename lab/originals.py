"""Keep original models exactly as they were downloaded.

Protecting a model writes down the size and checksum of every file and makes the files read-only. From then on
the lab notices when a file was changed, and refuses to work from it. The record is kept in runs/originals/,
never inside the model's own folder.

python -m lab.originals list
python -m lab.originals protect --model e2b          first time: record and lock. Later: compare every byte
python -m lab.originals protect --model e2b --unlock  make the files writable again
python -m lab.originals copy --model e2b --out e2b-mine --experiment EXP-002
"""

import argparse
import json
import re
import shutil
import stat
from datetime import UTC, datetime

from . import folders, models, paths, store
from .download import CATALOG, FILES

NOTES = ("notes.json",)  # Older versions of the lab kept your notes here. They are not part of the model.


def sheet(model):
    return paths.STATE / "originals" / f"{model}.json"


def files(model):
    """Every file of an original, as {name: path}."""
    entry = folders.read()["models"].get(model)
    if entry and entry["file"]:
        return {f.name: f for f in models.ggufs(model)}
    root = models.locate(model)
    return {f.relative_to(root).as_posix(): f for f in sorted(root.rglob("*"))
            if f.is_file() and f.name not in NOTES and not f.name.endswith(".part")}  # fmt: skip


def shared(model):
    """Files that another program manages. The lab records them and never changes their settings."""
    entry = folders.read()["models"].get(model) or {}
    return entry.get("source") == "Ollama" or any(f.is_symlink() for f in files(model).values())


def published(model):
    """The checksums the publisher gives, as far as the lab knows them."""
    if model in CATALOG:
        return {FILES[-1]: CATALOG[model][3]}
    file = models.locate(model) / "source.json"
    if not file.is_file():
        return {}
    return {f["name"]: f["sha256"] for f in json.loads(file.read_bytes())["files"] if f.get("sha256")}


def record(model):
    try:
        return json.loads(sheet(model).read_bytes())
    except FileNotFoundError:
        return None


def differences(model, known=None):
    """What no longer fits the record, from sizes and dates. Fast enough to ask before every job."""
    known = known or record(model)
    if not known:
        return []
    now, out = files(model), []
    for name, old in known["files"].items():
        if name not in now:
            out.append(f"{name} is gone")
        elif (s := now[name].stat()).st_size != old["size"] or s.st_mtime_ns != old["changed"]:
            out.append(f"{name} was changed")
    return out + [f"{name} was added" for name in now if name not in known["files"]]


def state(model):
    """open: never recorded. locked: recorded and read-only. watched: recorded only. changed: does not fit."""
    known = record(model)
    if not known:
        return "open"
    return "changed" if differences(model, known) else "locked" if known["locked"] else "watched"


def require(model):
    """Stop before work starts from an original that is no longer what it was."""
    if found := differences(model):
        raise ValueError(f"The original {model} is not what it was when it was protected: {found[0]}"
                         f"{f' and {len(found) - 1} more' if len(found) > 1 else ''}. Check it on its page in Models")  # fmt: skip


def writable(paths_, on):
    for f in paths_:
        mode = f.stat().st_mode
        f.chmod(mode | stat.S_IWRITE if on else mode & ~(stat.S_IWRITE | stat.S_IWGRP | stat.S_IWOTH))


def original(model):
    item = next((m for m in models.registry() if m["id"] == model), None)
    if not item or not item["ready"]:
        raise ValueError(f"{model} is not available on this computer")
    if not item["original"]:
        raise ValueError(f"{model} was made in this lab. Only originals are protected")
    return item


def protect(model, checked=None, accept=False):
    """Compare with the record and with the publisher's checksums, then lock. `checked` holds checksums that
    were worked out a moment ago. `accept` starts a new record from the files as they are now."""
    original(model)
    if accept:
        forget(model)
    now, known, official = files(model), record(model), published(model)
    found, wrong = {}, []
    for n, (name, f) in enumerate(now.items(), 1):
        print(f"{n}/{len(now)} {name} {f.stat().st_size / 1e6:,.0f} MB", flush=True)
        s = f.stat()
        digest = (checked or {}).get(name) or store.digest(f)
        found[name] = dict(size=s.st_size, changed=s.st_mtime_ns, sha256=digest)
        if name in official and official[name] != digest:
            wrong.append(f"{name} is not the file that was published")
        if known and name in known["files"] and known["files"][name]["sha256"] != digest:
            wrong.append(f"{name} has changed since {known['made'][:10]}")
    wrong += [f"{name} is gone" for name in (known or {}).get("files", {}) if name not in now]
    if wrong:
        # The old record stays, so the model stays marked as changed.
        raise ValueError(". ".join(wrong) + ". Download the model again to get the original back")
    lock = not shared(model)
    if lock:
        writable(now.values(), False)
    stamp = datetime.now(UTC).isoformat(timespec="seconds")
    store.write(sheet(model), json.dumps(dict(
        model=model, made=(known or {}).get("made", stamp), checked=stamp, locked=lock,
        published=sorted(n for n in found if n in official), files=found), indent=2))  # fmt: skip
    print("All files match and are read-only" if lock else "Recorded. Another program manages these files, so they "
          "were not locked", flush=True)  # fmt: skip


def unlock(model):
    """Make the files writable again. The record stays, so a later change is still noticed."""
    known = record(model)
    if known and known["locked"]:
        writable(files(model).values(), True)
        store.write(sheet(model), json.dumps({**known, "locked": False}, indent=2))
    return bool(known and known["locked"])


def forget(model):
    """Drop the record, for a model that is about to be downloaded again."""
    unlock(model)
    sheet(model).unlink(missing_ok=True)


def duplicate(model, out, experiment, reason=""):
    """A complete second copy inside an experiment, compared byte by byte."""
    item = original(model)
    if item.get("fixed") == "gguf":
        raise ValueError("A GGUF file cannot be changed, so a second copy has no use. Copy the original it was made from")
    if not re.fullmatch(models.NAME, out) or any(p.name == out for p, _ in models.homes()):
        raise ValueError(f"The name {out} is already used or not allowed. Choose another")
    require(model)
    source, dest = files(model), store.folder(experiment) / "models" / out
    size = sum(f.stat().st_size for f in source.values())
    dest.parent.mkdir(parents=True, exist_ok=True)
    if size > shutil.disk_usage(dest.parent).free - 2 * 2**30:
        raise ValueError(f"There is not enough space for {size / 1e9:.1f} GB")
    temp = dest.with_name(f".{out}.copying")
    shutil.rmtree(temp, ignore_errors=True)
    try:
        for n, (name, f) in enumerate(source.items(), 1):
            print(f"{n}/{len(source)} {name} {f.stat().st_size / 1e6:,.0f} MB", flush=True)
            if name in ("source.json", "revision.txt"):
                continue  # These say "I am the original", which a copy is not.
            target = temp / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, target)  # Without the read-only setting: a copy is there to be changed.
            if store.digest(target) != store.digest(f):
                raise ValueError(f"{name} was not copied correctly")
        (temp / "model.json").write_text(json.dumps(dict(
            id=out, method="copy", base=model, experiment=experiment, created=datetime.now(UTC).isoformat(),
            reason=reason, output_bytes=size), indent=2), "utf8")  # fmt: skip
        folders.into_place(temp, dest)
    except BaseException:
        shutil.rmtree(temp, ignore_errors=True)
        raise
    print("Saved", dest, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = p.add_subparsers(dest="action", required=True)
    sub.add_parser("list")
    s = sub.add_parser("protect")
    s.add_argument("--model", required=True)
    s.add_argument("--unlock", action="store_true")
    s.add_argument("--accept", action="store_true", help="these files are the new original")
    s = sub.add_parser("copy")
    s.add_argument("--model", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--experiment", required=True)
    s.add_argument("--reason", default="")
    args = p.parse_args()
    try:
        if args.action == "list":
            for m in models.registry():
                if m["original"] and m["ready"]:
                    print(f"{state(m['id']):8} {m['id']}")
        elif args.action == "copy":
            duplicate(args.model, args.out, args.experiment, args.reason)
        elif args.unlock:
            print("The files can be changed again" if unlock(args.model) else "It was not locked")
        else:
            protect(args.model, accept=args.accept)
    except (ValueError, OSError) as e:
        raise SystemExit(f"Stopped: {e}") from e
