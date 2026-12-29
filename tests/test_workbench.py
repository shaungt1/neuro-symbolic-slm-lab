"""The visual design tool: designs as text, previews that equal the built model, and calculations."""

import struct
import threading

import pytest
import torch
from test_surgery import Words, build
from test_workstation import Letters, logits, tiny
from transformers import AutoModelForCausalLM

from lab import layers, models, operations, surgery, workbench


@pytest.mark.parametrize("text", ["0-5", "0,2,1,3-5", "0-2,2-5", "0-1,other@4,3-5", "0-1,other@2-3"])
def test_a_design_survives_text_and_back(text):
    assert workbench.text(workbench.parse(text)) == text


@pytest.mark.parametrize("bad", ["", "a", "3-1", "1;2", "../x@1", "0-399,1,2", "-1"])
def test_unreadable_designs_are_refused(bad):
    with pytest.raises(ValueError):
        workbench.parse(bad)


@pytest.mark.parametrize("name", ["gemma", "llama", "qwen"])
@pytest.mark.parametrize("order", [[0, 2, 1, 3], [0, 1, 1, 1, 2, 3], [0, 3], [3, 0, 1, 2, 2, 0, 1]])
def test_preview_equals_the_built_model_and_leaves_no_trace(name, order):
    live, made = build(name), build(name)
    before, size = logits(live), live.num_parameters()
    with surgery.arranged(live, order):
        changed = logits(live)
        assert live.num_parameters() == size - sum(
            sum(p.numel() for p in made.model.layers[i].parameters()) for i in set(range(len(made.model.layers))) - set(order))  # fmt: skip
    operations.arrange(made, [(None, i) for i in order])
    torch.testing.assert_close(logits(made), changed, atol=1e-5, rtol=1e-4)
    assert not torch.allclose(changed, before)
    torch.testing.assert_close(logits(live), before, atol=0, rtol=0)
    assert live.config.num_hidden_layers == len(live.model.layers)
    assert [x.self_attn.layer_idx for x in live.model.layers] == list(range(len(live.model.layers)))


def test_a_failed_preview_also_restores_the_model():
    model = tiny()
    before = logits(model)
    with pytest.raises(RuntimeError), surgery.arranged(model, [0, 0, 1]):
        raise RuntimeError("stop")
    torch.testing.assert_close(logits(model), before, atol=0, rtol=0)


def test_built_design_generates_with_a_cache_like_without_one(tmp_path):
    model = tiny()
    operations.arrange(model, [(None, i) for i in (0, 1, 1, 4, 3, 2, 5)])
    model.save_pretrained(tmp_path)
    again = AutoModelForCausalLM.from_pretrained(tmp_path, use_kernels=False).eval()
    torch.testing.assert_close(logits(again), logits(model))
    ids = torch.tensor([[2, 5, 9]])
    ask = dict(max_new_tokens=8, do_sample=False, attention_mask=torch.ones_like(ids))
    assert again.generate(ids, **ask).tolist() == again.generate(ids, use_cache=False, **ask).tolist()


def test_layers_of_a_donor_are_really_used():
    model, donor = tiny(), tiny()
    with torch.no_grad():
        for p in donor.model.layers[3].parameters():
            p.mul_(1.5)
    wanted = donor.model.layers[3].mlp.down_proj.weight.clone()
    operations.arrange(model, [(None, 0), ("other", 3), (None, 5)], {"other": donor})
    torch.testing.assert_close(model.model.layers[1].mlp.down_proj.weight, wanted)
    assert model.config.layer_types == ["sliding_attention", "full_attention", "full_attention"]
    logits(model)


def test_layers_with_shared_state_never_move():
    shared = build("gemma-shared")
    with pytest.raises(ValueError, match="shares attention state"):
        operations.arrange(shared, [(None, 0)])
    with pytest.raises(ValueError, match="share information"), surgery.arranged(shared, [0]):
        pass


def test_a_design_is_measured_against_the_untouched_model():
    model, seen = tiny(), []
    before = logits(model)
    ask = (Words(), model, [], [], False, None, threading.Event(), seen.append)
    same = surgery.study(*ask, order=[0, 1, 2, 3, 4, 5])["rows"]
    assert len(same) == 1 and same[0]["agreement"] == 1
    cut = surgery.study(*ask, order=[0, 1, 4, 5])["rows"]
    by_switch = surgery.study(Words(), model, ["layer:2", "layer:3"], [], False, None, threading.Event(), seen.append)
    assert cut[0]["shift"] == pytest.approx(by_switch["rows"][0]["shift"], abs=1e-4) and cut[0]["shift"] > 0
    surgery.switch(model, [])
    torch.testing.assert_close(logits(model), before)


def test_following_a_prompt_ends_at_the_real_answer():
    class Reader(Letters):
        def apply_chat_template(self, messages, **kwargs):
            return [2, *(ord(c) % 128 for c in messages[0]["content"])]

        def decode(self, ids):
            return str(ids[0])

    model = tiny()
    found = surgery.trace(Reader(), model, "hello")
    assert [r["layer"] for r in found["rows"]] == list(range(6)) and found["tokens"] == 6
    assert found["rows"][-1]["words"][0] == found["answer"][0]
    quiet = surgery.trace(Reader(), model, "hello", ["layer:2"])
    assert quiet["rows"][2]["change"] == 0 or quiet["rows"][2]["alike"] <= 1
    surgery.switch(model, [])
    assert not any(layer._forward_hooks for layer in model.model.layers)


@pytest.fixture
def saved(tmp_path, monkeypatch):
    """Two tiny models that fit each other, one of another width, and one that shares state."""
    made = dict(one=tiny(), two=tiny(), wide=tiny(hidden_size=48),
                shared=tiny(hidden_size_per_layer_input=8, vocab_size_per_layer_input=128, num_kv_shared_layers=2))  # fmt: skip
    for name, model in made.items():
        model.save_pretrained(tmp_path / name)
        (tmp_path / name / "tokenizer.json").write_text("{}")
    monkeypatch.setattr(models, "MODELS", tmp_path)
    return tmp_path


def test_estimates_follow_the_files(saved):
    same = workbench.estimate("one")
    assert not same["changed"] and same["before"] == same["after"] and same["after"]["speed"] == 1
    cut = workbench.estimate("one", "0-1,4-5")
    layer = layers.describe(saved / "one")["layers"][2]
    more = layers.describe(saved / "one")["layers"][3]
    assert cut["before"]["bytes"] - cut["after"]["bytes"] == layer["bytes"] + more["bytes"]
    assert cut["after"]["layers"] == 4 and cut["after"]["speed"] > 1
    assert cut["after"]["cache"] < cut["before"]["cache"]
    assert any("never measured" in n["title"] for n in cut["notes"])
    assert any("edge" in n["title"] for n in workbench.estimate("one", "1-5")["notes"])
    assert any("whole conversation" in n["title"] for n in workbench.estimate("one", "0,2,4")["notes"])
    # Sliding layers remember 16 tokens, full ones everything. Two tensors per layer, two bytes per number.
    wide = [workbench.width(x, "k") for x in layers.describe(saved / "one")["layers"][:2]]
    assert same["before"]["cache"] == 3 * 2 * 2 * (wide[0] * 16 + wide[1] * 8192)


def test_scans_give_the_expectation(saved, monkeypatch):
    rows = [dict(part=f"layer:{i}", agreement=0.9, loss_change=0, shift=0, verdict="") for i in range(6)]
    from lab import index

    study = dict(scan="layer", off=[], status="complete", rows=rows, created="2026", own_texts=False)
    monkeypatch.setattr(index, "studies", lambda model: [study])
    note = next(n for n in workbench.estimate("one", "0-2,5")["notes"] if "roughly" in n["title"])
    assert "81%" in note["title"] and note["level"] == "note"


def test_only_fitting_donors_are_offered(saved):
    assert [d["id"] for d in workbench.donors("one")] == ["two"]
    assert workbench.estimate("one", "0-2,two@3,4-5")["after"]["layers"] == 6
    with pytest.raises(ValueError, match="do not fit"):
        workbench.estimate("one", "0-2,wide@3")
    assert "share information" in workbench.estimate("shared", "0-3")["blocked"]
    with pytest.raises(ValueError, match="share information"):
        workbench.check("shared", workbench.parse("0-3"))
    with pytest.raises(ValueError, match="layers 0 to 5"):
        workbench.estimate("one", "0-9")
    assert workbench.estimate("shared", off=["layer:1"])["after"]["bytes"] == workbench.estimate("shared")["after"]["bytes"]


def test_numbers_inside_a_layer(saved):
    rows = workbench.statistics("one", 2)
    names = [r["name"] for r in rows]
    assert any("mlp.down_proj" in n for n in names) and all(".2." in n for n in names)
    assert all(r["error_8"] < r["error_4"] < r["error_3"] for r in rows if r["shape"][1] >= 32)
    with pytest.raises(KeyError):
        workbench.statistics("one", 77)


def test_layers_of_a_gguf_file(tmp_path):
    """A small file written by hand from the published format."""

    def word(x):
        return struct.pack("<Q", len(x)) + x.encode()

    pairs = [
        word("general.architecture") + struct.pack("<I", 8) + word("toy"),
        word("toy.block_count") + struct.pack("<II", 4, 2),
        word("toy.embedding_length") + struct.pack("<II", 4, 64),
        word("tokenizer.ggml.tokens") + struct.pack("<IIQ", 9, 8, 5000) + b"".join(word("t") for _ in range(5000)),
    ]
    infos = [word(n) + struct.pack("<I", len(s)) + struct.pack(f"<{len(s)}Q", *s) + struct.pack("<IQ", kind, 0)
             for n, s, kind in [("token_embd.weight", (64, 100), 1), ("blk.0.attn_q.weight", (64, 64), 12),
                                ("blk.0.ffn_up.weight", (64, 128), 12), ("blk.1.attn_norm.weight", (64,), 0)]]  # fmt: skip
    body = b"GGUF" + struct.pack("<IQQ", 3, len(infos), len(pairs)) + b"".join(pairs) + b"".join(infos)
    (tmp_path / "toy.gguf").write_bytes(body)
    seen = layers.describe(tmp_path, [tmp_path / "toy.gguf"])
    assert seen["runtime"] == "gguf" and seen["config"]["num_hidden_layers"] == 2 and seen["config"]["vocab_size"] == 100
    first = seen["layers"][0]
    assert first["parameters"] == 64 * 64 + 64 * 128 and first["bytes"] == first["parameters"] * 144 // 256
    assert [t["part"] for t in first["tensors"]] == ["Attention", "Feed-forward"] and first["tensors"][0]["dtype"] == "Q4_K"


def test_gemma_must_end_with_full_attention(saved):
    assert "last layer" in workbench.estimate("one", "0-4")["blocked"]
    assert workbench.estimate("one", "0-3,5")["blocked"] is None
    with pytest.raises(ValueError, match="last layer"):
        operations.arrange(tiny(), [(None, i) for i in range(5)])
    with pytest.raises(ValueError, match="last layer"):
        operations.drop_layers(tiny(), [5])
