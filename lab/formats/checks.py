"""The rules after quantizing. Each check returns one row: {name, ok, detail, why}.

`ok` is True, False, or None. None means "look at this yourself" or "could not be checked here", and
the detail says which. Nothing is ever reported as good without being measured.
The cut-offs are this lab's own. They are not a standard. A scored test has the last word.
"""

import json
import re
import shutil
import socket
import subprocess
import time
import urllib.request
import zipfile
from pathlib import Path

from .. import layers, surgery

LOSS_FINE, LOSS_HIGH = 0.05, 0.2  # Added loss per word piece. 0.2 is about 22% more perplexity.
UNROUNDED = 0.02  # Share of the layer weights that may stay at full size without a remark.
WHY = dict(
    file="A half-written file can still look fine in a folder.",
    layers="A tool can skip layers and only print a warning.",
    bits="Shows whether the layers really were rounded to what you asked for.",
    size="Much bigger means that parts were not rounded. Much smaller means that something is missing.",
    numbers="One broken number (NaN or infinity) can ruin every answer.",
    words="A different word list gives the model other words than you typed.",
    template="A changed chat template is a common reason for bad answers after converting.",
    answers="The file must work in the program that will use it.",
    same="How often the copy would choose the same next word as the original.",
    loss="How much less sure the copy is about real text. Lower is better, and below zero is chance.",
)


def row(key, name, ok, detail):
    return dict(id=key, name=name, ok=ok, detail=detail, why=WHY[key])


def plain(name):
    """The published Gemma 4 files put the text model one level deeper."""
    return name.replace("model.language_model.", "model.")


def originals(source):
    """Every weight table inside the text layers of the original: name -> (count, bytes)."""
    from ..models import SKIPPED

    out = {}
    for t in layers.tensors(source):
        if (re.search(r"\.layers\.\d+\.", t["name"]) and t["name"].endswith(".weight") and len(t["shape"]) == 2
                and not any(re.search(p, t["name"]) for p in SKIPPED)):  # fmt: skip
            out[plain(t["name"])[: -len(".weight")]] = (t["shape"][0] * t["shape"][1], t["bytes"])
    return out


def rounded(source, made):
    """Bits per weight of every layer table in the copy, from the file headers only.

    Works on any safetensors format: the largest tensor that belongs to a table holds its weights.
    """
    tables, found = originals(source), {}
    if files := sorted(made.glob("*.gguf")):
        for t in layers.read(made, files)[1]:
            if t["name"].startswith("blk.") and len(t["shape"]) == 2:
                found[t["name"]] = (t["bytes"] * 8 / t["parameters"], t["parameters"])
        return tables, found
    groups = {}
    for t in layers.tensors(made):
        parent = plain(t["name"]).rsplit(".", 1)[0]
        while parent and parent not in tables and "." in parent:
            shorter = parent.rsplit(".", 1)[0]
            if shorter not in tables:
                break
            parent = shorter
        groups[parent] = max(groups.get(parent, 0), t["bytes"])
    # GPT-QModel shortens names: q_proj becomes q, o_proj becomes out.
    short = {re.sub(r"\.o$", ".out", re.sub(r"_proj$", "", n)): n for n in tables}
    for name, size in groups.items():
        name = name if name in tables else short.get(name)
        if name:
            found[name] = (size * 8 / tables[name][0], tables[name][0])
    return tables, found


def weights_of(folder):
    kinds = ("*.safetensors", "*.gguf", "*.onnx", "*.onnx.data", "openvino_model.bin", "openvino_model.xml", "*.pt",
             "*.litertlm", "*.tflite", "*.rkllm", "*.hef", "*.har")  # fmt: skip
    return sorted({p for k in kinds for p in folder.glob(k)})


def check_file(made):
    files = weights_of(made)
    if not files:
        return row("file", "The file opens", False, "No model file was found in this folder")
    try:
        for f in files:
            if f.stat().st_size == 0:
                raise ValueError(f"{f.name} is empty")
            if f.suffix == ".pt" and not zipfile.is_zipfile(f):
                raise ValueError(f"{f.name} is not a complete PyTorch file")
        for t in layers.tensors(made):
            if t["bytes"] < 0:
                raise ValueError(f"{t['name']} has a wrong size")
        for f in made.glob("*.safetensors"):
            with f.open("rb") as h:
                start = int.from_bytes(h.read(8), "little")
                header = json.loads(h.read(start))
            end = max((t["data_offsets"][1] for n, t in header.items() if n != "__metadata__"), default=0)
            if f.stat().st_size != 8 + start + end:
                raise ValueError(f"{f.name} is cut off or too long")
        if g := sorted(made.glob("*.gguf")):
            layers.read(made, g)
    except Exception as e:
        return row("file", "The file opens", False, str(e))
    size = sum(f.stat().st_size for f in files) / 2**20
    known = any(f.suffix in (".safetensors", ".gguf", ".pt") for f in files)
    note = "" if known else ". The inside of this file type is only checked by running it"
    return row("file", "The file opens", True, f"{len(files)} file(s), {size:,.0f} MB{note}")


def check_layers(source, made, bits):
    """Count, bits and leftovers. Two rows."""
    readable = any(made.glob("*.safetensors")) or any(made.glob("*.gguf"))
    if not readable:
        note = "This file type cannot be read here without its own program"
        return [row("layers", "Every layer is there", None, note), row("bits", "The number of bits", None, note)]
    tables, found = rounded(source, made)
    if any(made.glob("*.gguf")):
        count = lambda names, p: len({m[1] for n in names if (m := re.search(p, n))})  # noqa: E731
        want, have = count(tables, r"\.layers\.(\d+)\."), count(found, r"^blk\.(\d+)\.")
        first = row("layers", "Every layer is there", want == have, f"{have} of {want} layers")
    else:
        missing = sorted(set(tables) - set(found))
        detail = f"{len(found)} of {len(tables)} weight tables"
        if missing:
            detail += f". Missing: {', '.join(missing[:3])}"
        first = row("layers", "Every layer is there", not missing, detail)
    total = sum(n for _, n in found.values())
    if not total:
        return [first, row("bits", "The number of bits", False, "No weight tables were found")]
    average = sum(b * n for b, n in found.values()) / total
    full = [n for n, (b, _) in found.items() if b >= 15]
    share = sum(found[n][1] for n in full) / total
    detail = f"{average:.2f} bits per weight on average, {share:.0%} left at full size"
    ok = True if bits is None else abs(average - bits) <= max(0.35, bits * 0.12)
    if bits is None:
        ok, detail = None, detail + ". Say what was asked for to judge this"
    else:
        detail += f". Asked for {bits:g}"
        if not ok and bits < average <= bits * 2 and share <= UNROUNDED:
            why = "llama.cpp uses a larger type where a row does not fit its blocks" if any(made.glob("*.gguf")) \
                else "Every layer was rounded, but the file also stores filler or larger types"  # fmt: skip
            ok, detail = None, f"{detail}. {why}"
        if bits < 15 and share > UNROUNDED:
            ok, detail = False, detail + f". Not rounded: {', '.join(full[:3])}"
    return [first, row("bits", "The number of bits", ok, detail)]


def expected(source, bits, whole):
    """The smallest and largest sensible size in bytes."""
    from ..models import SKIPPED

    tables = originals(source)
    count = sum(n for n, _ in tables.values())
    text = [t for t in layers.tensors(source) if not any(re.search(p, t["name"]) for p in SKIPPED)]
    rest = sum(t["bytes"] for t in text) - sum(b for _, b in tables.values())
    low = 0.9 * count * bits / 8 + (0.9 * rest * bits / 16 if whole else 0.95 * rest)
    # Scales take room, and a model that shares its word table with the output may store it twice.
    return low, 1.35 * count * bits / 8 + 1.05 * rest + (rest if whole else 0)


def check_size(source, made, bits, whole, rounded_well=False):
    """Too large is only a note when the bits row already showed that every layer was rounded."""
    size = sum(f.stat().st_size for f in weights_of(made))
    before = sum(t["bytes"] for t in layers.tensors(source))
    detail = f"{size / 2**20:,.0f} MB, {size / before:.0%} of the original"
    if bits is None:
        return row("size", "The size", None, detail)
    low, high = expected(source, bits, whole)
    ok = None if size > high and rounded_well else low <= size <= high
    return row("size", "The size", ok,
               f"{detail}. Expected {low / 2**20:,.0f} to {high / 2**20:,.0f} MB")  # fmt: skip


def check_numbers(made):
    files = sorted(made.glob("*.safetensors"))
    if not files:
        note = "llama.cpp checks the numbers while it loads the file" if any(made.glob("*.gguf")) else \
            "This file type is only checked through its answers"  # fmt: skip
        return row("numbers", "No broken numbers", None, note)
    import torch
    from safetensors import safe_open

    bad, seen = [], 0
    for f in files:
        with safe_open(f, "pt") as h:
            for name in h.keys():
                value = h.get_tensor(name)
                if not value.is_floating_point():
                    continue
                seen += 1
                value = value.float()  # Also covers the 8-bit floating point types.
                if not bool(torch.isfinite(value).all()):
                    bad.append(name)
                elif value.numel() and re.search(r"(scale|scales)$", name) and bool((value == 0).all()):
                    bad.append(name + " (all zero)")
    detail = f"{seen} tables with floating point numbers read"
    if bad:
        detail += f". Broken: {', '.join(bad[:4])}"
    return row("numbers", "No broken numbers", not bad, detail)


CHAT = [dict(role="user", content="Hello, who are you?"), dict(role="assistant", content="A test."),
        dict(role="user", content="1 + 1 = ?")]  # fmt: skip


def words(folder):
    """What the tokenizer does with the probe texts, and the finished chat text."""
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(folder, local_files_only=True)
    ids = [tokenizer(t)["input_ids"] for t in surgery.PROBES]
    chat = None
    if tokenizer.chat_template:
        chat = tokenizer.apply_chat_template(CHAT, tokenize=False, add_generation_prompt=True)
    return ids, chat


def check_words(source, made):
    if any(made.glob("*.gguf")):
        return []  # Read from the running server instead.
    if not (made / "tokenizer.json").exists() and not (made / "tokenizer_config.json").exists():
        note = "The copy has no tokenizer beside it. The program that runs it must bring its own"
        return [row("words", "The same words", None, note), row("template", "The same chat template", None, note)]
    try:
        (ids, chat), (new_ids, new_chat) = words(source), words(made)
    except Exception as e:
        return [row("words", "The same words", False, f"The tokenizer does not open: {e}"[:300])]
    same = ids == new_ids
    out = [row("words", "The same words", same,
               f"{len(ids)} texts split into {'the same' if same else 'different'} word pieces")]  # fmt: skip
    if chat is None:
        return [*out, row("template", "The same chat template", new_chat is None, "The original has no chat template")]
    same = chat == new_chat
    return [*out, row("template", "The same chat template", same,
                      "A short chat gives " + ("the same text" if same else "a different text"))]  # fmt: skip


def judge(before, after, sizes):
    """Compare two measurements of runner.measure. Uses the same sums and labels as lab.surgery."""
    total = agree = change = 0
    for old, new, size in zip(before["rows"], after["rows"], sizes):
        total += len(old["top"])
        agree += sum(a == b for a, b in zip(old["top"], new["top"]))
        if old.get("loss") is not None and new.get("loss") is not None:
            change += (new["loss"] - old["loss"]) * (size - 1)
    share = agree / total
    label = surgery.verdict(share)
    ok = {"Barely changes": True, "Small change": True, "Large change": None}.get(label, False)
    out = [row("same", "The same next word", ok, f"{share:.1%} of {total} places. {label}")]
    if all(r.get("loss") is not None for r in after["rows"]):
        change /= sum(s - 1 for s in sizes)
        ok = True if change <= LOSS_FINE else None if change <= LOSS_HIGH else False
        out.append(row("loss", "Added loss", ok, f"{change:+.3f} per word piece. Up to {LOSS_FINE} is fine, "
                                                 f"above {LOSS_HIGH} is too much"))  # fmt: skip
    return out


class Gguf:
    """llama-server for one check. It also validates every number of the file while loading."""

    def __init__(self, files, device):
        exe = shutil.which("llama-server")
        if not exe:
            raise ValueError("llama-server not found. Install it: winget install llama.cpp")
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.url = f"http://127.0.0.1:{s.getsockname()[1]}"
        place = ["-dev", "none", "-ngl", "0"] if device == "cpu" else ["-ngl", "99"]
        self.process = subprocess.Popen(
            [exe, "-m", str(files[0]), "--host", "127.0.0.1", "--port", self.url.rsplit(":", 1)[1], "-c", "2048",
             "-np", "1", "--check-tensors", "--jinja", "--no-webui", *place],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)  # fmt: skip
        deadline = time.monotonic() + 240
        while True:
            try:
                with urllib.request.urlopen(self.url + "/health", timeout=2) as r:
                    if r.status == 200:
                        return
            except OSError:
                pass
            if self.process.poll() is not None or time.monotonic() > deadline:
                self.close()
                raise ValueError("llama-server could not load this file")
            time.sleep(0.2)

    def ask(self, path, **body):
        request = urllib.request.Request(self.url + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=120) as r:
            return json.loads(r.read())

    def next(self, ids):
        out = self.ask("/completion", prompt=ids, n_predict=1, temperature=0, top_k=1, cache_prompt=True, return_tokens=True)
        return (out["tokens"] or [None])[0]

    def close(self):
        if self.process.poll() is None:
            self.process.terminate()
            self.process.wait(10)


def measure_gguf(files, source, rows, device):
    """The same measurement through llama.cpp, plus the words and the template inside the file."""
    server = Gguf(files, device)
    try:
        found = [dict(top=[server.next(ids[:n]) for n in range(1, len(ids) + 1)], loss=None, finite=True) for ids in rows]
        answer = list(rows[0][:8])
        for _ in range(12):
            token = server.next(answer)
            if token is None:
                break
            answer.append(token)
        ids, chat = words(source)
        mine = [server.ask("/tokenize", content=t, add_special=True)["tokens"] for t in surgery.PROBES]
        template = server.ask("/apply-template", messages=CHAT)["prompt"] if chat is not None else None
    finally:
        server.close()
    same = mine == ids
    extra = [row("words", "The same words", same, f"{len(ids)} texts split into {'the same' if same else 'different'} word pieces")]
    if chat is not None:
        same = template == chat
        extra.append(row("template", "The same chat template", same,
                         "A short chat gives " + ("the same text" if same else "a different text")))  # fmt: skip
    return dict(rows=found, answer=answer), extra


def reader_of(entry, made):
    """Which program reads this folder. Without a format it is guessed from the files."""
    if entry:
        return entry["tool"] if entry["where"] == "own" else "lab", entry["reader"]
    if any(made.glob("*.gguf")):
        return "lab", "gguf"
    return "lab", "transformers"


def check_answers(source, made, entry, way, texts, device, log):
    from transformers import AutoTokenizer

    from ..devices import cuda
    from . import installed, run

    tool, reader = reader_of(entry, made)
    name = "It loads and answers"
    if entry and (not reader or (way and not way["runs_here"])):
        note = f"{entry['name']} files do not run on this computer. {entry['check']}"
        return [row("answers", name, None, note), row("same", "The same next word", None, note)]
    if tool != "lab" and not installed(tool):
        note = f"The tool that reads this file is not installed: ./start.sh compress install --format {entry['id']}"
        return [row("answers", name, None, note), row("same", "The same next word", None, note)]
    if device in (None, "cpu"):  # The CPU keeps your graphics card free. A few formats cannot use it.
        device = "cpu"
        if way and way["runs_on_gpu"]:
            if (card := cuda()) is None:
                note = "Reading this file needs a usable NVIDIA GPU"
                return [row("answers", name, None, note), row("same", "The same next word", None, note)]
            device = f"cuda:{card}"
    tokenizer = AutoTokenizer.from_pretrained(source, local_files_only=True)
    rows = surgery.encode(tokenizer, texts or surgery.PROBES, False)
    extra = []
    try:
        if reader == "gguf":
            after, extra = measure_gguf(sorted(made.glob("*.gguf")), source, rows, device)
            extra.append(row("numbers", "No broken numbers", True, "llama.cpp read every number while loading"))
        else:
            job = dict(action="measure", reader=reader, folder=str(made), rows=rows, device=device)
            after = run(tool, job, log)
    except Exception as e:
        return [*extra, row("answers", name, False, str(e)[-900:])]
    text = tokenizer.decode(after["answer"][8:], skip_special_tokens=True).strip()
    finite = all(r["finite"] for r in after["rows"])
    out = [*extra, row("answers", name, finite and bool(text),
                       f"Continues a text with: {text[:160]!r}" if finite else "It gives broken numbers")]  # fmt: skip
    before = run("lab", dict(action="measure", reader="transformers", folder=str(source), rows=rows, device="cpu"), log)
    return [*out, *judge(before, after, [len(r) for r in rows])]


def verify(original, made, format=None, variation=None, texts=None, deep=True, device=None, log=None):
    """Every rule, as a list of rows. `deep=False` reads files only and takes seconds.

    Format and variation are read from the copy's model.json when they are not given.
    `texts` replaces the six short probe texts. Use your own for a better picture.
    """
    from . import choose, find

    source, made = Path(original).resolve(), Path(made).resolve()
    if not made.is_dir():
        made = made.parent if made.is_file() else made
    if not any(source.glob("*.safetensors")):
        raise ValueError("The original must be a folder with safetensors files")
    card = made / "model.json"
    info = json.loads(card.read_text(encoding="utf8")) if card.exists() else {}
    format, variation = format or info.get("format"), variation or info.get("variation")
    entry = find(format) if format else None
    way = choose(entry, variation) if entry and variation else None
    bits, whole = (way["bits"], way["whole"]) if way else (None, False)
    first = check_file(made)
    if not first["ok"]:
        return [first]
    layer_rows = check_layers(source, made, bits)
    readable = any(made.glob("*.safetensors")) or any(made.glob("*.gguf"))
    size = check_size(source, made, bits, whole, readable and layer_rows[1]["ok"] is not False)
    rows = [first, *layer_rows, size, check_numbers(made), *check_words(source, made)]
    if deep:
        more = check_answers(source, made, entry, way, texts, device, log)
        again = {r["id"] for r in more}  # A check that ran in the real program replaces the guess.
        rows = [r for r in rows if r["id"] not in again] + more
    return rows


def summary(rows):
    """One word for a list of rows: failed, look or passed."""
    if any(r["ok"] is False for r in rows):
        return "failed"
    return "look" if any(r["ok"] is None for r in rows) else "passed"
