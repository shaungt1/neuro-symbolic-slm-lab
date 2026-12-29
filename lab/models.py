"""Local checkpoint discovery and one resident text generator."""

import gc
import json
import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from . import optimizations
from .download import CATALOG, FILES, MODELS, ROOT

ADAPTERS = ROOT / "adapters"
NAME = r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$"
# The lab runs the text model. These parts of the published files are skipped on purpose.
# E2B and E4B have towers. The 12B feeds image patches straight in through an embedder.
SKIPPED = [r"vision_(tower|embedder)\.", r"audio_tower\.", r"embed_vision\.", r"embed_audio\."]


class Selection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    model: str = Field(default="e4b", pattern=NAME)
    precision: Literal["bf16", "nf4", "int8", "gguf"] = "bf16"
    adapter: str | None = Field(default=None, pattern=NAME)
    optimizations: list[str] = Field(default_factory=list, max_length=8)


def manifest(folder: Path):
    path = folder / "experiment.json"
    return json.loads(path.read_bytes()) if path.exists() else {}


def registry():
    items = []
    for key, (repo, rev, size, _, context) in CATALOG.items():
        folder = MODELS / key
        weights = folder / FILES[-1]
        ready = (
            all((folder / f).is_file() for f in [*FILES, "revision.txt"])
            and weights.stat().st_size == size
            and (folder / "revision.txt").read_text().strip() == rev
        )
        items.append(
            dict(
                id=key,
                name="Gemma 4 " + key.upper(),
                repo=repo,
                revision=rev,
                bytes=size,
                context=context,
                ready=ready,
                kind={"e4b": "Baseline", "12b": "Reference", "e2b": "Optional"}[key],
                adapters=[],
            )
        )
    for path in sorted(MODELS.glob("*/experiment.json")):
        folder, meta = path.parent, manifest(path.parent)
        files = sorted(folder.glob("*.gguf"))
        if files and re.fullmatch(NAME, folder.name):
            items.append(
                dict(
                    id=folder.name,
                    name=folder.name,
                    repo="Local",
                    revision=meta.get("id", "unversioned"),
                    bytes=sum(f.stat().st_size for f in files),
                    context=meta.get("context"),
                    ready=(MODELS / meta.get("root", "") / "tokenizer.json").exists(),
                    kind="GGUF " + meta.get("quant", ""),
                    adapters=[],
                    fixed="gguf",
                )
            )
    for path in sorted(MODELS.glob("*/config.json")):
        folder = path.parent
        if folder.name in CATALOG or not re.fullmatch(NAME, folder.name):
            continue
        config = json.loads(path.read_bytes())
        meta = manifest(folder)
        size = sum(f.stat().st_size for f in folder.glob("*.safetensors"))
        items.append(
            dict(
                id=folder.name,
                name=folder.name,
                repo="Local",
                revision=meta.get("id", "unversioned"),
                bytes=size,
                context=config.get("text_config", config).get(
                    "max_position_embeddings"
                ),
                ready=bool(size and (folder / "tokenizer.json").exists()),
                kind=meta.get("method", "Local"),
                adapters=[],
                fixed=meta.get("precision"),
            )
        )
    for config in sorted(ADAPTERS.glob("*/adapter_config.json")):
        folder = config.parent
        if (
            not re.fullmatch(NAME, folder.name)
            or not (folder / "adapter_model.safetensors").exists()
        ):
            continue
        for item in items:
            if manifest(folder).get("base") == item["id"]:
                item["adapters"].append(folder.name)
    for item in items:
        meta = manifest(MODELS / item["id"])
        item.update(
            parent=meta.get("base"),
            method=meta.get("method"),
            reason=meta.get("reason"),
            parameters=meta.get("parameters_after"),
            **notes(MODELS / item["id"]),
        )
    return items


def notes(folder):
    """Tags and a comment people can edit. Kept apart from the immutable manifest."""
    path = folder / "notes.json"
    saved = json.loads(path.read_bytes()) if path.exists() else {}
    return dict(tags=saved.get("tags", []), note=saved.get("note", ""))


def lineage(model):
    """Parents of a saved variant, nearest first."""
    chain = []
    while model and model not in CATALOG and model not in chain:
        chain.append(model)
        model = manifest(MODELS / model).get("base")
    return [*chain, model] if model else chain


def resolve(selection):
    item = next((m for m in registry() if m["id"] == selection.model), None)
    if not item or not item["ready"]:
        raise ValueError(
            f"Checkpoint unavailable. Run ./start.sh download {selection.model} for a catalog model."
        )
    if selection.adapter and selection.adapter not in item["adapters"]:
        raise ValueError("Adapter is missing or belongs to another model")
    if item.get("fixed") and selection.precision != item["fixed"]:
        raise ValueError("Select the checkpoint's saved precision")
    if selection.precision == "gguf" and item.get("fixed") != "gguf":
        raise ValueError("Convert this model with the gguf pipeline first")
    optimizations.check(
        selection.optimizations, "gguf" if selection.precision == "gguf" else "torch"
    )
    return item


def keep_layers(config, keep):
    """A copy of a text config with only these layers, renumbered from zero."""
    keep = list(keep)
    data = config.to_dict()
    if data.get("layer_types"):
        data["layer_types"] = [data["layer_types"][i] for i in keep]
    if data.get("per_layer_config"):
        old = {int(k): v for k, v in data["per_layer_config"].items()}
        data["per_layer_config"] = {
            f"{new:02d}": old[i] for new, i in enumerate(keep) if i in old
        }
    data["num_hidden_layers"] = len(keep)
    copy = type(config).from_dict(data)
    copy._attn_implementation = config._attn_implementation
    return copy


def core_bytes(folder, config):
    """Bytes in the text layers alone, read from file headers without loading weights."""
    from .layers import tensors

    table = 0
    total = 0
    for t in tensors(folder):
        if any(re.search(p, t["name"]) for p in SKIPPED):
            continue
        total += t["bytes"]
        if "embed_tokens_per_layer" in t["name"]:
            table += t["bytes"]
    return total - table, table


def pin_table(model, weight, device):
    """Look up per-layer embeddings on the CPU and send only the few rows used to the GPU."""
    import torch

    table = model.model.embed_tokens_per_layer
    table.weight = torch.nn.Parameter(weight, requires_grad=False)
    for name, buffer in list(table.named_buffers(recurse=False)):
        setattr(table, name, buffer.to("cpu"))
    lookup = type(table).forward

    def forward(ids, *args, **kwargs):
        return lookup(table, ids.to("cpu"), *args, **kwargs).to(device)

    table.forward = forward


def load(selection, training=False, cpu=False):
    import torch
    from transformers import (
        AutoConfig,
        AutoModelForCausalLM,
        AutoTokenizer,
        BitsAndBytesConfig,
    )

    from .devices import cuda

    item = resolve(selection)
    if selection.precision == "gguf":
        raise ValueError("GGUF models run in llama.cpp and cannot be edited or trained")
    folder = MODELS / selection.model
    config = AutoConfig.from_pretrained(folder, local_files_only=True)
    options = dict(
        local_files_only=True,
        use_safetensors=True,
        use_kernels=False,
        dtype=torch.bfloat16,
    )
    if config.model_type in ("gemma4", "gemma4_unified"):
        options.update(
            config=config.text_config,
            key_mapping={r"^model\.language_model\.": "model."},
        )
        config = config.text_config
    gpu = None if cpu else cuda()
    split = gpu is not None and bool(getattr(config, "hidden_size_per_layer_input", 0))
    placed = False  # Loaded in RAM first, then every layer moved to the GPU in one step.
    if selection.precision != "bf16":
        if gpu is None:
            raise ValueError(
                "Use BF16 on CPU. Quantized runs require a compatible CUDA GPU."
            )
        options["device_map"] = {"": gpu}
        if split:
            options["device_map"]["model.embed_tokens_per_layer"] = "cpu"
        if not item.get("fixed"):
            options["quantization_config"] = BitsAndBytesConfig(
                load_in_4bit=selection.precision == "nf4",
                load_in_8bit=selection.precision == "int8",
                bnb_4bit_compute_dtype=torch.bfloat16,
                bnb_4bit_quant_type="nf4",
                bnb_4bit_use_double_quant=True,
                llm_int8_enable_fp32_cpu_offload=split,
            )
    elif gpu is None:
        options["device_map"] = {"": "cpu"}
    else:
        core, _ = core_bytes(folder, config)
        free = torch.cuda.mem_get_info(gpu)[0]
        # Leave room for the KV cache and working buffers. Training needs far more.
        placed = training or core + 1.2 * 2**30 < free
        if placed:
            options["device_map"] = {"": "cpu"}
        else:
            budget = int(free * 0.84)
            options.update(device_map="auto", max_memory={gpu: budget, "cpu": "64GiB"})
    tokenizer = AutoTokenizer.from_pretrained(folder, local_files_only=True)
    owner = AutoModelForCausalLM._model_mapping.get(type(config), None)
    known = getattr(owner, "_keys_to_ignore_on_load_unexpected", None)
    if owner:
        owner._keys_to_ignore_on_load_unexpected = [*(known or []), *SKIPPED]
    try:
        model, info = AutoModelForCausalLM.from_pretrained(
            folder, output_loading_info=True, **options
        )
    finally:
        if owner:
            owner._keys_to_ignore_on_load_unexpected = known
    if info["missing_keys"] or info["mismatched_keys"]:
        raise ValueError(f"Incomplete model mapping: {str(info['missing_keys'])[:180]}")
    if selection.precision != "bf16" and split:
        from accelerate.hooks import remove_hook_from_module

        table = model.model.embed_tokens_per_layer
        hook = table._hf_hook
        weight = next(
            h.weights_map
            for h in getattr(hook, "hooks", [hook])
            if getattr(h, "weights_map", None) is not None
        )["weight"]
        table.forward = table._old_forward
        del table._hf_hook, table._old_forward
        model.model.embed_tokens_per_layer = None
        remove_hook_from_module(model, recurse=True)
        model.model.embed_tokens_per_layer = table
        pin_table(model, weight, f"cuda:{gpu}")
    elif placed:
        table = model.model.embed_tokens_per_layer if split else None
        if split:
            model.model.embed_tokens_per_layer = None
        model.to(f"cuda:{gpu}")
        if split:
            model.model.embed_tokens_per_layer = table
            pin_table(model, table.weight.detach(), f"cuda:{gpu}")
    if selection.adapter:
        from peft import PeftModel

        model = PeftModel.from_pretrained(
            model, ADAPTERS / selection.adapter, local_files_only=True
        )
    optimizations.apply(model, selection.optimizations)
    return tokenizer, model.eval()


def placement(model):
    """Where the weights really are, by device, in MiB."""
    sizes = {}
    for p in model.parameters():
        key = str(p.device)
        sizes[key] = sizes.get(key, 0) + p.numel() * p.element_size()
    return {k: round(v / 2**20) for k, v in sizes.items()}


class Engine:
    selection = None
    pair = None

    def clear(self):
        if self.selection and self.selection.precision == "gguf" and self.pair:
            self.pair[1].close()
        self.pair = self.selection = None
        gc.collect()
        import torch

        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    def prepare(self, selection):
        if self.selection != selection:
            self.clear()
            if selection.precision == "gguf":
                from .llama import open_model

                resolve(selection)
                self.pair = open_model(selection)
            else:
                self.pair = load(selection)
            self.selection = selection
        return self.pair

    def generate(
        self, selection, messages, limit, seed, temperature, stop, emit, schema=None
    ):
        tokenizer, model = self.prepare(selection)
        if selection.precision == "gguf":
            return model.generate(
                tokenizer, messages, limit, seed, temperature, stop, emit, schema
            )
        if schema:
            raise ValueError("Constrained output requires a GGUF model")
        import torch
        from transformers import StoppingCriteriaList, TextStreamer, set_seed

        set_seed(seed)
        inputs = tokenizer.apply_chat_template(
            messages,
            tokenize=True,
            add_generation_prompt=True,
            return_tensors="pt",
            return_dict=True,
        )
        ids = inputs["input_ids"].to(model.device)
        if ids.shape[1] + limit > min(model.config.max_position_embeddings, 8192):
            raise ValueError(
                "Context exceeds lab limit. Start a new chat or shorten the prompt."
            )

        class Stream(TextStreamer):
            def on_finalized_text(self, text, stream_end=False):
                if text:
                    emit(text)

        streamer = Stream(tokenizer, skip_prompt=True, skip_special_tokens=True)
        settings = {"do_sample": temperature > 0}
        if temperature:
            settings["temperature"] = temperature
        with torch.inference_mode():
            output = model.generate(
                input_ids=ids,
                attention_mask=torch.ones_like(ids),
                max_new_tokens=limit,
                streamer=streamer,
                stopping_criteria=StoppingCriteriaList(
                    [lambda *args, **kwargs: stop.is_set()]
                ),
                **settings,
            )
        return dict(
            input_tokens=ids.shape[1],
            output_tokens=output.shape[1] - ids.shape[1],
            device=str(model.device),
            parameters=model.num_parameters(),
            truncated=output.shape[1] - ids.shape[1] >= limit,
            device_map={
                k: str(v) for k, v in getattr(model, "hf_device_map", {}).items()
            }
            if any(hasattr(m, "_hf_hook") for m in model.modules())
            else {},
            placement=placement(model),
        )
