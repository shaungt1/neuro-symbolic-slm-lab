"""Run llama.cpp's converter with two compatibility fixes. Files on disk are not changed.

1. Newer Transformers releases store Gemma 4's full-attention head size per layer. The converter
   expects the original single `global_head_dim`, so it is put back before conversion starts.
2. A text-only copy of the 12B, which every pipeline here saves, has its own class name. The
   converter knows only the full model's name. It uses the same text conversion for both.
"""

import runpy
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools" / "llama.cpp"


NAMES = {"Gemma4UnifiedForCausalLM": "Gemma4UnifiedForConditionalGeneration"}


def restore(config):
    if config.get("architectures"):
        config["architectures"] = [NAMES.get(a, a) for a in config["architectures"]]
    text = config.get("text_config") or config
    special = text.get("per_layer_config") or {}
    if "global_head_dim" not in text and text.get("model_type", "").startswith("gemma4"):
        for new, old in (
            ("head_dim", "global_head_dim"),
            ("num_key_value_heads", "num_global_key_value_heads"),
        ):
            values = {v[new] for v in special.values() if v.get(new) is not None}
            if len(values) > 1:
                raise ValueError(f"Layers use different {new} values: {sorted(values)}")
            text[old] = values.pop() if values else None
        text["global_head_dim"] = text["global_head_dim"] or text["head_dim"]
    return config


if __name__ == "__main__":
    sys.path[:0] = [str(TOOLS), str(TOOLS / "gguf-py")]
    from conversion.base import ModelBase

    original = ModelBase.load_hparams
    ModelBase.load_hparams = staticmethod(lambda *args, **named: restore(original(*args, **named)))
    script = TOOLS / "convert_hf_to_gguf.py"
    sys.argv[0] = str(script)
    runpy.run_path(str(script), run_name="__main__")
