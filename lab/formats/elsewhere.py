"""Hand-over folders: everything a person or an agent needs to make a format on another machine.

The scripts follow the vendor's own pages. None of them was run by this lab, and every README says so.
"""

import json
import shutil

from .. import surgery

SCRIPTS = {
    "mlx": ("""python3 -m venv .venv && . .venv/bin/activate
pip install "mlx-lm==0.32.2"
mlx_lm.convert --model "$MODEL" --mlx-path "$OUT" {setting}
""", "A Mac with an Apple chip."),
    "litert": ("""python3 -m venv .venv && . .venv/bin/activate
pip install "litert-torch==0.12.0"
# Gemma 4 E2B and E4B: Google's page adds these two options, because LiteRT-LM needs its own chat template:
#   --externalize_embedder --jinja_chat_template_override=litert-community/gemma-4-E2B-it-litert-lm
litert-torch export_hf --model="$MODEL" --output_dir="$OUT" --quantization_recipe={setting} "$@"
""", "Linux. Ubuntu inside Windows (WSL) is Linux too."),
    "qnn": ("""python3 -m venv .venv && . .venv/bin/activate
pip install "litert-torch==0.12.0" "ai-edge-litert[npu-sdk]"
# First follow Google's "LiteRT Qualcomm Integration" page to set up the SDK.
SOC="${{SOC:-SM8750}}"   # Your chip.
litert-torch export_hf --model="$MODEL" --output_dir="$OUT" --split_cache --externalize_embedder \\
  --quantization_recipe='' --aot_backend=qualcomm --aot_soc_model="$SOC" "$@"
""", "Linux with Qualcomm's SDK."),
    "rkllm": ("""python3 -m venv .venv && . .venv/bin/activate
# Python must be 3.10, 3.11 or 3.12. The toolkit comes from Rockchip's repository.
git clone --depth 1 https://github.com/airockchip/rknn-llm.git
export BUILD_CUDA_EXT=0
pip install -r rknn-llm/rkllm-toolkit/packages/requirements.txt
pip install rknn-llm/rkllm-toolkit/packages/rkllm_toolkit-2.0.0-cp3"$(python -c 'import sys;print(sys.version_info[1])')"-*-linux_x86_64.whl
mkdir -p "$OUT"
python convert.py "$MODEL" "$OUT/model.rkllm" --target "${{TARGET:-rk3588}}" --cores "${{CORES:-3}}" --dtype {setting}
""", "Linux on a normal PC (x86-64). The board only runs the result."),
    "coreml": ("""python3 -m venv .venv && . .venv/bin/activate
pip install "coremltools==9.0" "torch==2.7.0" "transformers==4.44.2" "numpy<2" safetensors
python convert.py "$MODEL" "$OUT" --bits {setting}
""", "A Mac with macOS 15 or newer."),
    "aqlm": ("""git clone --depth 1 https://github.com/Vahe1994/AQLM.git && cd AQLM
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
export CUDA_VISIBLE_DEVICES="${{CUDA_VISIBLE_DEVICES:-0}}"
# DATASET is a dataset name that the project knows, or a path to your own prepared data. See its README.
python main.py "$MODEL" "${{DATASET:?Set DATASET}}" --nsamples=1024 --val_size=128 --num_codebooks=1 \\
  --nbits_per_codebook=16 --in_group_size=8 --relative_mse_tolerance=0.01 --finetune_batch_size=32 \\
  --finetune_max_epochs=10 --finetune_early_stop=3 --finetune_keep_best --local_batch_size=1 \\
  --offload_activations --resume --save "$OUT"
""", "Linux with a large NVIDIA GPU. The authors used 80 GB."),
    "spqr": ("""git clone --depth 1 https://github.com/Vahe1994/SpQR.git && cd SpQR
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
# DATASET is c4, ptb, wikitext2, pajama, refinedweb, or a path to your own prepared data.
python main.py "$MODEL" "${{DATASET:-pajama}}" --wbits 4 --groupsize 16 --perchannel --qq_scale_bits 3 \\
  --qq_zero_bits 3 --qq_groupsize 16 --outlier_threshold=0.2 --permutation_order act_order \\
  --percdamp 1e0 --nsamples 128 --save "$OUT"
""", "Linux with a large NVIDIA GPU. The authors used 80 GB."),
}

RKLLM = '''"""Follows examples/rkllm_api_demo/export/export_rkllm.py from Rockchip."""
import argparse

from rkllm.api import RKLLM

p = argparse.ArgumentParser()
p.add_argument("model")
p.add_argument("out")
p.add_argument("--target", default="rk3588")
p.add_argument("--cores", type=int, default=3, help="up to 3 on rk3588, 2 on rk3576, 1 on rk3562 and rv1126b")
p.add_argument("--dtype", default="w8a8")
a = p.parse_args()
llm = RKLLM()
if llm.load_huggingface(model=a.model, device="cpu", dtype="float32") != 0:
    raise SystemExit("Failed to load the model")
if llm.build(do_quantization=True, optimization_level=1, quantized_dtype=a.dtype, quantized_algorithm="normal",
             target_platform=a.target, num_npu_core=a.cores, dataset="calibration.json") != 0:
    raise SystemExit("Failed to build the model")
if llm.export_rkllm(a.out) != 0:
    raise SystemExit("Failed to save the model")
print("Saved", a.out)
'''

COREML = '''"""Follows the first version in Apple's article "On Device Llama 3.1 with Core ML". Llama models only.

It has a fixed length and no cache, so it is slow. It is meant for checking the rounding.
"""
import argparse
import shutil
from pathlib import Path

import coremltools as ct
import coremltools.optimize as cto
import numpy as np
import torch
from transformers.models.llama.modeling_llama import LlamaForCausalLM

p = argparse.ArgumentParser()
p.add_argument("model")
p.add_argument("out", type=Path)
p.add_argument("--bits", choices=["int4", "int8"], default="int4")
p.add_argument("--length", type=int, default=256)
a = p.parse_args()


class Plain(LlamaForCausalLM):
    @torch.no_grad()
    def forward(self, input_ids, attention_mask):
        return super().forward(input_ids, attention_mask, use_cache=False).logits


shape = (1, a.length)
model = Plain.from_pretrained(a.model, torch_dtype=torch.float32).eval()
example = (torch.zeros(shape, dtype=torch.int32), torch.zeros(shape, dtype=torch.int32))
traced = torch.jit.trace(model, example_inputs=example)
made = ct.convert(
    traced,
    inputs=[ct.TensorType(shape=shape, dtype=np.int32, name="inputIds"),
            ct.TensorType(shape=shape, dtype=np.int32, name="attentionMask")],
    outputs=[ct.TensorType(dtype=np.float16, name="logits")],
    minimum_deployment_target=ct.target.macOS15,
    skip_model_load=True,
)
how = dict(mode="linear_symmetric", dtype=a.bits)
if a.bits == "int4":
    how.update(granularity="per_block", block_size=32)
config = cto.coreml.OptimizationConfig(global_config=cto.coreml.OpLinearQuantizerConfig(**how))
made = cto.coreml.linear_quantize_weights(made, config=config)
a.out.mkdir(parents=True, exist_ok=True)
made.save(str(a.out / "model.mlpackage"))
for name in ("tokenizer.json", "tokenizer_config.json"):
    if (Path(a.model) / name).exists():
        shutil.copy(Path(a.model) / name, a.out)
print("Saved", a.out)
'''

HAILO = """## What Hailo documents

- You cannot compile your own language model. Hailo staff wrote this on 25 June 2026.
- You can use a ready model from Hailo, for example Gemma 4 E2B for the Hailo-10H.
- You can add your own LoRA to a supported model. The lesson is in Hailo's software package: `hailo tutorial`.
- For LoRA you need the model's HAR file. The only one that was found is Qwen2 1.5B.
- The Dataflow Compiler must have the same version as the HAR. It runs on Ubuntu 22.04 or 24.04.
- Compiling a LoRA can need 64 GB of memory.

## What Hailo does not document

- Compiling a language model for the Hailo-15H. Nothing was found.
- A LoRA for its Gemma 4 E2B. Not checked further.

## Route 1: a ready model and your LoRA

1. Make a Hailo account and download the software package from the developer zone.
2. Train a LoRA in this lab on the exact model that Hailo supports. A LoRA for another model does not fit.
3. Follow `hailo tutorial` to compile the LoRA with the HAR into a HEF file.
4. Run it with Hailo's C++ or Python interface. hailo-ollama does not run LoRA files.

## Route 2: an experiment by one developer

https://github.com/l-nmch/hailo-10h-llm-compiler takes a Hugging Face model through ONNX and HAR to a HEF for the
Hailo-10H. Its author tried a model of 25 million parameters, and longer answers still get worse. It is not from Hailo.
Read its code before you run it.
"""


def readme(entry, way, source, machine, copied, calibrated):
    lines = [
        f"# {entry['name']}: {way['name']}", "",
        f"{entry['plain']} This folder was written by the lab. **The lab has not run these steps.** They follow the "
        "pages listed below.", "",
        "## What you need", "", f"- {entry['needs']}.", f"- {machine}" if machine else "",
        f"- The original model: {'the `model` folder here' if copied else f'copy the folder `{source.name}` from the lab'}.", "",
        "## Limits", "", *[f"- {x}" for x in entry["limits"]], "",
    ]  # fmt: skip
    if entry["id"] == "hailo":
        lines += [HAILO]
    elif entry["id"] in SCRIPTS:
        given = "MODEL=model" if copied else f"MODEL=/path/to/{source.name}"
        lines += ["## Steps", "", "```bash", f"{given} OUT=result bash convert.sh", "```", ""]
        if way["calibration"]:
            note = "holds your example texts" if calibrated else "is missing. Add example texts before you start"
            lines += [f"`calibration.json` {note}. Each entry has an `input` and a `target`.", ""]
    else:
        lines += ["## Steps", "", "The lab has no script for this one. Follow the first page below.", ""]
    lines += [
        "## Bring it back", "",
        "1. Ask the finished model the questions in `probes.json` and look at the answers. They must be sensible.",
        "2. Copy the result to the computer with the lab. This reads what it can from the file:", "",
        "```bash", f"./start.sh compress verify --model {source.name} --folder RESULT --format {entry['id']} "
        f"--variation {way['id']}", "```", "",
        entry["check"], "", "## Pages", "", *[f"- [{label}]({url})" for label, url in entry["sources"]], "",
    ]  # fmt: skip
    text = "\n".join(lines)
    while "\n\n\n" in text:
        text = text.replace("\n\n\n", "\n\n")
    return text


def write(entry, way, source, dest, texts, copy):
    script, machine = SCRIPTS.get(entry["id"], (None, ""))
    dest.mkdir(parents=True)
    try:
        if script:
            head = "#!/usr/bin/env bash\nset -euo pipefail\n: \"${MODEL:?Set MODEL to the model folder}\"\n" \
                'OUT="${OUT:-result}"\nMODEL="$(cd "$MODEL" && pwd)"\nmkdir -p "$(dirname "$OUT")"\n' \
                'OUT="$(cd "$(dirname "$OUT")" && pwd)/$(basename "$OUT")"\n'  # fmt: skip
            setting = way["setting"]
            setting = " ".join(setting) if isinstance(setting, list) else setting or ""
            body = head + script.format(setting=setting)
            (dest / "convert.sh").write_text(body, encoding="utf8", newline="\n")
        code = dict(rkllm=RKLLM, coreml=COREML).get(entry["id"])
        if code:
            (dest / "convert.py").write_text(code, encoding="utf8", newline="\n")
        if way["calibration"] and texts:
            rows = [dict(input=t, target="") for t in texts]
            (dest / "calibration.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf8")
        (dest / "probes.json").write_text(json.dumps(surgery.PROBES, indent=1), encoding="utf8")
        note = dict(format=entry["id"], variation=way["id"], original=source.name, bits=way["bits"],
                    files={p.name: p.stat().st_size for p in sorted(source.iterdir()) if p.is_file()})  # fmt: skip
        (dest / "handover.json").write_text(json.dumps(note, indent=1), encoding="utf8")
        if copy:
            shutil.copytree(source, dest / "model")
        text = readme(entry, way, source, machine, copy, bool(texts))
        (dest / "README.md").write_text(text, encoding="utf8", newline="\n")
    except BaseException:
        shutil.rmtree(dest, ignore_errors=True)
        raise
    return dict(folder=str(dest), files=sorted(p.name for p in dest.iterdir()), tested=False)
