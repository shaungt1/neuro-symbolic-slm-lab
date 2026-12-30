"""A model's card and parts list say what is recorded, and say so when something is not."""

import json
import os
from pathlib import Path

import pytest
import torch
from fastapi.testclient import TestClient
from safetensors.torch import save_file

from lab import models, originals, passport, store
from lab.api import app

client = TestClient(app)


@pytest.fixture
def family(monkeypatch, tmp_path):
    for module in (models, originals):
        if hasattr(module, "MODELS"):
            monkeypatch.setattr(module, "MODELS", tmp_path)
    config = dict(model_type="llama", num_hidden_layers=2, hidden_size=8, intermediate_size=16, num_attention_heads=2, vocab_size=32)
    base = tmp_path / "base"
    store.write(base / "config.json", json.dumps(config))
    store.write(base / "source.json", json.dumps(dict(name="Base", repo="maker/base", revision="abc", licence="mit", files=[])))
    cut = dict(id="1", base="base", root="base", revision="abc", method="qlora", reason="Learn | the style", created="2026-01-01",
               options=dict(method="qlora", rank=8, teacher="12b", data="C:\\private\\folder\\style.jsonl"), data_sha256="d" * 64)  # fmt: skip
    store.write(tmp_path / "tuned/config.json", json.dumps(config))
    store.write(tmp_path / "tuned/model.json", json.dumps(cut))
    for name in ("base", "tuned"):
        save_file({"a": torch.zeros(1)}, tmp_path / name / "model.safetensors")
    return tmp_path


def test_a_card_shows_the_way_from_the_original_and_what_is_missing(family):
    text = passport.card("tuned")
    assert "maker/base" in text and "| mit |" in text and "rank 8" in text
    assert "teacher" not in text  # A default of another method says nothing about this model.
    assert "style.jsonl (dddddddddddd…)" in text and "private\\folder" not in text
    assert "has not been tested" in text
    (family / "base/source.json").unlink()
    assert "licence of the original is not recorded" in passport.card("tuned")


def test_scores_come_with_their_uncertainty(family, monkeypatch):
    row = dict(target=dict(model="tuned"), set="s1", set_name="Dev", split="dev", technique_names=["Rules"], draft_keys=2,
               summary=dict(accuracy=0.5, range=[0.2, 0.8], cases=10))  # fmt: skip
    monkeypatch.setattr(passport.benchmark, "listing", lambda **k: [row, dict(row, target=dict(model="other"))])
    assert "| Dev (dev) | Rules | 50% | 20% to 80% | 10 | no, draft |" in passport.card("tuned")
    [score] = passport.parts("tuned")["metadata"]["component"]["modelCard"]["quantitativeAnalysis"]["performanceMetrics"]
    assert score["value"] == "0.5" and score["confidenceInterval"] == dict(lowerBound="0.2", upperBound="0.8")
    if out := os.environ.get("SHOW_PARTS"):  # To hold against the official schema by hand.
        store.write(Path(out), json.dumps(passport.parts("tuned")))


def test_the_parts_list_names_every_part_with_its_checksum(family):
    reply = client.get("/api/models/tuned/parts")
    bom = reply.json()
    assert reply.headers["content-disposition"].endswith('"tuned.cdx.json"')
    assert (bom["bomFormat"], bom["specVersion"]) == ("CycloneDX", "1.7")
    base, data = bom["components"]
    assert base["licenses"][0]["license"]["name"] == "mit" and data["name"] == "style.jsonl"
    top = bom["metadata"]["component"]
    assert {c["name"] for c in top["components"]} == {"config.json", "model.json", "model.safetensors"}
    assert all(len(c["hashes"][0]["content"]) == 64 for c in top["components"])
    refs = {base["bom-ref"], data["bom-ref"], top["bom-ref"]}
    assert {d["ref"] for d in bom["dependencies"]} | {x for d in bom["dependencies"] for x in d["dependsOn"]} == refs
    assert "private" not in json.dumps(bom)
    assert client.get("/api/models/nothing/card").status_code == 404
