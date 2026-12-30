"""Download pinned original checkpoints, resuming interrupted transfers."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

CATALOG = json.loads(Path(__file__).with_name("catalog.json").read_text())
FILES = [
    "config.json",
    "generation_config.json",
    "chat_template.jinja",
    "tokenizer_config.json",
    "processor_config.json",
    "tokenizer.json",
    "model.safetensors",
]


def download(key):
    repo, revision, size, checksum, _ = CATALOG[key]
    from . import folders, models, originals

    # Continue where an earlier copy is. Otherwise use the folder chosen for downloads.
    folder = models.locate(key)
    if not folder.is_dir():
        folder = folders.downloads() / key
    folder.mkdir(parents=True, exist_ok=True)
    originals.forget(key)
    for name in FILES:
        target = folder / name
        temp = folder / (name + ".part")
        print(key, name, flush=True)
        if not target.exists() and not (
            name == FILES[-1] and temp.exists() and temp.stat().st_size == size
        ):
            subprocess.run(
                [
                    "curl",
                    "-fsSL",
                    "--retry",
                    "4",
                    "--speed-time",
                    "60",
                    "--speed-limit",
                    "1024",
                    "-C",
                    "-",
                    "-o",
                    str(temp),
                    f"https://huggingface.co/{repo}/resolve/{revision}/{name}",
                ],
                check=True,
            )
        source = target if target.exists() else temp
        if name == FILES[-1]:
            with source.open("rb") as f:
                if (
                    source.stat().st_size != size
                    or hashlib.file_digest(f, "sha256").hexdigest() != checksum
                ):
                    raise ValueError(
                        f"Bad checkpoint: move {source} aside before retrying"
                    )
        elif name.endswith(".json"):
            json.loads(source.read_bytes())
        if source == temp:
            temp.replace(target)
    (folder / "revision.txt").write_text(revision)
    if folder.parent != models.MODELS:
        folders.scan(only=str(folder.parent))
    originals.protect(key, {FILES[-1]: checksum})
    print(key, "verified", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("key", choices=[*CATALOG, "all"])
    key = parser.parse_args().key
    for k in CATALOG if key == "all" else [key]:
        download(k)
