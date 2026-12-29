"""Read a model's layers from file headers (safetensors or GGUF). Takes milliseconds and no GPU."""

import json
import re
import struct
from functools import lru_cache

# llama.cpp stores numbers in blocks: name, numbers per block, bytes per block.
GGML = {
    0: ("F32", 1, 4), 1: ("F16", 1, 2), 2: ("Q4_0", 32, 18), 3: ("Q4_1", 32, 20), 6: ("Q5_0", 32, 22),
    7: ("Q5_1", 32, 24), 8: ("Q8_0", 32, 34), 9: ("Q8_1", 32, 36), 10: ("Q2_K", 256, 84), 11: ("Q3_K", 256, 110),
    12: ("Q4_K", 256, 144), 13: ("Q5_K", 256, 176), 14: ("Q6_K", 256, 210), 15: ("Q8_K", 256, 292),
    16: ("IQ2_XXS", 256, 66), 17: ("IQ2_XS", 256, 74), 18: ("IQ3_XXS", 256, 98), 19: ("IQ1_S", 256, 56),
    20: ("IQ4_NL", 32, 18), 21: ("IQ3_S", 256, 110), 22: ("IQ2_S", 256, 82), 23: ("IQ4_XS", 256, 136),
    24: ("I8", 1, 1), 25: ("I16", 1, 2), 26: ("I32", 1, 4), 27: ("I64", 1, 8), 28: ("F64", 1, 8),
    29: ("IQ1_M", 256, 56), 30: ("BF16", 1, 2), 34: ("TQ1_0", 256, 54), 35: ("TQ2_0", 256, 64),
}  # fmt: skip
SCALARS = {0: "B", 1: "b", 2: "H", 3: "h", 4: "I", 5: "i", 6: "f", 7: "?", 10: "Q", 11: "q", 12: "d"}
EXTRA = re.compile(r"\.(absmax|quant_map|nested_\w+|quant_state\.\S+|SCB|weight_format)$")


def tensors(folder):
    rows = []
    for file in sorted(folder.glob("*.safetensors")):
        with file.open("rb") as f:
            header = json.loads(f.read(struct.unpack("<Q", f.read(8))[0]))
        for name, t in header.items():
            if name != "__metadata__":
                a, b = t["data_offsets"]
                rows.append(dict(name=name, shape=t["shape"], dtype=t["dtype"], bytes=b - a))
    return rows


@lru_cache(16)
def gguf(path, stamp):
    """The settings and the tensor list at the start of a GGUF file. Word lists are skipped."""
    with open(path, "rb") as f:

        def one(code):
            size = struct.calcsize("<" + code)
            return struct.unpack("<" + code, f.read(size))[0]

        def value(kind, keep=True):
            if kind == 8:
                size = one("Q")
                if size > 2**26:
                    raise ValueError("This GGUF file is damaged")
                if keep:
                    return f.read(size).decode("utf8", "replace")
                return f.seek(size, 1) and None
            if kind == 9:
                inner, count = one("I"), one("Q")
                if inner in SCALARS and (count > 4096 or not keep):
                    f.seek(count * struct.calcsize("<" + SCALARS[inner]), 1)
                    return None
                few = keep and count <= 4096
                found = [value(inner, few) for _ in range(count)]
                return found if few else None
            if kind not in SCALARS:
                raise ValueError("This GGUF file uses an unknown value type")
            return one(SCALARS[kind])

        if f.read(4) != b"GGUF":
            raise ValueError("This is not a GGUF file")
        one("I")
        count, pairs = one("Q"), one("Q")
        meta = {}
        for _ in range(pairs):
            key = value(8)
            meta[key] = value(one("I"))
        rows = []
        for _ in range(count):
            name = value(8)
            shape = [one("Q") for _ in range(one("I"))]
            kind = one("I")
            one("Q")
            total = 1
            for n in shape:
                total *= n
            label, per, size = GGML.get(kind, (f"type {kind}", 1, 0))
            rows.append(dict(name=name, shape=shape[::-1], dtype=label, bytes=total * size // per, parameters=total))
    return meta, rows


def part(name):
    for key, label in (
        ("vision", "Vision (not loaded)"), ("audio", "Audio (not loaded)"),
        ("embed_tokens_per_layer", "Per-layer lookup table"), ("per_layer_token_embd", "Per-layer lookup table"),
        ("embed_tokens", "Token embeddings"), ("token_embd", "Token embeddings"),
        ("expert", "Experts"), ("_exps", "Experts"), ("ffn_gate_inp", "Experts"), ("router", "Experts"),
        ("norm", "Norms"), ("self_attn", "Attention"), ("attn_", "Attention"), ("mlp", "Feed-forward"),
        ("ffn_", "Feed-forward"), ("per_layer", "Per-layer input"), ("lm_head", "Output head"),
    ):  # fmt: skip
        if key in name:
            return label
    return "Other"


def read(folder):
    """Every tensor and the text settings, whatever the file format is."""
    files = [p for p in sorted(folder.glob("*.gguf")) if "mmproj" not in p.name]
    if files and not any(folder.glob("*.safetensors")):
        meta, rows = {}, []
        for file in files:  # A large model can be split over several files.
            found, more = gguf(str(file), file.stat().st_mtime_ns)
            meta, rows = {**found, **meta}, [*rows, *more]
        arch = meta.get("general.architecture", "")

        def get(key):
            value = meta.get(f"{arch}.{key}")
            return value[0] if isinstance(value, list) and value else value

        config = dict(
            model_type=arch, hidden_size=get("embedding_length"), intermediate_size=get("feed_forward_length"),
            num_hidden_layers=get("block_count"), num_attention_heads=get("attention.head_count"),
            num_key_value_heads=get("attention.head_count_kv"), sliding_window=get("attention.sliding_window"),
            num_kv_shared_layers=get("attention.shared_kv_layers"), max_position_embeddings=get("context_length"),
            hidden_size_per_layer_input=get("embedding_length_per_layer_input"),
            vocab_size=next((t["shape"][0] for t in rows if t["name"] == "token_embd.weight"), None),
        )  # fmt: skip
        mask = meta.get(f"{arch}.attention.sliding_window_pattern")
        if isinstance(mask, list):
            config["layer_types"] = ["sliding_attention" if x else "full_attention" for x in mask]
        return config, [dict(t) for t in rows], "gguf"
    if not any(folder.glob("*.safetensors")):
        raise ValueError("This folder has no safetensors or GGUF file whose layers can be read")
    config = json.loads((folder / "config.json").read_bytes())
    config = config.get("text_config", config)
    rows = tensors(folder)
    names = {t["name"] for t in rows}
    for t in rows:
        # Quantized files carry small bookkeeping tensors that are not parameters.
        t["parameters"] = 0
        if not EXTRA.search(t["name"]):
            t["parameters"] = 1
            for n in t["shape"]:
                t["parameters"] *= n
            # Two 4-bit numbers are packed into every stored byte.
            if any(t["name"] + ".quant_state.bitsandbytes__" + k in names for k in ("nf4", "fp4")):
                t["parameters"] *= 2
                t["dtype"] = "4-bit"
    return config, rows, "torch"


def describe(folder):
    """Totals per part and per text layer, with each tensor's exact name and shape."""
    config, rows, runtime = read(folder)
    types = config.get("layer_types") or []
    count = config.get("num_hidden_layers") or 0
    shared = config.get("num_kv_shared_layers") or 0
    parts, layers, outside = {}, {}, []
    for t in rows:
        label = t["part"] = part(t["name"])
        row = parts.setdefault(label, dict(name=label, bytes=0, parameters=0))
        row["bytes"] += t["bytes"]
        row["parameters"] += t["parameters"]
        m = re.search(r"(?:layers|blk)\.(\d+)\.", t["name"])
        if "not loaded" in label:
            continue
        if not m:
            if t["parameters"]:
                outside.append(t)
            continue
        i = int(m[1])
        layer = layers.setdefault(i, dict(
            index=i, type=types[i] if i < len(types) else None, bytes=0, parameters=0, tensors=[],
            borrows=bool(shared and i >= count - shared),  # Uses the attention memory of an earlier layer.
        ))  # fmt: skip
        layer["bytes"] += t["bytes"]
        layer["parameters"] += t["parameters"]
        layer["tensors"].append(t)
    keys = (
        "model_type", "hidden_size", "intermediate_size", "num_hidden_layers", "num_attention_heads",
        "num_key_value_heads", "num_kv_shared_layers", "hidden_size_per_layer_input", "sliding_window",
        "vocab_size", "max_position_embeddings", "tie_word_embeddings",
    )  # fmt: skip
    return dict(
        config={k: config.get(k) for k in keys}, runtime=runtime, outside=outside,
        parts=sorted(parts.values(), key=lambda p: -p["bytes"]),
        layers=[layers[i] for i in sorted(layers)],
    )  # fmt: skip
