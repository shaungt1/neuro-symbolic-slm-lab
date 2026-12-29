"""Layer switches, their permanent form, and real removal must agree. Tiny random models only."""

import threading

import pytest
import torch
from test_workstation import logits, tiny
from transformers import LlamaConfig, LlamaForCausalLM, Qwen3Config, Qwen3ForCausalLM

from lab import models, operations, surgery


def other(kind):
    torch.manual_seed(0)
    size = dict(vocab_size=128, hidden_size=32, intermediate_size=64, num_hidden_layers=4, num_attention_heads=2,
                num_key_value_heads=2)  # fmt: skip
    if kind == "llama":
        return LlamaForCausalLM(LlamaConfig(**size)).eval()
    return Qwen3ForCausalLM(Qwen3Config(**size, head_dim=16)).eval()


def build(name):
    if name == "gemma":
        return tiny()
    if name == "gemma-shared":
        return tiny(hidden_size_per_layer_input=8, vocab_size_per_layer_input=128, num_kv_shared_layers=2)
    return other(name)


@pytest.mark.parametrize("name", ["gemma", "gemma-shared", "llama", "qwen"])
@pytest.mark.parametrize("off", [["layer:1"], ["attention:2"], ["mlp:0", "layer:3"]])
def test_switch_equals_its_permanent_form_and_turns_back_on(name, off):
    live, saved = build(name), build(name)
    before = logits(live)
    surgery.switch(live, off)
    changed = logits(live)
    assert not torch.allclose(changed, before)
    surgery.silence(saved, off)
    torch.testing.assert_close(logits(saved), changed, atol=1e-5, rtol=1e-4)
    surgery.switch(live, [])
    torch.testing.assert_close(logits(live), before)


@pytest.mark.parametrize("name", ["gemma", "llama"])
def test_switched_off_layers_answer_like_removed_ones(name):
    live, cut = build(name), build(name)
    surgery.switch(live, ["layer:1", "layer:2"])
    operations.drop_layers(cut, [1, 2])
    torch.testing.assert_close(logits(live), logits(cut), atol=1e-5, rtol=1e-4)


def test_generation_uses_the_switches_with_a_cache():
    live, cut = tiny(), tiny()
    surgery.switch(live, ["layer:3"])
    operations.drop_layers(cut, [3])
    ids = torch.tensor([[2, 5, 9]])
    ask = dict(max_new_tokens=8, do_sample=False, attention_mask=torch.ones_like(ids))
    assert live.generate(ids, **ask).tolist() == cut.generate(ids, **ask).tolist()


class Words:
    bos_token_id = None

    def __call__(self, text):
        return dict(input_ids=[min(127, ord(c)) for c in text[:30]])


def test_scan_measures_every_layer_and_leaves_the_model_as_it_was():
    model, seen = tiny(), []
    surgery.switch(model, ["mlp:1"])
    before = logits(model)
    found = surgery.study(Words(), model, ["mlp:1"], [], False, "layer", threading.Event(), seen.append)
    assert [r["part"] for r in found["rows"]] == [f"layer:{i}" for i in range(6)] and len(seen) == 6
    assert all(0 <= r["agreement"] <= 1 and r["shift"] >= 0 for r in found["rows"])
    torch.testing.assert_close(logits(model), before)
    nothing = surgery.study(Words(), model, [], [], False, None, threading.Event(), seen.append)
    assert nothing["rows"][0]["agreement"] == 1 and nothing["rows"][0]["shift"] < 1e-3


def test_unknown_parts_are_refused():
    for bad in (["layer:x"], ["head:1"], ["layer:1;rm"]):
        with pytest.raises(ValueError):
            models.Selection(off=bad)
    with pytest.raises(ValueError, match="layers 0 to 5"):
        surgery.switch(tiny(), ["layer:9"])


@pytest.mark.parametrize("begin, given, wanted", [(2, [5, 6], [2, 5, 6]), (2, [2, 5], [2, 5]), (None, [5, 6], [5, 6])])
def test_measuring_texts_begin_with_the_start_mark(begin, given, wanted):
    class Tokenizer:
        bos_token_id = begin

        def __call__(self, text):
            return dict(input_ids=given)

    assert surgery.encode(Tokenizer(), ["x"], chat=False) == [wanted]
