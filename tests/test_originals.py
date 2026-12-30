"""Originals are recorded, locked and compared. Copies can be changed freely."""

import json
import os

import pytest

from lab import folders, models, originals, pipelines, store


@pytest.fixture
def small(tmp_path, monkeypatch):
    from lab import paths

    root = tmp_path / "models"
    monkeypatch.setattr(models, "MODELS", root)
    monkeypatch.setattr(models, "STATE", tmp_path / "runs")
    monkeypatch.setattr(paths, "STATE", tmp_path / "runs")
    monkeypatch.setattr(paths, "EXPERIMENTS", tmp_path / "experiments")
    home = root / "tiny"
    home.mkdir(parents=True)
    weights = b"0123456789"
    (home / "model.safetensors").write_bytes(weights)
    (home / "config.json").write_text(json.dumps(dict(model_type="llama")))
    (home / "tokenizer.json").write_text("{}")
    digest = store.digest(home / "model.safetensors")
    (home / "source.json").write_text(json.dumps(dict(name="Tiny", repo="a/tiny", revision="1", files=[
        dict(name="model.safetensors", size=10, sha256=digest)])))  # fmt: skip
    monkeypatch.setattr(models, "sizes", lambda *a: {})
    monkeypatch.setattr(models, "names", lambda *a: ())
    yield home
    for f in home.rglob("*"):
        f.chmod(0o666)


def test_protecting_locks_the_files_and_notices_a_change(small):
    assert originals.state("tiny") == "open"
    originals.protect("tiny")
    assert originals.state("tiny") == "locked"
    with pytest.raises(PermissionError):
        (small / "config.json").write_text("{}")
    originals.require("tiny")
    originals.unlock("tiny")
    assert originals.state("tiny") == "watched"
    (small / "config.json").write_text('{"model_type": "other"}')
    assert originals.state("tiny") == "changed"
    with pytest.raises(ValueError, match="config.json was changed"):
        originals.require("tiny")
    with pytest.raises(ValueError, match="config.json was changed"):
        models.resolve(models.Selection(model="tiny"))
    with pytest.raises(ValueError, match="has changed since"):
        originals.protect("tiny")
    assert originals.state("tiny") == "changed"  # A failed check never turns into a new record.
    originals.protect("tiny", accept=True)
    assert originals.state("tiny") == "locked"


def test_a_file_that_differs_from_the_publisher_is_never_accepted(small):
    (small / "model.safetensors").write_bytes(b"9876543210")
    with pytest.raises(ValueError, match="not the file that was published"):
        originals.protect("tiny", accept=True)
    assert originals.state("tiny") == "open"


def test_the_same_bytes_with_a_new_date_pass_the_full_check(small):
    originals.protect("tiny")
    originals.unlock("tiny")
    os.utime(small / "config.json", (1, 1))
    assert originals.state("tiny") == "changed"
    originals.protect("tiny")
    assert originals.state("tiny") == "locked"


def test_notes_never_touch_the_original(small):
    originals.protect("tiny")
    assert small not in models.notes_file("tiny").parents
    (small / "notes.json").write_text('{"tags": ["old"], "note": "kept"}')
    assert models.notes("tiny")["tags"] == ["old"]
    assert originals.state("tiny") == "locked"


def test_a_full_copy_is_equal_and_can_be_changed(small):
    key = store.create(name="Copies").id
    originals.protect("tiny")
    _, args = pipelines.command("copy", dict(model="tiny", out="mine"), key)
    assert args[3:5] == ["lab.originals", "copy"] and f"--experiment={key}" in args
    originals.duplicate("tiny", "mine", key, "to edit")
    made = models.locate("mine")
    assert (made / "model.safetensors").read_bytes() == b"0123456789"
    (made / "config.json").write_text("{}")
    item = next(m for m in models.registry() if m["id"] == "mine")
    assert not item["original"] and item["parent"] == "tiny" and item["experiment"] == key
    with pytest.raises(ValueError, match="already used"):
        originals.duplicate("tiny", "mine", key)
    with pytest.raises(ValueError, match="Only originals"):
        originals.protect("mine")


def test_a_locked_original_can_still_be_moved(small, tmp_path):
    drive = tmp_path / "drive"
    drive.mkdir()
    folders.add(str(drive))
    originals.protect("tiny")
    folders.move("tiny", str(drive))
    assert not small.exists() and originals.state("tiny") == "locked"
    originals.unlock("tiny")  # So that the test folder can be removed.


def test_a_changed_original_cannot_start_a_job(small):
    key = store.create(name="Guard").id
    originals.protect("tiny")
    originals.unlock("tiny")
    (small / "extra.txt").write_text("x")
    with pytest.raises(ValueError, match="extra.txt was added"):
        pipelines.command("copy", dict(model="tiny", out="mine"), key)
    assert pipelines.command("protect", dict(model="tiny"))[1][3:5] == ["lab.originals", "protect"]
