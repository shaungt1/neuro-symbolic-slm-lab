"""Read a model's layers from safetensors headers. Takes milliseconds and no GPU."""

import json
import re
import struct


def tensors(folder):
    rows = []
    for file in sorted(folder.glob("*.safetensors")):
        with file.open("rb") as f:
            header = json.loads(f.read(struct.unpack("<Q", f.read(8))[0]))
        for name, t in header.items():
            if name != "__metadata__":
                a, b = t["data_offsets"]
                rows.append(
                    dict(name=name, shape=t["shape"], dtype=t["dtype"], bytes=b - a)
                )
    return rows


def part(name):
    for key, label in (
        ("vision", "Vision (not loaded)"),
        ("audio", "Audio (not loaded)"),
        ("embed_tokens_per_layer", "Per-layer lookup table"),
        ("embed_tokens", "Token embeddings"),
        ("self_attn", "Attention"),
        ("mlp", "Feed-forward"),
        ("norm", "Norms"),
    ):
        if key in name:
            return label
    return "Other"


def describe(folder):
    """Totals per part and per text layer, with each tensor's exact name and shape."""
    config = json.loads((folder / "config.json").read_bytes())
    config = config.get("text_config", config)
    types = config.get("layer_types") or []
    parts, layers = {}, {}
    for t in tensors(folder):
        # Quantized files carry small bookkeeping tensors that are not parameters.
        extra = re.search(r"\.(absmax|quant_map|nested_\w+|quant_state\.\S+|SCB|weight_format)$", t["name"])
        t["parameters"] = 0
        if not extra:
            t["parameters"] = 1
            for n in t["shape"]:
                t["parameters"] *= n
        label = part(t["name"])
        row = parts.setdefault(label, dict(name=label, bytes=0, parameters=0))
        row["bytes"] += t["bytes"]
        row["parameters"] += t["parameters"]
        m = re.search(r"layers\.(\d+)\.", t["name"])
        if m and "not loaded" not in label:
            i = int(m[1])
            layer = layers.setdefault(
                i,
                dict(index=i, type=types[i] if i < len(types) else None,
                     bytes=0, parameters=0, tensors=[]),
            )  # fmt: skip
            layer["bytes"] += t["bytes"]
            layer["parameters"] += t["parameters"]
            layer["tensors"].append(t)
    keys = (
        "hidden_size", "intermediate_size", "num_hidden_layers", "num_attention_heads",
        "num_key_value_heads", "num_kv_shared_layers", "hidden_size_per_layer_input",
        "sliding_window", "vocab_size",
    )  # fmt: skip
    return dict(
        config={k: config.get(k) for k in keys},
        parts=sorted(parts.values(), key=lambda p: -p["bytes"]),
        layers=[layers[i] for i in sorted(layers)],
    )
