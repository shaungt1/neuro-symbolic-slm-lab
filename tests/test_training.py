import pytest
import torch
from transformers import LlamaConfig, LlamaForCausalLM

from lab.operations import Case, fit, parser, prune


class Tokenizer:
    def apply_chat_template(self, messages, **kwargs):
        return [1, 3, 4] if len(messages) == 1 else [1, 3, 4, 5, 2]


def tiny():
    return LlamaForCausalLM(
        LlamaConfig(
            vocab_size=32,
            hidden_size=16,
            intermediate_size=32,
            num_hidden_layers=2,
            num_attention_heads=2,
            num_key_value_heads=2,
            use_kernels=False,
        )
    )


def test_structural_pruning_round_trip(tmp_path):
    model = tiny()
    stats = prune(model, 0.25)
    assert stats["parameters_before"] - stats["parameters_after"] == 2 * 3 * 8 * 16
    model.save_pretrained(tmp_path)
    copy = LlamaForCausalLM.from_pretrained(
        tmp_path, local_files_only=True, use_kernels=False
    )
    assert copy(torch.tensor([[1, 2]])).logits.shape == (1, 2, 32)
    assert copy.model.layers[0].mlp.gate_proj.out_features == 24


@pytest.mark.parametrize("method", ["lora", "full", "distill"])
def test_fit(method):
    model = tiny()
    total = model.num_parameters()
    trained, stats = fit(
        model,
        Tokenizer(),
        [Case(prompt="Hi", answer="Hi")],
        parser().parse_args([method]),
    )
    assert len(stats["losses"]) == 1
    assert (stats["trainable"] == total) == (method == "full")
    assert trained.training


def test_only_the_chosen_layers_learn():
    trained, _ = fit(tiny(), Tokenizer(), [Case(prompt="Hi", answer="Hi")], parser().parse_args(["lora", "--only=1"]))
    names = [n for n, p in trained.named_parameters() if p.requires_grad]
    assert names and all(".layers.1." in n for n in names)

