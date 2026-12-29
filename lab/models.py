"""Local checkpoint discovery, and the models that are loaded right now."""

import gc
import json
import re
import threading
from collections import OrderedDict
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from . import optimizations, store, surgery
from .download import CATALOG, FILES
from .paths import MODELS, ROOT
from .store import NAME

ADAPTERS = ROOT / "adapters"
# The lab runs the text model. These parts of the published files are skipped on purpose.
# E2B and E4B have towers. The 12B feeds image patches straight in through an embedder.
SKIPPED = [r"vision_(tower|embedder)\.", r"audio_tower\.", r"embed_vision\.", r"embed_audio\."]


class Selection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    model: str = Field(default="e4b", pattern=NAME)
    precision: Literal["bf16", "nf4", "int8", "gguf"] = "bf16"
    adapter: str | None = Field(default=None, pattern=NAME)
    optimizations: list[str] = Field(default_factory=list, max_length=8)
    off: list[str] = Field(default_factory=list, max_length=600)

    @field_validator("off")
    @classmethod
    def switches(cls, value):
        surgery.check(value)
        return sorted(set(value))

    def base(self):
        """The same choice with every part switched on. This is what has to be loaded."""
        return self.model_copy(update=dict(off=[]))


class Sampling(BaseModel):
    """How the next word is chosen. None keeps the model's own default."""

    limit: int = Field(default=256, ge=1, le=8000)
    seed: int = Field(default=42, ge=0, le=2147483647)
    temperature: float = Field(default=0, ge=0, le=2)
    top_p: float | None = Field(default=None, gt=0, le=1)
    top_k: int | None = Field(default=None, ge=0, le=1000)
    min_p: float | None = Field(default=None, ge=0, le=1)
    repetition_penalty: float | None = Field(default=None, ge=0.5, le=2)
    stop: list[str] = Field(default_factory=list, max_length=8)


def manifest(folder: Path):
    """What made this model or adapter. Older folders call the file experiment.json."""
    for name in ("model.json", "experiment.json"):
        if (folder / name).exists():
            return json.loads((folder / name).read_bytes())
    return {}


def homes(kind="models"):
    """Every model or adapter folder, with the experiment that made it."""
    shared = MODELS if kind == "models" else ADAPTERS
    places = [(shared, None), *((home / kind, key) for key, home in store.folders().items())]
    return [(p, key) for root, key in places for p in sorted(root.glob("*"))
            if p.is_dir() and re.fullmatch(NAME, p.name)]  # fmt: skip


def locate(name, kind="models"):
    found = next((p for p, _ in homes(kind) if p.name == name), None)
    return found or (MODELS if kind == "models" else ADAPTERS) / name


@lru_cache(256)
def sizes(folder, stamp):
    """Rough GPU memory per precision, from the file headers."""
    from .layers import tensors

    text = [t for t in tensors(folder) if not any(re.search(p, t["name"]) for p in SKIPPED)]
    table = sum(t["bytes"] for t in text if "embed_tokens_per_layer" in t["name"])
    core = (sum(t["bytes"] for t in text) - table) / 2**20
    return dict(bf16=round(core), int8=round(core * 0.56), nf4=round(core * 0.32))


def abilities(config, fixed):
    """What can be done with a checkpoint, so the UI never offers something that must fail."""
    if fixed == "gguf":
        return ["chat", "test"]
    if fixed:
        return ["chat", "test", "switch"]
    out = ["chat", "test", "switch", "train", "prune", "quantize", "convert"]
    if not config.get("hidden_size_per_layer_input") and not config.get("num_kv_shared_layers"):
        out.append("remove_layers")
    return out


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
                kind={"e4b": "Baseline", "12b": "Reference"}.get(key, "Optional"),
                adapters=[],
            )
        )
    seen = {i["id"]: MODELS / i["id"] for i in items}
    for folder, owner in homes():
        if folder.name in seen:
            continue
        meta, source = manifest(folder), folder / "source.json"
        files = sorted(folder.glob("*.gguf"))
        config = folder / "config.json"
        item = dict(id=folder.name, name=folder.name, repo="Local", context=meta.get("context"),
                    revision=meta.get("id", "unversioned"), adapters=[], experiment=owner)  # fmt: skip
        if files and meta:
            root = locate(meta.get("root", ""))
            item.update(bytes=sum(f.stat().st_size for f in files), fixed="gguf",
                        ready=(root / "tokenizer.json").exists(),
                        kind="GGUF " + meta.get("quant", ""))  # fmt: skip
        elif source.exists():
            origin = json.loads(source.read_bytes())
            item.update(name=origin["name"], repo=origin["repo"], revision=origin["revision"],
                        bytes=sum(f["size"] for f in origin["files"]), kind="Original",
                        ready=all((folder / f["name"]).is_file()
                                  and (folder / f["name"]).stat().st_size == f["size"]
                                  for f in origin["files"]))  # fmt: skip
        elif config.exists():
            size = sum(f.stat().st_size for f in folder.glob("*.safetensors"))
            item.update(bytes=size, ready=bool(size and (folder / "tokenizer.json").exists()),
                        kind=meta.get("method", "Local"), fixed=meta.get("precision"))  # fmt: skip
        elif graphs := sorted(folder.glob("*.onnx*")):
            item.update(bytes=sum(f.stat().st_size for f in graphs), ready=False, kind="ONNX graph",
                        fixed="onnx")  # fmt: skip
        else:
            continue
        seen[folder.name] = folder
        items.append(item)
    for folder, _ in homes("adapters"):
        if (folder / "adapter_config.json").exists() and (folder / "adapter_model.safetensors").exists():
            for item in items:
                if manifest(folder).get("base") == item["id"]:
                    item["adapters"].append(folder.name)
    for item in items:
        folder = seen[item["id"]]
        meta, config = manifest(folder), {}
        if (folder / "config.json").exists():
            full = json.loads((folder / "config.json").read_bytes())
            config = full.get("text_config", full)
            item["context"] = item.get("context") or config.get("max_position_embeddings")
        weights = sorted(folder.glob("*.safetensors"))
        if item["ready"] and weights and not item.get("fixed"):
            item["memory_mb"] = sizes(folder, weights[0].stat().st_mtime_ns)
        elif item.get("fixed") == "gguf":
            item["memory_mb"] = dict(gguf=round(item["bytes"] / 2**20))
        elif item.get("fixed") and weights:
            item["memory_mb"] = {item["fixed"]: round(item["bytes"] / 2**20)}
        item.setdefault("experiment", None)
        item.update(
            family=config.get("model_type"), layers=config.get("num_hidden_layers"),
            lookup_table=bool(config.get("hidden_size_per_layer_input")), quant=meta.get("quant"),
            can=abilities(config, item.get("fixed")) if item["ready"] else [],
            original=item["kind"] in ("Baseline", "Reference", "Optional", "Original"),
        )  # fmt: skip
        item.update(
            parent=meta.get("base"),
            method=meta.get("method"),
            reason=meta.get("reason"),
            parameters=meta.get("parameters_after"),
            **notes(folder),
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
        model = manifest(locate(model)).get("base")
    return [*chain, model] if model else chain


def resolve(selection):
    item = next((m for m in registry() if m["id"] == selection.model), None)
    if not item or not item["ready"]:
        raise ValueError(
            f"{selection.model} is not available on this computer. Download it on the Models page."
        )
    if selection.adapter and selection.adapter not in item["adapters"]:
        raise ValueError("Adapter is missing or belongs to another model")
    if item.get("fixed") and selection.precision != item["fixed"]:
        raise ValueError("Select the checkpoint's saved precision")
    if selection.precision == "gguf" and item.get("fixed") != "gguf":
        raise ValueError("Convert this model with the gguf pipeline first")
    if selection.off and selection.precision == "gguf":
        raise ValueError("Layers can only be switched off in a PyTorch model. Choose the original")
    optimizations.check(
        selection.optimizations, "gguf" if selection.precision == "gguf" else "torch"
    )
    return item


def keep_layers(config, keep):
    """A copy of a text config with only these layers, renumbered from zero."""
    return join_layers(config, [(config, i) for i in keep])


def join_layers(config, picks):
    """A text config whose layers come from (config, number) pairs, renumbered from zero."""
    data, per = config.to_dict(), {}
    sources = {id(c): c.to_dict() for c, _ in picks}
    if data.get("layer_types"):
        data["layer_types"] = [sources[id(c)]["layer_types"][i] for c, i in picks]
    if data.get("per_layer_config"):
        for new, (c, i) in enumerate(picks):
            old = {int(k): v for k, v in (sources[id(c)].get("per_layer_config") or {}).items()}
            if i in old:
                per[f"{new:02d}"] = old[i]
        data["per_layer_config"] = per
    data["num_hidden_layers"] = len(picks)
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
    folder = locate(selection.model)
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
            model, locate(selection.adapter, "adapters"), local_files_only=True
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
    """Loaded models. Several stay loaded together when they fit, so switching is instant."""

    def __init__(self):
        self.residents = OrderedDict()  # selection as JSON -> (selection, (tokenizer, model))
        self.door = threading.RLock()
        self.selection = None

    @property
    def loaded(self):
        return [s for s, _ in list(self.residents.values())]

    def drop(self, key):
        """Unload one model and give its memory back."""
        selection, pair = self.residents.pop(key)
        if selection.precision == "gguf":
            pair[1].close()
        del pair
        gc.collect()
        import torch

        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    def clear(self):
        with self.door:
            for key in list(self.residents):
                self.drop(key)
            self.selection = None

    def make_room(self, selection, keep):
        """Unload what is in the way, oldest first. Models in `keep` are in use and stay."""
        from .devices import cuda, llama_devices, torch_devices

        def idle():
            return [k for k in self.residents if k not in keep]

        if selection.precision != "gguf":
            mine = cuda()
            name = next((d["name"] for d in torch_devices() if d["index"] == mine), None)
            for key in idle():
                other, pair = self.residents[key]
                if other.precision != "gguf" or getattr(pair[1], "gpu", None) in (None, name):
                    self.drop(key)
            return
        from .llama import room

        size = sum(f.stat().st_size for f in locate(selection.model).glob("*.gguf"))
        while idle() and not any(g["free_mb"] > room(size) for g in llama_devices()):
            self.drop(idle()[0])

    def prepare(self, selection, keep=()):
        base = selection.base()
        key = base.model_dump_json()
        with self.door:
            if key not in self.residents:
                resolve(base)
                self.make_room(base, {k.base().model_dump_json() for k in keep})
                if base.precision == "gguf":
                    from .llama import open_model

                    self.residents[key] = base, open_model(base)
                else:
                    self.residents[key] = base, load(base)
            self.residents.move_to_end(key)
            pair = self.residents[key][1]
            if base.precision != "gguf":
                surgery.switch(pair[1], selection.off)
            elif selection.off:
                raise ValueError("Layers can only be switched off in a PyTorch model")
            self.selection = selection
            return pair

    def generate(self, selection, messages, sampling, stop, emit, schema=None):
        tokenizer, model = self.prepare(selection, self.loaded)
        if selection.precision == "gguf":
            return model.generate(tokenizer, messages, sampling, stop, emit, schema)
        if schema:
            raise ValueError("A fixed answer format requires a GGUF model")
        import torch
        from transformers import StoppingCriteriaList, TextStreamer, set_seed

        set_seed(sampling.seed)
        inputs = tokenizer.apply_chat_template(
            messages,
            tokenize=True,
            add_generation_prompt=True,
            return_tensors="pt",
            return_dict=True,
        )
        ids = inputs["input_ids"].to(model.device)
        if ids.shape[1] + sampling.limit > min(model.config.max_position_embeddings, 8192):
            raise ValueError(
                "Context exceeds lab limit. Start a new chat or shorten the prompt."
            )

        class Stream(TextStreamer):
            def on_finalized_text(self, text, stream_end=False):
                if text:
                    emit(text)

        streamer = Stream(tokenizer, skip_prompt=True, skip_special_tokens=True)
        settings = {"do_sample": sampling.temperature > 0}
        if sampling.temperature:
            settings["temperature"] = sampling.temperature
            for name in ("top_p", "top_k", "min_p"):
                if getattr(sampling, name) is not None:
                    settings[name] = getattr(sampling, name)
        if sampling.repetition_penalty is not None:
            settings["repetition_penalty"] = sampling.repetition_penalty
        if sampling.stop:
            settings.update(stop_strings=sampling.stop, tokenizer=tokenizer)
        with torch.inference_mode():
            output = model.generate(
                input_ids=ids,
                attention_mask=torch.ones_like(ids),
                max_new_tokens=sampling.limit,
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
            truncated=output.shape[1] - ids.shape[1] >= sampling.limit,
            device_map={
                k: str(v) for k, v in getattr(model, "hf_device_map", {}).items()
            }
            if any(hasattr(m, "_hf_hook") for m in model.modules())
            else {},
            placement=placement(model),
        )

    def together(self, targets):
        """Split targets into groups that can be loaded and answer at the same time."""
        from .devices import cuda, llama_devices, torch_devices
        from .llama import room

        mine = cuda()
        name = next((d["name"] for d in torch_devices() if d["index"] == mine), None)
        groups, order = [], sorted(range(len(targets)), key=lambda i: targets[i].precision == "gguf")
        gpus = [(g["name"], g["total_mb"] * 0.93) for g in llama_devices()] if len(targets) > 1 else []
        for i in order:
            t = targets[i]
            size = sum(f.stat().st_size for f in locate(t.model).glob("*.gguf"))
            for group in groups:
                if t.precision != "gguf":
                    continue  # PyTorch models take turns on the one GPU it can use.
                spot = next((g for g in sorted(group["free"], key=lambda g: -group["free"][g])
                             if group["free"][g] > room(size)), None)  # fmt: skip
                if spot:
                    group["free"][spot] -= room(size)
                    group["members"].append(i)
                    break
            else:
                free = {f"{n}/{k}": mb for k, (n, mb) in enumerate(gpus)}
                if t.precision != "gguf":
                    free = {k: 0 if k.startswith(f"{name}/") else mb for k, mb in free.items()}
                else:
                    spot = next((g for g in sorted(free, key=lambda g: -free[g]) if free[g] > room(size)), None)
                    free = {**free, spot: free[spot] - room(size)} if spot else dict.fromkeys(free, 0)
                groups.append(dict(members=[i], free=free))
        return [g["members"] for g in groups]
