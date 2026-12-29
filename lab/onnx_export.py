"""Write a model's ONNX graph. Runs inside tools/export-env, started by lab.export.

The exporter needs a newer PyTorch than the lab uses, so it has its own environment.
"""

import sys
from pathlib import Path


def first_layers(source, blocks):
    """The first layers with real shapes, random weights and a small vocabulary."""
    import torch
    from transformers import AutoConfig, AutoModelForCausalLM

    from .models import keep_layers

    config = AutoConfig.from_pretrained(source, local_files_only=True)
    config = getattr(config, "text_config", config)
    total = config.num_hidden_layers
    if not 0 < blocks <= total:
        raise SystemExit(f"Stopped: --blocks must be from 1 to {total}")
    shared = getattr(config, "num_kv_shared_layers", 0) or 0
    config = keep_layers(config, range(blocks))
    if shared:
        config.num_kv_shared_layers = max(0, blocks - (total - shared))
    config.vocab_size = 256
    if getattr(config, "vocab_size_per_layer_input", None):
        config.vocab_size_per_layer_input = 256
    config.pad_token_id = 0
    return AutoModelForCausalLM.from_config(config, dtype=torch.float32)


def main(source, dest, blocks):
    import torch
    from transformers.exporters.exporter_onnx import OnnxConfig, OnnxExporter

    from .models import Selection, load

    model = first_layers(source, blocks) if blocks else load(Selection(model=source.name), cpu=True)[1]
    model.eval().config.use_cache = False
    ids = torch.ones((1, 8), dtype=torch.long)
    print("Tracing the graph", flush=True)
    exported = OnnxExporter().export(
        model, dict(input_ids=ids, attention_mask=ids.clone()), config=OnnxConfig(dynamic=True)
    )
    exported.save_pretrained(dest)
    config = dest / "config.json"
    if config.exists():  # An ONNX folder is not a loadable PyTorch checkpoint.
        config.rename(dest / "onnx_config.json")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]))
