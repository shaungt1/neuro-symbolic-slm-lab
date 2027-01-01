"""Convert a saved checkpoint to GGUF (to run) or ONNX (to inspect)."""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from .devices import llama_devices
from .llama import partial_flags
from .paths import ROOT
from .surgery import numbers

TOOLS = ROOT / "tools" / "llama.cpp"
# Bits per weight are llama.cpp's own approximate figures. Smaller files lose more quality.
QUANTS = {
    "BF16": "16 bits. No loss. Four times the size of 4-bit.",
    "Q8_0": "8 bits. Almost no loss.",
    "Q6_K": "About 6.6 bits. Very small loss.",
    "Q5_K_M": "About 5.7 bits. Small loss.",
    "Q5_K_S": "About 5.5 bits. Slightly smaller than Q5_K_M.",
    "Q4_K_M": "About 4.9 bits. The usual balance of size and quality.",
    "Q4_K_S": "About 4.6 bits. Slightly smaller than Q4_K_M.",
    "IQ4_NL": "4.5 bits. Better with calibration prompts.",
    "IQ4_XS": "4.25 bits. Better with calibration prompts.",
    "Q3_K_L": "About 4.3 bits. Quality loss starts to show.",
    "Q3_K_M": "About 4 bits. Clear quality loss is likely.",
    "Q3_K_S": "About 3.6 bits. Large quality loss is likely.",
    "IQ3_M": "3.66 bits. Use calibration prompts.",
    "Q2_K": "About 3 bits. Expect serious loss.",
    "IQ2_M": "2.7 bits. Use calibration prompts. Expect serious loss.",
}
def room(size, quant):
    """Bytes on the drive while it works: the 16-bit file, and the small file that is written beside it."""
    bits = float(re.search(r"[\d.]+", QUANTS.get(quant, "16"))[0])
    return round(size * 1.05 * (1 if quant == "BF16" else 1 + bits / 16))


PARTS = ("BF16", "Q8_0", "Q6_K", "Q5_K", "Q4_K")


def call(args, **kwargs):
    print("Running", os.path.basename(str(args[0])), *map(str, args[1:]), flush=True)
    code = subprocess.run([str(a) for a in args], **kwargs).returncode
    if code:
        name = os.path.basename(str(args[0]))
        raise ValueError(f"{name} failed with code {code}. The lines above say why")


def llama_build():
    exe = shutil.which("llama-cli")
    if not exe:
        raise ValueError("llama.cpp not found. Install it: winget install llama.cpp")
    out = subprocess.run([exe, "--version"], capture_output=True, text=True)
    match = re.search(r"version: (\d+) \((\w+)\)", out.stdout + out.stderr)
    if not match:
        raise ValueError("Could not read the llama.cpp version")
    return "b" + match[1], match[2]


def converter():
    """Fetch the converter from the same llama.cpp release as the installed programs."""
    tag, commit = llama_build()
    script = TOOLS / "convert_hf_to_gguf.py"
    if script.exists():
        head = subprocess.run(
            ["git", "-C", str(TOOLS), "rev-parse", "HEAD"], capture_output=True, text=True
        ).stdout.strip()
        if head.startswith(commit):
            return script, tag, head
        raise ValueError(
            f"tools/llama.cpp does not match the installed {tag}. Move that folder aside "
            "and run this again."
        )
    TOOLS.parent.mkdir(exist_ok=True)
    call(["git", "-c", "advice.detachedHead=false", "clone", "--quiet", "--depth", "1",
          "--branch", tag, "--filter=blob:none", "--sparse",
          "https://github.com/ggml-org/llama.cpp.git", TOOLS])  # fmt: skip
    call(["git", "-C", TOOLS, "sparse-checkout", "set", "conversion", "gguf-py"])
    return converter()


def gguf(source, dest, opts, records):
    if opts.quant not in QUANTS:
        raise ValueError(f"--quant must be one of {', '.join(QUANTS)}")
    _, tag, commit = converter()
    full = dest / "model-BF16.gguf"
    call([sys.executable, Path(__file__).with_name("gguf_convert.py"), source,
          "--outtype", "bf16", "--outfile", full])  # fmt: skip
    config = json.loads((source / "config.json").read_bytes())
    config = config.get("text_config", config)
    info = dict(quant=opts.quant, llama_cpp=dict(tag=tag, commit=commit), precision="gguf")
    if opts.quant != "BF16":
        extra = []
        if records:
            from transformers import AutoTokenizer

            tokenizer = AutoTokenizer.from_pretrained(source, local_files_only=True)
            text = dest / "calibration.txt"
            text.write_text(
                "\n".join(
                    tokenizer.apply_chat_template(
                        [dict(role="user", content=r.prompt)],
                        tokenize=False,
                        add_generation_prompt=True,
                    )
                    for r in records
                ),
                encoding="utf8",
            )
            matrix = dest / "importance.gguf.dat"
            place = partial_flags(full.stat().st_size, config, llama_devices())
            call(["llama-imatrix", "-m", full, "-f", text, "-o", matrix, *place,
                  "--parse-special"])  # fmt: skip
            extra = ["--imatrix", matrix]
            info["calibrated"] = len(records)
        for flag, value in (("--output-tensor-type", opts.output_type),
                            ("--token-embedding-type", opts.embedding_type)):  # fmt: skip
            if value:
                if value not in PARTS:
                    raise ValueError(f"{flag} must be one of {', '.join(PARTS)}")
                extra += [flag, value.lower()]
                info[flag.strip("-").replace("-", "_")] = value
        if keep := numbers(opts.keep, config.get("num_hidden_layers")):
            if opts.keep_type not in PARTS:
                raise ValueError(f"--keep-type must be one of {', '.join(PARTS)}")
            names = "|".join(map(str, keep))
            extra += ["--tensor-type", rf"blk\.({names})\.={opts.keep_type.lower()}"]
            info.update(kept=keep, kept_type=opts.keep_type)
        call(["llama-quantize", *extra, full, dest / f"model-{opts.quant}.gguf", opts.quant])
        full.unlink()
    info["context"] = config.get("max_position_embeddings")
    return info


def export_python():
    """Create the separate export environment on first use."""
    import transformers

    home = ROOT / "tools" / "export-env"
    python = home / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    ready = home / "ready.txt"
    wanted = f"torch==2.12.0 transformers=={transformers.__version__}"
    if not ready.exists() or ready.read_text().strip() != wanted:
        call(["uv", "venv", "--allow-existing", "--python", "3.12", home])
        call(["uv", "pip", "install", "--system-certs", "--python", python,
              "--index", "https://download.pytorch.org/whl/cpu", *wanted.split(),
              "accelerate", "pydantic", "onnx>=1.21", "onnxscript>=0.7"])  # fmt: skip
        ready.write_text(wanted)
    return python


def onnx(source, dest, opts, records):
    """Export the text model's graph for Netron. Weights stay beside it in model.onnx.data."""
    call([export_python(), "-m", "lab.onnx_export", source, dest, opts.blocks],
         cwd=ROOT, env={**os.environ, "PYTHONUTF8": "1"})  # fmt: skip
    if not opts.blocks:
        return dict(graph="All text layers with the real weights.")
    return dict(graph=f"First {opts.blocks} layers. Real shapes, random weights, small vocabulary.")
