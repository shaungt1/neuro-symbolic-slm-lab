"""Model folders anywhere on this computer: another drive, an Ollama or LM Studio folder, a download cache.

The lab reads a folder once, when it is added or when you press Refresh, and remembers what it found in
runs/model-folders.json. Files in these folders are only read. The one exception is "Move", which you start.

python -m lab.folders list
python -m lab.folders add "D:/AI models"
python -m lab.folders downloads "D:/AI models"
python -m lab.folders move --model e2b --to "D:/AI models"
"""

import argparse
import json
import os
import re
import shutil
import string
import struct
import sys
import time
from functools import lru_cache
from pathlib import Path

from . import paths, store

DEEP, SECONDS = 5, 45  # How far below the chosen folder to look, and for how long.
SKIP = re.compile(r"^(\.|\$|node_modules$|System Volume Information$|Windows$|__pycache__$)", re.I)
SHARD = re.compile(r"-(\d{5})-of-(\d{5})\.gguf$", re.I)
# llama.cpp's numbers for the main storage type of a file.
FILE_TYPES = {
    0: "F32", 1: "F16", 7: "Q8_0", 8: "Q5_0", 9: "Q5_1", 2: "Q4_0", 3: "Q4_1", 10: "Q2_K", 11: "Q3_K_S",
    12: "Q3_K_M", 13: "Q3_K_L", 14: "Q4_K_S", 15: "Q4_K_M", 16: "Q5_K_S", 17: "Q5_K_M", 18: "Q6_K", 19: "IQ2_XXS",
    20: "IQ2_XS", 21: "Q2_K_S", 22: "IQ3_XS", 23: "IQ3_XXS", 24: "IQ1_S", 25: "IQ4_NL", 26: "IQ3_S", 27: "IQ3_M",
    28: "IQ2_S", 29: "IQ2_M", 30: "IQ4_XS", 31: "IQ1_M", 32: "BF16",
}  # fmt: skip


def record():
    return paths.STATE / "model-folders.json"


@lru_cache(4)
def parsed(path, stamp, size):
    return json.loads(Path(path).read_bytes())


def read():
    """{folders: [path], downloads: path or None, models: {id: {path, file, ...}}}"""
    try:
        now = record().stat()
        data = parsed(str(record()), now.st_mtime_ns, now.st_size)
    except FileNotFoundError:
        data = {}
    return dict(folders=list(data.get("folders", [])), downloads=data.get("downloads"),
                models={k: dict(v) for k, v in data.get("models", {}).items()})  # fmt: skip


def write(data):
    store.write(record(), json.dumps(data, indent=2, ensure_ascii=False))
    parsed.cache_clear()  # Two changes within one tick of the clock carry the same date.


# --- What is inside a file


SIZES = {0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 4, 7: 1, 10: 8, 11: 8, 12: 8}
CODES = {0: "B", 1: "b", 2: "H", 3: "h", 4: "I", 5: "i", 6: "f", 7: "?", 10: "Q", 11: "q", 12: "d"}


def gguf_header(file):
    """The facts a GGUF file states about itself. Word lists are skipped, weights are never read."""
    out = {}
    with Path(file).open("rb") as f:

        def number(code):
            return struct.unpack("<" + code, f.read(struct.calcsize(code)))[0]

        def text(keep=True):
            size = number("Q")
            if size > 2**26:
                raise ValueError("This GGUF file is damaged")
            if not keep:
                return f.seek(size, 1)
            return f.read(size).decode("utf8", "replace")

        if f.read(4) != b"GGUF":
            raise ValueError("This is not a GGUF file")
        if number("I") not in (2, 3):
            raise ValueError("This GGUF file uses a version the lab cannot read")
        out["tensors"], count = number("Q"), number("Q")
        for _ in range(count):
            key, kind = text(), number("I")
            if kind == 8:
                out[key] = text()
            elif kind == 9:
                inner, length = number("I"), number("Q")
                if inner == 8:
                    for _ in range(length):
                        text(keep=False)
                elif inner in SIZES:
                    f.seek(SIZES[inner] * length, 1)
                else:
                    raise ValueError("This GGUF file is damaged")
            elif kind in CODES:
                out[key] = number(CODES[kind])
            else:
                raise ValueError("This GGUF file is damaged")
    return out


def gguf_facts(file):
    """The few header facts the lab shows and needs."""
    head = gguf_header(file)
    family = head.get("general.architecture", "")
    if family == "clip" or head.get("general.type") in ("mmproj", "adapter", "imatrix"):
        raise ValueError("This is a helper file for pictures or an adapter, not a language model")
    kind = head.get("general.file_type")
    return dict(
        family=family or None, title=head.get("general.name"), context=head.get(f"{family}.context_length"),
        layers=head.get(f"{family}.block_count"), experts=head.get(f"{family}.expert_count") or 0,
        quant=FILE_TYPES.get(kind) if kind is not None else None,
        chat="tokenizer.chat_template" in head,
    )  # fmt: skip


def slug(name):
    return re.sub(r"[^A-Za-z0-9_-]+", "-", name).strip("-_")[:56].lower().strip("-_") or "model"


def parts(file):
    """Every piece of a GGUF that was split into several files."""
    found = SHARD.search(file.name)
    if not found:
        return [file]
    stem = file.name[: found.start()]
    return [file.with_name(f"{stem}-{n:05d}-of-{found[2]}.gguf") for n in range(1, int(found[2]) + 1)]


def gguf_entry(file, name, source):
    files = parts(file)
    entry = dict(path=str(file.parent), file=file.name, name=name, source=source)
    try:
        if missing := [f.name for f in files if not f.is_file()]:
            raise ValueError(f"{len(missing)} of {len(files)} parts of this model are missing")
        entry.update(gguf_facts(file), bytes=sum(f.stat().st_size for f in files))
    except (ValueError, OSError, struct.error) as e:
        entry.update(problem=str(e) or "This file cannot be read", bytes=0)
    return entry


def ollama(root):
    """Ollama keeps each model as a manifest that points to a nameless GGUF file."""
    for file in sorted((root / "manifests").rglob("*")):
        if not file.is_file() or file.stat().st_size > 2**20:
            continue
        try:
            layers = json.loads(file.read_bytes())["layers"]
            digest = next(x["digest"] for x in layers if x["mediaType"] == "application/vnd.ollama.image.model")
        except (ValueError, KeyError, TypeError, StopIteration):
            continue
        if not re.fullmatch(r"sha256:[a-f0-9]{64}", digest):
            continue
        name = f"{file.parent.name}:{file.name}"
        yield gguf_entry(root / "blobs" / digest.replace(":", "-"), name, "Ollama")


def folder_name(folder):
    """A readable name, also inside a Hugging Face cache where folders are named after a checksum."""
    if folder.parent.name == "snapshots" and folder.parent.parent.name.startswith("models--"):
        return folder.parent.parent.name.split("--")[-1]
    return folder.name


def explore(root):
    """Every model below a folder, as entries without an ID. Also says whether it had to stop early."""
    root, began, found, waiting = Path(root), time.monotonic(), [], [(Path(root), 0)]
    while waiting:
        folder, depth = waiting.pop(0)
        if time.monotonic() - began > SECONDS:
            return found, True
        if (folder / "manifests").is_dir() and (folder / "blobs").is_dir():
            found += ollama(folder)
            continue
        try:
            inside = sorted(folder.iterdir())
        except OSError:
            continue  # No permission, or it went away.
        names = {p.name for p in inside}
        if "config.json" in names and any(n.endswith(".safetensors") for n in names):
            found.append(dict(path=str(folder), file=None, name=folder_name(folder), source="Folder"))
            continue
        for p in inside:
            if p.suffix.lower() == ".gguf" and not p.name.lower().startswith("mmproj") and p.is_file():
                part = SHARD.search(p.name)
                if not part or int(part[1]) == 1:
                    name = p.name[: part.start()] if part else p.stem
                    found.append(gguf_entry(p, name, "GGUF file"))
            elif depth < DEEP and not SKIP.match(p.name) and p.is_dir() and not p.is_junction():
                waiting.append((p, depth + 1))
    return found, False


# --- Remembering


def inside(path, root):
    path, root = Path(path), Path(root)
    return path == root or root in path.parents


def scan(only=None):
    """Read the folders again. IDs that were given once stay with the same files."""
    from . import models

    roots = [str(models.MODELS), *read()["folders"]]
    # Looking can take a while on a slow drive, so nothing is locked yet.
    seen = {r: explore(r) for r in roots if Path(r).is_dir() and only in (None, r)}
    with store.guard:
        data = read()
        old, stopped, kept = data["models"], [], {}
        # A name stays taken while its file exists, or while its drive is not connected.
        taken = {k for k, v in old.items() if Path(v["path"], v["file"] or "").exists()
                 or not any(Path(r).is_dir() and inside(v["path"], r) for r in [models.MODELS, *data["folders"]])}
        for root in [str(models.MODELS), *data["folders"]]:
            if root not in seen:
                # Not asked for, or the drive is not connected. Keep what is known.
                kept |= {k: v for k, v in old.items() if inside(v["path"], root)}
                continue
            entries, early = seen[root]
            if early:
                stopped.append(root)
                kept |= {k: v for k, v in old.items() if inside(v["path"], root) and Path(v["path"]).is_dir()}
            before = {(v["path"], v["file"]): k for k, v in old.items()}
            shared = {p.name for p, _ in models.own("models")}
            for e in entries:
                place = Path(e["path"])
                if root == str(models.MODELS) and place.parent == models.MODELS and models.recognized(place):
                    continue  # The lab already lists what it downloaded or made itself.
                key = before.get((e["path"], e["file"]))
                if not key:
                    key = models.pinned(place) or slug(e["name"])
                    base, n = key, 2
                    while key in kept or key in taken or key in shared or (
                        key in models.CATALOG and models.pinned(place) != key
                    ):
                        key, n = f"{base}-{n}", n + 1
                kept[key] = e
        write({**data, "models": kept})
        return dict(found=len(kept), stopped=stopped)


def clean(text):
    """A folder the person typed, checked before the lab looks inside."""
    text = text.strip().strip('"')
    path = Path(text).expanduser()
    if not text or not path.is_absolute():
        raise ValueError("Write the full path, for example D:\\AI models")
    if not path.is_dir():
        raise ValueError(f"{path} does not exist, or its drive is not connected")
    return path.resolve()


def add(text):
    from . import models

    path = clean(text)
    with store.guard:
        data = read()
        for known in [str(models.MODELS), str(paths.EXPERIMENTS), *data["folders"]]:
            if inside(path, known):
                raise ValueError(f"{path} is already covered by {known}")
            if inside(known, path):
                raise ValueError(f"{path} contains {known}, which the lab already uses. Choose a folder beside it")
        data["folders"].append(str(path))
        write(data)
        return scan(only=str(path))


def known(text, data):
    """The folder as it was saved, however the path is written now. Works for a drive that is not connected."""
    same = os.path.normcase(os.path.abspath(text.strip()))
    return next((f for f in data["folders"] if os.path.normcase(os.path.abspath(f)) == same), None)


def forget(text):
    """Stop looking in a folder. Its files stay where they are."""
    with store.guard:
        data = read()
        text = known(text, data) or text
        if text not in data["folders"]:
            raise KeyError(text)
        data["folders"].remove(text)
        data["models"] = {k: v for k, v in data["models"].items() if not inside(v["path"], text)}
        if data["downloads"] == text:
            data["downloads"] = None
        write(data)


def choose(text):
    """Where new downloads go. Empty means the lab's own models folder."""
    with store.guard:
        data = read()
        if text and not known(text, data):
            raise ValueError("Add this folder first")
        data["downloads"] = known(text, data) if text else None
        write(data)


def downloads():
    from . import models

    chosen = read()["downloads"]
    if not chosen:
        return models.MODELS
    if not Path(chosen).is_dir():
        raise ValueError(f"The download folder {chosen} is not connected. Connect it, or choose another on the "
                         "Models page")  # fmt: skip
    return Path(chosen)


def suggestions():
    """Folders where other programs usually keep models, when they exist and are not added yet."""
    from . import models

    home, known = Path.home(), [str(models.MODELS), *read()["folders"]]
    usual = [("Ollama", os.environ.get("OLLAMA_MODELS")), ("Ollama", home / ".ollama" / "models"),
             ("LM Studio", home / ".lmstudio" / "models"), ("LM Studio", home / ".cache" / "lm-studio" / "models"),
             ("Hugging Face downloads", os.environ.get("HF_HUB_CACHE") or home / ".cache" / "huggingface" / "hub")]  # fmt: skip
    out = []
    for name, place in usual:
        if place and Path(place).is_dir() and any(Path(place).iterdir()):
            path = str(Path(place).resolve())
            if not any(inside(path, k) for k in known) and path not in [x["path"] for x in out]:
                out.append(dict(name=name, path=path))
    return out


def listing():
    """Every place models are read from, with its free space."""
    from . import models

    data = read()
    out = []
    for text in [str(models.MODELS), *data["folders"]]:
        ok, main = Path(text).is_dir(), text == str(models.MODELS)
        disk = shutil.disk_usage(text) if ok else None
        mine = [v for v in data["models"].values() if inside(v["path"], text)]
        out.append(dict(
            path=text, main=main, connected=ok, downloads=(data["downloads"] or str(models.MODELS)) == text,
            free=disk.free if disk else None, total=disk.total if disk else None,
            models=len(mine) + (len([p for p, k in models.own("models") if k is None and models.recognized(p)])
                                if main else 0),
        ))  # fmt: skip
    return out


def browse(text=""):
    """The folders below a path, so one can be picked instead of typed. Names only."""
    if not text:
        if os.name == "nt":
            drives = [f"{c}:\\" for c in string.ascii_uppercase if os.path.exists(f"{c}:\\")]
            return dict(path="", parent=None, folders=[dict(name=d, path=d) for d in drives])
        text = "/"
    path = clean(text)
    rows = []
    try:
        for p in sorted(path.iterdir(), key=lambda p: p.name.lower()):
            if not SKIP.match(p.name) and p.is_dir():
                rows.append(dict(name=p.name, path=str(p)))
    except PermissionError as e:
        raise ValueError(f"This computer does not let the lab open {path}") from e
    top = path.parent == path
    return dict(path=str(path), parent="" if top else str(path.parent), folders=rows[:500])


# --- Moving


def into_place(temp, dest, tries=20):
    """Give a finished copy its real name. Windows refuses this while another program reads one of the new files,
    so it is tried for up to ten seconds before a copy that may have taken an hour is given up."""
    for left in reversed(range(tries)):
        try:
            return temp.rename(dest)
        except PermissionError:
            if not left:
                raise
            time.sleep(0.5)


NAMED = "finished-as.txt"  # Inside a finished model that still waits for its name.


def finish(temp, dest):
    """Give a model that was just made its name, and never throw it away when Windows refuses. The note inside says
    which name it waits for, so `waiting` can finish the job at the next start of the lab."""
    (temp / NAMED).write_text(dest.name, "utf8")
    try:
        into_place(temp, dest)
    except OSError as e:
        raise RuntimeError(f"The model is finished and safe, but the computer did not let the lab name it {dest.name}, because "
                           f"another program is using its files. It is in {temp}. Restart the lab and it gets its name") from e  # fmt: skip
    (dest / NAMED).unlink(missing_ok=True)


def waiting(temp):
    """Name a finished model that was left behind. True when the folder holds one, named by now or not."""
    try:
        name = (temp / NAMED).read_text("utf8").strip()
    except FileNotFoundError:
        return False
    except OSError:
        return True
    dest, n = temp.with_name(name), 2
    while dest.exists():  # The name was given to another model in the meantime.
        dest, n = temp.with_name(f"{name}-{n}"), n + 1
    try:
        into_place(temp, dest, 1)
        (dest / NAMED).unlink(missing_ok=True)
    except OSError:
        pass  # Still in use. The next start tries again.
    return True


def move(model, target):
    """Copy a model to another folder, compare every byte, and only then remove the first copy."""
    from . import models, originals

    places = {p["path"] for p in listing() if p["connected"]}
    if target not in places:
        raise ValueError("Choose one of the connected model folders")
    item = next((m for m in models.registry() if m["id"] == model), None)
    if not item or not item["ready"]:
        raise ValueError(f"{model} is not available on this computer")
    if item["experiment"]:
        raise ValueError("This model belongs to an experiment and stays in its folder")
    if item.get("source") == "Ollama":
        raise ValueError("Ollama manages this file itself. Move it with Ollama")
    source, entry = models.locate(model), read()["models"].get(model)
    single = bool(entry and entry["file"])
    files = models.ggufs(model) if single else [f for f in sorted(source.rglob("*")) if f.is_file()]
    if any(f.is_symlink() for f in files):
        raise ValueError("This folder belongs to a download cache that other programs use. Download the model again "
                         "into the folder you want")
    if inside(source, target) and (source.parent == Path(target) or single):
        raise ValueError(f"{model} is already in {target}")
    size = sum(f.stat().st_size for f in files)
    if size > shutil.disk_usage(target).free - 2 * 2**30:
        raise ValueError(f"{target} does not have {size / 1e9:.1f} GB free")
    originals.require(model)
    dest, temp = Path(target) / model, Path(target) / f".{model}.moving"
    if dest.exists():
        raise ValueError(f"{dest} already exists")
    shutil.rmtree(temp, ignore_errors=True)
    try:
        for n, f in enumerate(files, 1):
            copy = temp / f.relative_to(source)
            copy.parent.mkdir(parents=True, exist_ok=True)
            print(f"{n}/{len(files)} copying {f.name} {f.stat().st_size / 1e6:,.0f} MB", flush=True)
            shutil.copy2(f, copy)
            originals.writable([copy], True)  # A read-only file could not be cleaned up after a failure.
            if store.digest(copy) != store.digest(f):
                raise ValueError(f"{f.name} was not copied correctly. Nothing was removed")
        into_place(temp, dest)
    except BaseException:
        shutil.rmtree(temp, ignore_errors=True)
        raise
    with store.guard:
        data = read()
        kept = entry or dict(file=None, name=item["name"], source="Folder")
        data["models"][model] = {**kept, "path": str(dest)}
        if Path(target) == models.MODELS and not single:
            data["models"].pop(model)  # Back home, where the lab finds it by its name.
        write(data)
    locked = bool((known_ := originals.record(model)) and known_["locked"])
    originals.writable(files, True)
    for f in files:  # Only the files that were copied and compared.
        f.unlink()
    if not single:
        for folder in sorted((p for p in source.rglob("*") if p.is_dir()), reverse=True):
            folder.rmdir()
        source.rmdir()
    if locked:
        originals.writable(originals.files(model).values(), False)
    print("Moved to", dest, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = p.add_subparsers(dest="action", required=True)
    sub.add_parser("list")
    sub.add_parser("scan")
    s = sub.add_parser("add")
    s.add_argument("path")
    s = sub.add_parser("forget")
    s.add_argument("path")
    s = sub.add_parser("downloads", help="choose where new downloads go")
    s.add_argument("path", nargs="?", default="")
    s = sub.add_parser("move")
    s.add_argument("--model", required=True)
    s.add_argument("--to", required=True)
    args = p.parse_args()
    try:
        if args.action == "move":
            move(args.model, args.to)
        elif args.action == "add":
            print(add(args.path))
        elif args.action == "forget":
            forget(args.path)
        elif args.action == "downloads":
            choose(args.path)
        elif args.action == "scan":
            print(scan())
        for row in listing() if args.action != "move" else []:
            state = "" if row["connected"] else "  NOT CONNECTED"
            print(f"{row['path']}  {row['models']} models{'  downloads go here' * row['downloads']}{state}")
    except KeyError as e:
        raise SystemExit(f"Stopped: {e.args[0]} is not in the list") from e
    except (ValueError, OSError) as e:
        sys.exit(f"Stopped: {e}")
