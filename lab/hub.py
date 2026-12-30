"""Find and download original models from Hugging Face. Every file is pinned and checked.

python -m lab.hub search "qwen3 0.6b"
python -m lab.hub download --repo Qwen/Qwen3-0.6B --name qwen3-0.6b
"""

import argparse
import hashlib
import json
import re
import shutil
import subprocess
from urllib.parse import quote

from . import folders, keys, originals
from .download import CATALOG, download
from .paths import MODELS
from .store import NAME

SITE = "https://huggingface.co"
REPO = r"^[A-Za-z0-9][\w.-]{0,95}/[A-Za-z0-9][\w.-]{0,95}$"
WANTED = re.compile(r"^(config|generation_config|tokenizer|tokenizer_config|special_tokens_map|added_tokens|vocab|"
                    r"processor_config|preprocessor_config|model\.safetensors\.index)\.json$|^merges\.txt$|^vocab\.txt$|"
                    r"^tokenizer\.model$|^chat_template\.jinja$|^LICENSE(\.\w+)?$|^model(-\d+-of-\d+)?\.safetensors$")  # fmt: skip


def curl(url, *args):
    # curl continues a partial file and retries, which large weights need.
    # The key goes in through standard input, because other programs can read a command line.
    key = keys.token()
    head = f'header = "Authorization: Bearer {key}"'.encode() if key else b""
    return subprocess.run(["curl", "-fsSL", "--retry", "3", "-K", "-", *args, url], input=head, capture_output=True)


def get(path):
    out = curl(SITE + path, "--max-time", "30")
    if out.returncode:
        if out.returncode == 22:
            raise ValueError("Hugging Face refused the request. The model may not exist, or needs an accepted licence "
                             "and a Hugging Face key in Settings")  # fmt: skip
        raise ValueError("Hugging Face could not be reached. Check the internet connection")
    return json.loads(out.stdout)


def search(words):
    rows = get(f"/api/models?search={quote(words)}&filter=safetensors&pipeline_tag=text-generation"
               "&sort=downloads&limit=20")  # fmt: skip
    return [dict(repo=r["id"], downloads=r.get("downloads"), likes=r.get("likes"), gated=bool(r.get("gated")),
                 have=bool(owned(r["id"]))) for r in rows]  # fmt: skip


def owned(repo):
    from .models import registry

    return next((m["id"] for m in registry() if m["repo"] == repo and (m["ready"] or m["bytes"] and m["id"] not in CATALOG)),
                None)  # fmt: skip


def details(repo, revision="main"):
    """The exact files that would be downloaded, and whether the lab can run the model."""
    if not re.fullmatch(REPO, repo):
        raise ValueError("Write the model as owner/name, for example Qwen/Qwen3-0.6B")
    if not re.fullmatch(r"[\w.-]{1,64}", revision):
        raise ValueError("Unknown revision")
    info = get(f"/api/models/{repo}/revision/{revision}?blobs=true")
    files = [dict(name=f["rfilename"], size=f.get("size") or 0, sha256=(f.get("lfs") or {}).get("sha256"))
             for f in info["siblings"] if WANTED.fullmatch(f["rfilename"])]  # fmt: skip
    names = {f["name"] for f in files}
    config = info.get("config") or {}
    problems = []
    if not any(n.endswith(".safetensors") for n in names):
        problems.append("It has no safetensors weights. Other weight files can hide programs, so they are refused")
    if "tokenizer.json" not in names:
        problems.append("It has no tokenizer.json, which the lab needs")
    if config.get("auto_map"):
        problems.append("It needs its own Python code to run, which the lab never executes")
    if info.get("gated") and not keys.token():
        problems.append("You must accept its licence on Hugging Face and add a Hugging Face key in Settings first")
    size = sum(f["size"] for f in files)
    home = folders.downloads()
    free = shutil.disk_usage(home if home.exists() else home.parent).free
    if size > free - 5 * 2**30:
        problems.append(f"It needs {size / 1e9:.1f} GB and only {free / 1e9:.1f} GB is free")
    return dict(repo=repo, revision=info["sha"], files=files, bytes=size, free=free, problems=problems,
                family=config.get("model_type"), licence=(info.get("cardData") or {}).get("license"),
                name=re.sub(r"[^A-Za-z0-9_-]+", "-", repo.split("/")[1]).lower()[:64].strip("-"),
                have=owned(repo), folder=str(home))  # fmt: skip


def fetch(repo, name, revision="main"):
    if not re.fullmatch(NAME, name) or name in CATALOG:
        raise ValueError("Choose another name. Use letters, numbers, - and _")
    info = details(repo, revision)
    if info["problems"]:
        raise ValueError(". ".join(info["problems"]))
    folder = folders.downloads() / name
    if (folder / "source.json").exists() and json.loads((folder / "source.json").read_bytes())["repo"] != repo:
        raise ValueError(f"{name} is already used by another model")
    if folder.exists() and not (folder / "source.json").exists():
        raise ValueError(f"The folder {folder} already exists")
    originals.forget(name)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "source.json").write_text(json.dumps(dict(
        name=repo.split("/")[1], repo=repo, revision=info["revision"], licence=info["licence"], files=info["files"],
    ), indent=2), "utf8")  # fmt: skip
    fresh = set()  # Files whose checksum was compared just now.
    for n, f in enumerate(info["files"], 1):
        target, part = folder / f["name"], folder / (f["name"] + ".part")
        print(f"{n}/{len(info['files'])} {f['name']} {f['size'] / 1e6:,.0f} MB", flush=True)
        if target.exists() and target.stat().st_size == f["size"]:
            continue
        if not (part.exists() and part.stat().st_size == f["size"]):
            out = curl(f"{SITE}/{repo}/resolve/{info['revision']}/{quote(f['name'])}", "-C", "-", "-o", str(part),
                       "--speed-time", "60", "--speed-limit", "1024")  # fmt: skip
            if out.returncode:
                raise ValueError(f"{f['name']} did not finish. Start the download again to continue it")
        if part.stat().st_size != f["size"]:
            raise ValueError(f"{f['name']} has the wrong size. Delete {part} and start again")
        if f["sha256"]:
            with part.open("rb") as h:
                if hashlib.file_digest(h, "sha256").hexdigest() != f["sha256"]:
                    raise ValueError(f"{f['name']} is damaged. Delete {part} and start again")
        part.replace(target)
        fresh.add(f["name"])
    if folder.parent != MODELS:
        folders.scan(only=str(folder.parent))
    originals.protect(name, {f["name"]: f["sha256"] for f in info["files"] if f["sha256"] and f["name"] in fresh})
    print("Saved", folder, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = p.add_subparsers(dest="action", required=True)
    s = sub.add_parser("search")
    s.add_argument("words")
    s = sub.add_parser("details")
    s.add_argument("--repo", required=True)
    s = sub.add_parser("download")
    s.add_argument("--repo", default="")
    s.add_argument("--name", default="")
    s.add_argument("--revision", default="main")
    s.add_argument("--catalog", choices=list(CATALOG), help="one of the lab's pinned Gemma models")
    args = p.parse_args()
    try:
        if args.action == "search":
            for r in search(args.words):
                print(r["repo"], f"{r['downloads']:,} downloads", "needs licence" if r["gated"] else "")
        elif args.action == "details":
            print(json.dumps(details(args.repo), indent=2))
        elif args.catalog:
            download(args.catalog)
        else:
            fetch(args.repo, args.name or details(args.repo)["name"], args.revision)
    except ValueError as e:
        raise SystemExit(f"Stopped: {e}") from e
