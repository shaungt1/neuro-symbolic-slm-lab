"""Mixture of experts: measuring, removing and building, on tiny models with random weights."""

import json

import pytest
import torch
from transformers import (
    AutoConfig,
    AutoModelForCausalLM,
    AutoTokenizer,
    LlamaConfig,
    LlamaForCausalLM,
)

from lab import experts, models, operations, pipelines, store

WORDS = ["<s>", "</s>", "<unk>", *"abcdefghijklmnopqrstuvwxyz", *(f"n{i}" for i in range(35))]
SIZE = dict(vocab_size=64, hidden_size=32, intermediate_size=64, num_hidden_layers=2, num_attention_heads=4,
            num_key_value_heads=2, max_position_embeddings=256, bos_token_id=0, eos_token_id=1, pad_token_id=None)  # fmt: skip
KINDS = dict(
    mixtral=dict(num_local_experts=4, num_experts_per_tok=2),
    qwen3_moe=dict(num_experts=4, num_experts_per_tok=2, moe_intermediate_size=16, decoder_sparse_step=1),
    olmoe=dict(num_experts=4, num_experts_per_tok=2),
    deepseek_v3=dict(n_routed_experts=4, num_experts_per_tok=2, moe_intermediate_size=16, n_shared_experts=1,
                     first_k_dense_replace=1, n_group=1, topk_group=1, q_lora_rank=8, kv_lora_rank=8, qk_rope_head_dim=4,
                     qk_nope_head_dim=4, v_head_dim=8, head_dim=4),
)  # fmt: skip


def tokenizer(folder):
    from tokenizers import Tokenizer, pre_tokenizers
    from tokenizers import models as parts
    from transformers import PreTrainedTokenizerFast

    raw = Tokenizer(parts.WordLevel({w: i for i, w in enumerate(WORDS)}, unk_token="<unk>"))
    raw.pre_tokenizer = pre_tokenizers.Whitespace()
    t = PreTrainedTokenizerFast(tokenizer_object=raw, bos_token="<s>", eos_token="</s>", unk_token="<unk>")
    t.chat_template = "{% for m in messages %}{{ m['content'] }} {% endfor %}"
    t.save_pretrained(folder)


def make(folder, kind="llama", seed=0, **extra):
    torch.manual_seed(seed)
    config = LlamaConfig(**{**SIZE, **extra}) if kind == "llama" else AutoConfig.for_model(kind, **{**SIZE, **KINDS[kind], **extra})
    AutoModelForCausalLM.from_config(config).to(torch.bfloat16).save_pretrained(folder)
    tokenizer(folder)


@pytest.fixture
def home(tmp_path, monkeypatch):
    for module in (models, operations):
        monkeypatch.setattr(module, "MODELS", tmp_path)
    monkeypatch.setattr("lab.devices.cuda", lambda: None)
    return tmp_path


def texts(tmp, name, words):
    file = tmp / f"{name}.jsonl"
    rows = [" ".join(words[(i * 3 + j) % len(words)] for j in range(6)) for i in range(12)]
    file.write_text("\n".join(json.dumps(dict(prompt=r)) for r in rows))
    return file


def go(*args):
    return operations.run(operations.parser().parse_args(list(map(str, args))))


def reply(folder, ids=(3, 4, 5, 6, 7)):
    model = AutoModelForCausalLM.from_pretrained(folder, dtype=torch.float32)
    with torch.no_grad():
        return model(torch.tensor([ids])).logits


@pytest.mark.parametrize("kind", KINDS)
def test_only_the_used_experts_stay_and_the_model_loads_again(kind, home, tmp_path):
    make(home / "big", kind)
    data = texts(tmp_path, "d", list("abcdef"))
    out = go("trim-experts", "--model=big", f"--data={data}", "--experts=2", "--out=fewer-experts", "--reason=test")
    info, cuts = json.loads((out / "model.json").read_bytes()), json.loads((out / "pruning.json").read_bytes())
    assert info["parameters_after"] < info["parameters_before"] and info["experts_after"] == 2
    old, new = (AutoModelForCausalLM.from_pretrained(home / n) for n in ("big", "fewer-experts"))
    used = {r["layer"]: r["weight"] for r in info["experts_used"]["layers"]}
    for (layer, a, _), (_, b, gate) in zip(experts.blocks(old), experts.blocks(new), strict=True):
        cut = next(c["removed"] for c in cuts if c["layer"] == layer)
        stay = [i for i in range(4) if i not in cut]
        assert min(used[layer][i] for i in stay) >= max(used[layer][i] for i in cut)
        assert torch.equal(b.experts.down_proj, a.experts.down_proj[stay])
        assert gate.weight.shape[0] == 2
    assert reply(out).isfinite().all()


def test_usage_counts_every_word_once_per_choice(home):
    make(home / "big", "mixtral")
    model, t = AutoModelForCausalLM.from_pretrained(home / "big"), AutoTokenizer.from_pretrained(home / "big")
    found = experts.usage(model, t, ["a b c", "d e"])
    assert found["words"] == 5
    for row in found["layers"]:
        assert sum(row["chosen"]) == pytest.approx(2, abs=1e-3) and sum(row["weight"]) == pytest.approx(1, abs=1e-3)


@pytest.mark.parametrize("tied", [True, False])
@pytest.mark.parametrize("picks", [1, 2])
def test_experts_that_are_all_the_same_answer_like_the_model_they_came_from(tied, picks, home, tmp_path):
    make(home / "one", tie_word_embeddings=tied)
    a, b = texts(tmp_path, "a", list("abcdef")), texts(tmp_path, "b", list("uvwxyz"))
    make(home / "same", tie_word_embeddings=tied)
    mixed = LlamaForCausalLM.from_pretrained(home / "same", dtype=torch.bfloat16)
    with torch.no_grad():  # Channels in another order: other weights, the same answers.
        for layer in mixed.model.layers:
            for part in (layer.mlp.gate_proj, layer.mlp.up_proj):
                part.weight.copy_(part.weight.flip(0))
            layer.mlp.down_proj.weight.copy_(layer.mlp.down_proj.weight.flip(1))
    mixed.save_pretrained(home / "same")
    out = go("combine", "--model=one", f"--data={a}", "--second=same", f"--second-data={b}", f"--per-word={picks}", "--out=moe")
    assert torch.allclose(reply(out), reply(home / "one"), atol=0.02)
    assert AutoConfig.from_pretrained(out).model_type == "mixtral"


def test_each_expert_keeps_its_own_weights_and_the_router_finds_it(home, tmp_path):
    make(home / "one")
    make(home / "two", seed=1)
    a, b = texts(tmp_path, "a", list("abcdef")), texts(tmp_path, "b", list("uvwxyz"))
    out = go("combine", "--model=one", f"--data={a}", "--second=two", f"--second-data={b}", "--out=moe")
    info = json.loads((out / "model.json").read_bytes())
    assert info["experts"] == ["one", "two"] and min(info["router_right"]) > 0.9
    assert info["experts_data"]["two"] == store.digest(b)
    moe, two = AutoModelForCausalLM.from_pretrained(out), LlamaForCausalLM.from_pretrained(home / "two")
    block = moe.model.layers[1].mlp.experts
    assert torch.equal(block.down_proj[1], two.model.layers[1].mlp.down_proj.weight)
    assert torch.equal(block.gate_up_proj[1], torch.cat([two.model.layers[1].mlp.gate_proj.weight, two.model.layers[1].mlp.up_proj.weight]))
    # The words of the first text go to the first expert and the others to the second one.
    t = AutoTokenizer.from_pretrained(out)
    for words, mine in (("a b c d", 0), ("u v w x", 1)):
        assert all(r["chosen"][mine] > 0.7 for r in experts.usage(moe, t, [words])["layers"])


@pytest.mark.parametrize("shared", ["average", "first"])
def test_everything_but_the_experts_is_averaged_or_taken_from_the_first(shared, home, tmp_path):
    make(home / "one")
    make(home / "two", seed=1)
    a, b = texts(tmp_path, "a", list("abcdef")), texts(tmp_path, "b", list("uvwxyz"))
    out = go("combine", "--model=one", f"--data={a}", "--second=two", f"--second-data={b}", f"--shared={shared}", "--out=moe")
    moe = AutoModelForCausalLM.from_pretrained(out)
    one, two = (LlamaForCausalLM.from_pretrained(home / n) for n in ("one", "two"))
    q, x, y = (m.model.layers[1].self_attn.q_proj.weight.float() for m in (moe, one, two))
    assert torch.allclose(q, (x + y) / 2 if shared == "average" else x, atol=1e-3)
    for n, source in enumerate((one, two)):
        assert torch.equal(moe.model.layers[0].mlp.experts.down_proj[n], source.model.layers[0].mlp.down_proj.weight)


def test_models_with_the_same_feed_forward_parts_are_refused(home, tmp_path):
    make(home / "one")
    make(home / "same")
    a = texts(tmp_path, "a", list("abcdef"))
    with pytest.raises(ValueError, match="all_linear"):
        go("combine", "--model=one", f"--data={a}", "--second=same", f"--second-data={a}", "--out=moe")
    assert not (home / "moe").exists()


@pytest.mark.parametrize("kind", ["llama", "qwen3_moe"])
def test_averaging_takes_the_mean_of_every_weight(kind, home):
    names = ("one", "two", "three")
    for seed, name in enumerate(names):
        make(home / name, kind, seed=seed)
    out = go("average", "--model=one", "--second=two", "--third=three", "--out=mean")
    sources = [dict(AutoModelForCausalLM.from_pretrained(home / n).named_parameters()) for n in names]
    for key, p in AutoModelForCausalLM.from_pretrained(out).named_parameters():
        assert torch.allclose(p.float(), sum(s[key].float() for s in sources) / 3, atol=1e-3), key
    assert json.loads((out / "model.json").read_bytes())["averaged"] == list(names)
    make(home / "wide", hidden_size=64)
    with pytest.raises(ValueError, match="another structure"):
        go("average", "--model=one", "--second=wide", "--out=x") if kind == "llama" else experts.average(["one", "wide"])
    with pytest.raises(ValueError, match="two different"):
        go("average", "--model=one", "--second=one", "--out=x")


def test_models_that_do_not_fit_are_refused_before_anything_is_loaded(home):
    make(home / "one")
    make(home / "wide", hidden_size=64)
    make(home / "moe", "mixtral")
    make(home / "biased", mlp_bias=True)
    for other, why in (("wide", "another structure"), ("moe", "another structure"), ("biased", "bias")):
        with pytest.raises(ValueError, match=why):
            experts.fits(["one", other])
    with pytest.raises(ValueError, match="Llama, Mistral"):
        experts.fits(["moe", "moe"])


def test_forms_offer_experts_only_where_they_work(home, fresh, tmp_path):
    make(home / "one")
    make(home / "moe", "mixtral")
    have = {m["id"]: m for m in models.registry()}
    assert "trim_experts" in have["moe"]["can"] and have["moe"]["experts"] == 4
    assert "no experts" in have["one"]["cannot"]["trim_experts"]
    from lab import workspace

    data = workspace.attach(fresh, "calib.jsonl", b'{"prompt": "a b"}\n', "calibration", source="test").id
    values = dict(model="moe", data=data, experts=2, out="x", reason="r")
    assert "--experts=2" in pipelines.command("trim-experts", values, fresh)[1]
    with pytest.raises(ValueError, match="Keep fewer"):
        pipelines.command("trim-experts", {**values, "experts": 4}, fresh)
    with pytest.raises(ValueError, match="no experts"):
        pipelines.command("trim-experts", {**values, "model": "one"}, fresh)
    both = dict(model="one", data=data, second="moe", out="x", reason="r") | {"second-data": data}
    with pytest.raises(ValueError, match="another structure"):
        pipelines.command("combine", both, fresh)


@pytest.mark.parametrize("refusals", [2, 99])
def test_a_finished_model_survives_a_refused_rename(refusals, home, monkeypatch):
    from pathlib import Path

    rename, tried = Path.rename, []

    def busy(self, target):
        if Path(target).name == "mean" and len(tried) < refusals:
            tried.append(self)
            raise PermissionError(5, "Access is denied")
        return rename(self, target)

    for n, name in enumerate(("one", "two")):
        make(home / name, seed=n)
    monkeypatch.setattr(Path, "rename", busy)
    monkeypatch.setattr("lab.folders.time.sleep", lambda s: None)
    if refusals == 2:
        made = go("average", "--model", "one", "--second", "two", "--out", "mean")
    else:
        with pytest.raises(RuntimeError, match="finished and safe"):
            go("average", "--model", "one", "--second", "two", "--out", "mean")
        made = tried[0]
    assert json.loads((made / "model.json").read_text("utf8"))["method"] == "average" and reply(made).isfinite().all()
