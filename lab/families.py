"""What the lab can do with a model, worked out from the model's own files.

Nothing here goes by the brand name. A Qwen, a Llama and a DeepSeek model built the same way can do the
same things, and two models of one family can differ. `library/families` adds what was really tried.
"""

import re

EXPERTS = ("num_experts", "num_local_experts", "n_routed_experts", "moe_num_experts")
WHY = dict(
    moe="Each layer holds many experts instead of one feed-forward block. The lab's tool cuts a single block",
    mlp="Its feed-forward layers are built differently from what the lab's tool can cut",
    bias="Its feed-forward layers have extra bias values, which the lab's tool does not cut yet",
    lora="Its attention parts have other names than the lab's training pipelines expect",
    shared="Its layers share information with each other, so one cannot be deleted. Switch it off instead",
    experts="It has no experts to choose from. That is a model whose layers hold several feed-forward blocks",
    layers="The lab does not know where this model keeps its layers",
    kind="It is not a model that continues a text, such as one that sorts, compares, translates or listens. The lab cannot run it",
    silence="Its layers end differently, so a switched-off part cannot be saved yet",
)


def experts(config):
    """How many experts each layer has. 0 for an ordinary model."""
    return max((config.get(k) or 0 for k in EXPERTS), default=0)


def stored(config):
    """How the weights of a downloaded folder are stored, when that is not plain 16-bit."""
    info = config.get("quantization_config")
    if not info:
        return {}
    method = info.get("quant_method", "unknown")
    if method == "bitsandbytes":
        return dict(fixed="nf4" if info.get("load_in_4bit") else "int8")
    return dict(ready=False, problem=f"Its weights are stored as {method}, which the lab cannot load. Use the original "
                "or a GGUF version")  # fmt: skip


def writes(config):
    """Does this model continue a text? Only refused when its own file says that it does something else."""
    made = config.get("architectures") or []
    text = any(re.search(r"ForCausalLM|LMHead|ForConditionalGeneration", a) for a in made)
    return not config.get("is_encoder_decoder") and (text or not made)


def abilities(config, fixed, names):
    """(what works, why the rest does not), so the pages never offer something that must fail."""
    if fixed == "gguf":
        return ["chat", "test"], {}
    if fixed == "onnx":
        return [], {}
    if fixed:
        return ["chat", "test", "switch"], {}
    can, cannot = ["chat", "test", "quantize", "convert"], {}
    if not writes(config):
        return [], dict.fromkeys(("chat", "test"), WHY["kind"])

    def decide(ability, reason):
        if reason:
            cannot[ability] = WHY[reason]
        else:
            can.append(ability)

    count = config.get("num_hidden_layers") or 0
    have = {re.sub(r"^model\.language_model\.", "model.", n) for n in names}

    def every(part):
        return count and all(f"model.layers.{i}.{part}" in have for i in range(count))

    plain = every("mlp.down_proj.weight")
    gated = plain and every("mlp.gate_proj.weight") and every("mlp.up_proj.weight")
    where = None if any(n.startswith("model.layers.0.") for n in have) else "layers"
    shared = config.get("hidden_size_per_layer_input") or config.get("num_kv_shared_layers")
    decide("switch", where)
    # Some full-attention layers have no v_proj of their own. An adapter then skips it there.
    parts = [any(n.endswith(f"self_attn.{p}.weight") for n in have) for p in ("q_proj", "v_proj")]
    decide("train", where or (None if all(parts) else "lora"))
    decide("prune", where or ("moe" if experts(config) else "mlp" if not gated else
                              "bias" if "model.layers.0.mlp.down_proj.bias" in have else None))  # fmt: skip
    decide("trim_experts", None if experts(config) else "experts")
    decide("silence", where or (None if plain and every("self_attn.o_proj.weight") else "silence"))
    decide("remove_layers", where or ("shared" if shared else None))
    return can, cannot
