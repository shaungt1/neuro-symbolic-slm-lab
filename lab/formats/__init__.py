"""Every quantization format: what is possible here, install its tool, make a copy, check the copy.

    listing(model_folder)      what can be made, on this computer and for this model
    install("gptq")            the tool in its own environment, away from the lab's packages
    make("gptq", source, dest, "w4", texts)   a new folder. The original is only read
    handover("rkllm", source, dest, "w8a8")   a ready folder for a job on another machine
    checks.verify(source, dest)               the rules after quantizing
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from types import SimpleNamespace

from ..paths import ROOT, STATE
from .catalog import BY_ID, FORMATS, TARGETS, TOOLS

HOMES = STATE / "toolchains"
RUNNER = Path(__file__).with_name("runner.py")
OPTIONS = dict(
    device="cpu, or cuda:0. Left out: the GPU when the tool and this computer have one, else the CPU.",
    iters="AutoRound only. Tuning steps per layer, 200 by default.",
    rows="EXL3 only. Rows of the tool's own calibration text, 100 by default.",
)


def find(id):
    if id not in BY_ID:
        raise ValueError(f"Unknown format {id}. Choose one of {', '.join(BY_ID)}")
    return BY_ID[id]


def choose(entry, variation):
    way = next((v for v in entry["variations"] if v["id"] == variation), None)
    if not way:
        names = ", ".join(v["id"] for v in entry["variations"])
        raise ValueError(f"{entry['name']} has no variation {variation}. Choose one of {names}")
    return way


def home(tool):
    return HOMES / tool


def python(tool):
    """The Python that runs this tool. Tools that the lab already has use the lab's own."""
    if tool not in TOOLS:  # Also "lab".
        return Path(sys.executable)
    return home(tool) / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def wanted(tool):
    return " ".join([*TOOLS[tool]["packages"], TOOLS[tool]["torch"]])


def installed(tool):
    stamp = home(tool) / "ready.json"
    if not stamp.exists() or not python(tool).exists():
        return None
    info = json.loads(stamp.read_text(encoding="utf8"))
    return info if info["wanted"] == wanted(tool) else None


def gpus():
    from ..devices import nvidia

    return nvidia()


def config_of(folder):
    path = Path(folder) / "config.json"
    if not path.exists():
        return {}
    full = json.loads(path.read_bytes())
    return dict(full.get("text_config", full), model_type=full.get("model_type"))


def family(entry, folder):
    """Whether the tool's own documents mention this kind of model. Silence is not a yes."""
    config = config_of(folder)
    kind = config.get("model_type")
    if not kind:
        return dict(model_type=None, supported=None, note="This folder has no config.json to read")
    table = entry["families"].get(f"{kind}:table") if config.get("hidden_size_per_layer_input") else None
    note = table or entry["families"].get(kind)
    if not note:
        return dict(model_type=kind, supported=None, note="Not checked")
    return dict(model_type=kind, supported={"yes": True, "no:": False}.get(note[:3].strip(",")), note=note)


def state(entry, cards=None):
    """ready, installable or elsewhere, and why."""
    cards = gpus() if cards is None else cards
    if entry["where"] == "elsewhere":
        return "elsewhere", f"Needs: {entry['needs']}."
    if entry["gpu"] and not cards:
        return "elsewhere", "Needs a computer with an NVIDIA GPU. None was found here."
    if entry["id"] == "gguf":
        if shutil.which("llama-quantize"):
            return "ready", "llama.cpp is installed."
        return "installable", "llama.cpp is missing. Install it: winget install llama.cpp"
    if entry["where"] == "lab":
        try:
            return "ready", f"{entry['id']} {version(entry['id'])} is part of this lab."
        except PackageNotFoundError:
            return "installable", "Missing from the lab's packages. Run: ./start.sh setup"
    tool = entry["tool"]
    if installed(tool):
        return "ready", f"Installed in {home(tool)}."
    if sys.platform not in TOOLS[tool]["systems"]:
        return "elsewhere", f"The lab has no install recipe for this system. Needs: {entry['needs']}."
    return "installable", f"One command, in its own environment: ./start.sh compress install --format {entry['id']}"


def listing(model=None):
    """Everything the UI shows. `model` is the folder of the model that would be converted."""
    cards, rows = gpus(), []
    for entry in FORMATS:
        now, why = state(entry, cards)
        rows.append({
            **{k: entry[k] for k in ("id", "name", "plain", "hardware", "needs", "check", "limits", "tested")},
            "tool": entry["tool"], "state": now, "why": why, "targets": [t for t, _, ids in TARGETS if entry["id"] in ids],
            "sources": [dict(label=label, url=url) for label, url in entry["sources"]],
            "family": family(entry, model) if model else None,
            "variations": [{k: v[k] for k in ("id", "name", "bits", "note", "calibration", "gpu", "tested")}
                           for v in entry["variations"]],
        })  # fmt: skip
    return rows


def install(id, say=print):
    """Build the tool's environment. Several GB for tools that bring their own PyTorch."""
    entry = find(id)
    tool = entry["tool"]
    if entry["where"] != "own":
        raise ValueError(f"{entry['name']}: nothing to install here. {state(entry)[1]}")
    now, why = state(entry)
    if now == "elsewhere":
        raise ValueError(f"{entry['name']}: {why}")
    if now == "ready":
        say(f"{tool} is already installed")
        return python(tool)
    if not shutil.which("uv"):
        raise ValueError("uv is needed to install tools. See https://docs.astral.sh/uv/")
    folder, recipe = home(tool), TOOLS[tool]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "ready.json").unlink(missing_ok=True)
    from ..export import call

    call(["uv", "venv", "--allow-existing", "--python", "3.12", folder])
    call(["uv", "pip", "install", "--system-certs", "--python", python(tool),
          "--torch-backend", recipe["torch"], *recipe["packages"]])  # fmt: skip
    listed = subprocess.run(["uv", "pip", "freeze", "--python", str(python(tool))],
                            capture_output=True, text=True, check=True).stdout.split("\n")  # fmt: skip
    (folder / "ready.json").write_text(
        json.dumps(dict(wanted=wanted(tool), packages=[p for p in listed if p.strip()])), encoding="utf8")
    say(f"Installed {tool} in {folder}")
    return python(tool)


def run(tool, job, log=None):
    """Run runner.py in the tool's environment and return its report. The job travels in a file."""
    with tempfile.TemporaryDirectory(prefix="lab-format-", ignore_cleanup_errors=True) as folder:
        report = Path(folder) / "report.json"
        path = Path(folder) / "job.json"
        path.write_text(json.dumps(dict(job, root=str(ROOT), report=str(report))), encoding="utf8")
        env = {**os.environ, "PYTHONUTF8": "1", "HF_HUB_OFFLINE": "1", "TOKENIZERS_PARALLELISM": "false",
               "TEMP": folder, "TMP": folder, "TMPDIR": folder}  # Tools leave work files behind. This removes them.
        lines = []
        process = subprocess.Popen([str(python(tool)), "-u", "-P", str(RUNNER), str(path)], env=env, cwd=folder,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                   encoding="utf8", errors="replace")  # fmt: skip
        try:
            for line in process.stdout:
                lines = [*lines[-60:], line.rstrip()]
                if log:
                    log(line.rstrip())
            code = process.wait()
        finally:
            if process.poll() is None:
                process.kill()
        if code or not report.exists():
            tail = "\n".join([line for line in lines if line.strip()][-12:])
            raise ValueError(f"The tool stopped with code {code}. Its last lines:\n{tail}")
        return json.loads(report.read_text(encoding="utf8"))


def device_for(entry, way, asked):
    from ..devices import cuda

    if asked:
        if way["gpu"] and asked == "cpu":
            raise ValueError(f"{way['name']} needs a GPU")
        return asked
    if entry["where"] == "own" and "+cu" not in " ".join((installed(entry["tool"]) or {}).get("packages", [])):
        gpu = None  # This environment has no GPU build of PyTorch.
    else:
        gpu = cuda()
    if gpu is None and (way["gpu"] or entry["gpu"]):
        raise ValueError(f"{way['name']} needs a usable NVIDIA GPU")
    return "cpu" if gpu is None else f"cuda:{gpu}"


def snapshot(folder):
    return {str(p.relative_to(folder)): (p.stat().st_size, p.stat().st_mtime_ns)
            for p in sorted(folder.rglob("*")) if p.is_file()}  # fmt: skip


def places(source, dest):
    source, dest = Path(source).resolve(), Path(dest).resolve()
    if not any(source.glob("*.safetensors")) or not (source / "config.json").exists():
        raise ValueError("Start from an unquantized model: a folder with config.json and safetensors files")
    if "quantization_config" in json.loads((source / "config.json").read_bytes()):
        raise ValueError("This model is already quantized. Rounding twice only adds damage. Use its parent")
    if dest.exists():
        raise ValueError(f"{dest} already exists. Choose a new name")
    if dest.is_relative_to(source):
        raise ValueError("The result cannot be saved inside the original")
    return source, dest


def make(id, model_folder, out_folder, variation, calibration=None, options=None, info=None, log=print):
    """Make a quantized copy in a new folder and describe it in model.json.

    `calibration` is a list of example texts. `info` is added to model.json by the caller.
    """
    entry = find(id)
    way, options = choose(entry, variation), dict(options or {})
    texts = [t for t in calibration or [] if t.strip()]
    if unknown := set(options) - set(OPTIONS):
        raise ValueError(f"Unknown options: {', '.join(sorted(unknown))}. Known: {', '.join(OPTIONS)}")
    now, why = state(entry)
    if now == "elsewhere":
        raise ValueError(f"{entry['name']} cannot be made here. {why} Use the hand-over folder instead")
    if now == "installable":
        raise ValueError(f"{entry['name']} is not installed. {why}")
    from .. import folders

    source, dest = places(model_folder, out_folder)
    if (fit := family(entry, source))["supported"] is False:
        raise ValueError(f"{entry['name']} does not support this model. {fit['note'][4:]}")
    if way["calibration"] and not texts:
        raise ValueError(f"{entry['name']} {way['name']} needs calibration: example texts like the ones the model will see")
    before, around = snapshot(source), {p.name for p in source.parent.iterdir()}
    staging = dest.with_name(f".{uuid.uuid4().hex}.{os.getpid()}")  # lab/jobs.py removes this name after a crash.
    staging.parent.mkdir(parents=True, exist_ok=True)
    started = time.time()
    made = dict(method="format", format=id, variation=variation, bits=way["bits"], precision=id,
                base=source.name, calibrated=len(texts), tool=entry["tool"])  # fmt: skip
    try:
        if entry["action"] == "gguf":
            from .. import export

            staging.mkdir()
            opts = SimpleNamespace(quant=way["setting"], output_type="", embedding_type="", keep="", keep_type="")
            made.update(export.gguf(source, staging, opts, [SimpleNamespace(prompt=t) for t in texts]))
        else:
            device = device_for(entry, way, options.pop("device", None))
            made["device"] = device
            run(entry["tool"], dict(action=entry["action"], source=str(source), dest=str(staging),
                                    setting=way["setting"], texts=texts, device=device, options=options), log)  # fmt: skip
        if snapshot(source) != before:
            raise ValueError("The tool changed the original folder. The result was thrown away. Check the original")
        strays = [p.name for p in source.parent.iterdir()
                  if p.name not in around and p.name.startswith(source.name)]  # fmt: skip
        if strays:
            raise ValueError(f"The tool also wrote beside the original: {', '.join(strays)}. Look at it and remove it")
        if not staging.is_dir() or not any(p.is_file() for p in staging.rglob("*")):
            raise ValueError("The tool finished without saving a model")
        shutil.rmtree(staging / "cache", ignore_errors=True)
        made.update(seconds=round(time.time() - started),
                    packages=(installed(entry["tool"]) or {}).get("packages") if entry["where"] == "own" else None,
                    output_bytes=sum(p.stat().st_size for p in staging.rglob("*") if p.is_file()))  # fmt: skip
        made.update(info or {})
        (staging / "model.json").write_text(json.dumps(made, indent=2, default=str), encoding="utf8")
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    finally:
        shutil.rmtree(staging.with_name(staging.name + "-work"), ignore_errors=True)  # EXL3's work files.
    folders.finish(staging, dest)  # Outside the block above: from here on the model is kept, whatever happens.
    return dict(folder=str(dest), info=made)


def handover(id, model_folder, out_folder, variation, calibration=None, copy=False):
    """A folder to take to another machine: instructions, the exact script, texts and the import check."""
    from .elsewhere import write

    entry = find(id)
    way = choose(entry, variation)
    source, dest = places(model_folder, out_folder)
    return write(entry, way, source, dest, [t for t in calibration or [] if t.strip()], copy)
