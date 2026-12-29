"""Local checkpoint discovery and one resident text generator."""

import gc
import json
import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .download import CATALOG, FILES, MODELS, ROOT

ADAPTERS = ROOT / "adapters"
NAME = r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$"


class Selection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    model: str = Field(default="e4b", pattern=NAME)
    precision: Literal["bf16", "nf4", "int8"] = "bf16"
    adapter: str | None = Field(default=None, pattern=NAME)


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
    return items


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
    return item


def load(selection, training=False, cpu=False):
    import torch
    from transformers import (
        AutoConfig,
        AutoModelForCausalLM,
        AutoTokenizer,
        BitsAndBytesConfig,
    )

    item = resolve(selection)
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
    cuda = (
        not cpu
        and torch.cuda.is_available()
        and torch.cuda.get_device_capability(0)[0] >= 8
    )
    if selection.precision != "bf16":
        if not cuda:
            raise ValueError(
                "Use BF16 on CPU. Quantized runs require a compatible CUDA GPU."
            )
        options["device_map"] = {"": 0}
        if not item.get("fixed"):
            options["quantization_config"] = BitsAndBytesConfig(
                load_in_4bit=selection.precision == "nf4",
                load_in_8bit=selection.precision == "int8",
                bnb_4bit_compute_dtype=torch.bfloat16,
                bnb_4bit_quant_type="nf4",
                bnb_4bit_use_double_quant=True,
            )
    elif cuda and not training:
        budget = int(torch.cuda.mem_get_info(0)[0] * 0.84)
        options.update(device_map="auto", max_memory={0: budget, "cpu": "64GiB"})
    else:
        options["device_map"] = {"": 0 if cuda and training else "cpu"}
    tokenizer = AutoTokenizer.from_pretrained(folder, local_files_only=True)
    model, info = AutoModelForCausalLM.from_pretrained(
        folder, output_loading_info=True, **options
    )
    if info["missing_keys"] or info["mismatched_keys"]:
        raise ValueError(f"Incomplete model mapping: {str(info['missing_keys'])[:180]}")
    if selection.adapter:
        from peft import PeftModel

        model = PeftModel.from_pretrained(
            model, ADAPTERS / selection.adapter, local_files_only=True
        )
    return tokenizer, model.eval()


class Engine:
    selection = None
    pair = None

    def clear(self):
        self.pair = self.selection = None
        gc.collect()
        import torch

        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    def prepare(self, selection):
        if self.selection != selection:
            self.clear()
            self.pair = load(selection)
            self.selection = selection
        return self.pair

    def generate(self, selection, messages, limit, seed, temperature, stop, emit):
        import torch
        from transformers import StoppingCriteriaList, TextStreamer, set_seed

        tokenizer, model = self.prepare(selection)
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
            device_map={
                k: str(v) for k, v in getattr(model, "hf_device_map", {}).items()
            },
        )
