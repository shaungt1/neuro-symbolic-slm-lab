"""Channels, heads and what a pipeline changed. Tiny random models only, made by the lab's own pipelines' code."""

import json
import math

import pytest
import torch
from peft import LoraConfig, get_peft_model
from test_workstation import tiny

from lab import insides, layers, models, operations, surgery


def keep(folder, model, ledger=None, **info):
    model.save_pretrained(folder)
    (folder / "tokenizer.json").write_text("{}")
    if info:
        (folder / "model.json").write_text(json.dumps(info))
    if ledger:
        (folder / "pruning.json").write_text(json.dumps(ledger))


@pytest.fixture
def shelf(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "MODELS", tmp_path / "models")
    monkeypatch.setattr(models, "ADAPTERS", tmp_path / "adapters")
    (tmp_path / "models").mkdir()
    (tmp_path / "adapters").mkdir()
    keep(tmp_path / "models/first", tiny())
    return tmp_path


def make(shelf, name, change, **info):
    model, ledger = tiny(), []
    info.update(change(model, ledger) or {})
    keep(shelf / "models" / name, model, ledger, base="first", **info)
    return model


def test_the_strength_shown_is_the_strength_the_prune_pipeline_uses(shelf):
    ledger = []
    operations.prune(tiny(), 0.5, ledger=ledger)
    for row in ledger:
        found = insides.units("first", row["layer"])["channels"]
        weakest = sorted(range(found["count"]), key=lambda i: found["scores"][i])[: len(row["removed"])]
        assert sorted(weakest) == row["removed"]
    heads = insides.units("first", 0)["heads"]
    assert heads["count"] == len(heads["scores"]) and math.isclose(sum(heads["scores"]) / heads["count"], 1, abs_tol=0.01)
    with pytest.raises(KeyError):
        insides.units("first", 99)


def test_the_predicted_cut_is_the_cut_that_is_made(shelf):
    say = insides.cut("first", 0.5)
    done = operations.prune(tiny(), 0.5)
    assert say["after"] == done["width"]
    assert say["parameters"] == done["parameters_before"] - done["parameters_after"]
    with pytest.raises(ValueError, match="Choose another share"):
        insides.cut("first", 0.0001)
    with pytest.raises(ValueError, match="between"):
        insides.cut("first", 1.5)


def test_removed_layers_are_named_and_the_rest_did_not_move(shelf):
    make(shelf, "shorter", lambda m, _: operations.drop_layers(m, [1, 2]), method="drop-layers")
    seen = insides.difference("shorter")
    assert [r["index"] for r in seen["removed"]] == [1, 2]
    assert [r["before"]["index"] for r in seen["rows"]] == [0, 3, 4, 5]
    assert seen["before"]["parameters"] - seen["after"]["parameters"] == sum(r["parameters"] for r in seen["removed"])
    assert all(insides.moved("shorter", i)["whole"] == 0 for i in range(4))


def test_a_pruned_model_is_narrower_and_the_channels_that_stayed_are_the_same(shelf):
    make(shelf, "narrow", lambda m, ledger: operations.prune(m, 0.5, ledger=ledger), method="prune")
    row = insides.difference("narrow")["rows"][0]
    assert row["after"]["channels"] < row["before"]["channels"]
    found = insides.moved("narrow", 0)
    assert found["whole"] == 0 and any("down_proj" in t["name"] for t in found["tensors"])


def test_a_rehearsal_shows_silenced_channels(shelf):
    make(shelf, "quiet", lambda m, ledger: operations.prune(m, 0.5, ledger=ledger, mask=True), method="prune")
    row = insides.difference("quiet")["rows"][0]
    found = insides.units("quiet", 0)["channels"]
    assert row["silenced"] == len(found["silenced"]) > 0 and all(found["scores"][i] == 0 for i in found["silenced"])
    assert insides.moved("quiet", 0)["mlp"] > 0 and insides.moved("quiet", 0)["attention"] == 0


def test_switched_off_parts_are_named(shelf):
    make(shelf, "off", lambda m, _: surgery.silence(m, ["attention:2"]), method="silence")
    rows = insides.difference("off")["rows"]
    assert rows[2]["off"] == ["attention"] and rows[1]["off"] == []
    assert insides.moved("off", 2)["attention"] > 0 and insides.moved("off", 1)["whole"] == 0


@pytest.mark.parametrize("extra", [{}, dict(use_dora=True), dict(use_rslora=True)])
def test_an_adapter_is_measured_like_the_merged_model(shelf, extra):
    """The number for an adapter must be the change that merging really makes."""
    torch.manual_seed(1)
    model = get_peft_model(tiny(), LoraConfig(r=4, lora_alpha=8, target_modules=["q_proj", "down_proj"], layers_to_transform=[1, 3], **extra))
    with torch.no_grad():
        for name, p in model.named_parameters():
            if "lora_B" in name:
                p.normal_(0, 0.05)
    folder = shelf / "adapters/taught"
    model.save_pretrained(folder)
    (folder / "model.json").write_text(json.dumps(dict(base="first", method="lora")))
    keep(shelf / "models/merged", model.merge_and_unload(), base="first", method="merge")
    seen = insides.difference("first", "taught")
    assert [r["touched"] for r in seen["rows"]] == [False, True, False, True, False, False]
    for i in range(6):
        one, two = insides.moved("first", i, "taught"), insides.moved("merged", i)
        assert one["whole"] == pytest.approx(two["whole"], abs=2e-4)
        assert one["mlp"] == pytest.approx(two["mlp"], abs=2e-4)
    assert insides.moved("merged", 1)["whole"] > 0.001 and insides.moved("merged", 0)["whole"] == 0


def test_reasons_are_given_in_words(shelf):
    with pytest.raises(ValueError, match="original"):
        insides.difference("first")
    make(shelf, "lost", lambda m, _: None, method="full")
    info = json.loads((shelf / "models/lost/model.json").read_text())
    (shelf / "models/lost/model.json").write_text(json.dumps(dict(info, base="vanished")))
    with pytest.raises(ValueError, match="not on this computer"):
        insides.difference("lost")
    assert layers.describe(shelf / "models/first")["layers"]
