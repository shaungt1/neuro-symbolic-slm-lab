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



class Stop(Exception):
    pass


def many(monkeypatch, tmp_path):
    from lab import savepoints

    monkeypatch.setattr(savepoints, "HOME", tmp_path / "savepoints")

    class Numbers:
        def apply_chat_template(self, messages, **kwargs):
            start = [1, 3, int(messages[0]["content"])]
            return start if len(messages) == 1 else [*start, int(messages[1]["content"]), 2]

    return Numbers(), [Case(prompt=str(5 + n), answer=str(12 + n)) for n in range(9)], savepoints


@pytest.mark.parametrize("method", ["lora", "full"])
def test_interrupted_training_ends_with_the_same_weights(method, monkeypatch, tmp_path):
    tokenizer, records, savepoints = many(monkeypatch, tmp_path)
    flags = [method, "--epochs=3", "--accumulate=2", "--validation=0.2", "--dropout=0.1", "--lr=0.01", "--warmup=2", "--keep-best"]
    start = tiny().state_dict()

    def train(more=(), stop=None):
        torch.manual_seed(7)
        model, count = tiny(), [0]
        model.load_state_dict(start)
        real = savepoints.Savepoint.save

        def save(self, *a, **k):
            real(self, *a, **k)
            count[0] += 1
            if count[0] == stop:
                raise Stop

        monkeypatch.setattr(savepoints.Savepoint, "save", save)
        try:
            return fit(model, tokenizer, records, parser().parse_args([*flags, *more]), base="x", every=0)
        finally:
            monkeypatch.setattr(savepoints.Savepoint, "save", real)

    whole, stats = train(["--fresh"])
    whole.savepoint.done()
    with pytest.raises(Stop):
        train(stop=7)  # In the middle of the second epoch.
    rest, again = train()
    assert again["losses"] == stats["losses"] and again["validation_losses"] == stats["validation_losses"]
    assert again["kept_epoch"] == stats["kept_epoch"]
    for a, b in zip(whole.parameters(), rest.parameters(), strict=True):
        assert torch.equal(a, b)
    rest.savepoint.done()
    assert not list((tmp_path / "savepoints").iterdir())


def test_a_savepoint_belongs_to_one_run_and_may_be_damaged(monkeypatch, tmp_path, capsys):
    tokenizer, records, _ = many(monkeypatch, tmp_path)
    run = lambda *more: fit(tiny(), tokenizer, records, parser().parse_args(["lora", *more]), base="x", every=0)  # noqa: E731
    first = run()[0].savepoint
    assert first.path.exists()
    assert run("--lr=0.5")[0].savepoint.path != first.path
    assert "Continuing" not in capsys.readouterr().out
    first.path.write_bytes(b"cut off")
    assert len(run()[1]["losses"]) == 9
    assert "starts over" in capsys.readouterr().out
    with pytest.raises(ValueError, match="validation share"):
        run("--keep-best")


def test_preferences_move_the_model_towards_the_better_answer(monkeypatch, tmp_path):
    from lab.operations import Pair, examples, likelihood

    tokenizer, _, _ = many(monkeypatch, tmp_path)
    torch.manual_seed(0)
    rows = [Pair(prompt=str(5 + n), chosen="12", rejected="20") for n in range(4)]
    trained, stats = fit(tiny(), tokenizer, rows, parser().parse_args(["dpo", "--epochs=15", "--lr=0.01", "--beta=5"]))
    assert stats["losses"][0] == pytest.approx(0.693, abs=0.01)  # No preference before the first step.
    assert stats["losses"][-1] < 0.3

    def gap():
        a, b = (next(examples(tokenizer, [Case(prompt="5", answer=x)], 99)) for x in ("12", "20"))
        return float(likelihood(trained, *a) - likelihood(trained, *b))

    after = gap()
    with trained.disable_adapter():
        # The output layer is not trained. In this tiny random model it can put one of these words at most 0.44
        # above the other (length of the last state times the distance of their two rows), so 0.5 is a big move.
        assert after > gap() + 0.5


def test_interrupted_preference_training_ends_with_the_same_weights(monkeypatch, tmp_path):
    from lab.operations import Pair

    tokenizer, _, savepoints = many(monkeypatch, tmp_path)
    rows = [Pair(prompt=str(5 + n), chosen="12", rejected="20") for n in range(6)]
    opts = parser().parse_args(["dpo", "--epochs=2", "--lr=0.01", "--validation=0.2"])

    def train():
        torch.manual_seed(3)
        return fit(tiny(), tokenizer, rows, opts, base="x", every=0)

    whole, _ = train()
    save, count = savepoints.Savepoint.save, []

    def stop(self, state):
        save(self, state)
        count.append(1)
        if len(count) == 7:
            raise Stop

    for file in savepoints.HOME.glob("*"):
        file.unlink()
    monkeypatch.setattr(savepoints.Savepoint, "save", stop)
    with pytest.raises(Stop):
        train()
    monkeypatch.setattr(savepoints.Savepoint, "save", save)
    again, _ = train()
    for a, b in zip(whole.parameters(), again.parameters(), strict=True):
        assert torch.equal(a, b)
