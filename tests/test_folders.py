"""Models on other drives, and what each kind of model can do. Every file here is tiny and made up."""

import json
import struct
from pathlib import Path

import pytest
import torch
from fastapi.testclient import TestClient
from safetensors.torch import save_file

from lab import families, folders, jobs, models, paths, pipelines, store
from lab.api import app

client = TestClient(app)


def gguf(path, name="Tiny", chat=True, architecture="llama"):
    """A real GGUF header without weights."""

    def text(x):
        return struct.pack("<Q", len(x)) + x.encode()

    rows = [("general.architecture", architecture), ("general.name", name)]
    if chat:
        rows.append(("tokenizer.chat_template", "x"))
    body = b"".join(text(k) + struct.pack("<I", 8) + text(v) for k, v in rows)
    body += text("tokenizer.tokens") + struct.pack("<IIQ", 9, 8, 2) + text("a") + text("b")
    for key, value in ((f"{architecture}.context_length", 4096), (f"{architecture}.block_count", 3),
                       ("general.file_type", 15)):  # fmt: skip
        body += text(key) + struct.pack("<II", 4, value)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"GGUF" + struct.pack("<IQQ", 3, 0, len(rows) + 4) + body)
    return path


LAYER = ("mlp.up_proj", "mlp.gate_proj", "mlp.down_proj", "self_attn.q_proj", "self_attn.v_proj", "self_attn.o_proj")


def original(folder, layer=LAYER, **config):
    folder.mkdir(parents=True)
    names = [f"model.layers.{i}.{p}.weight" for i in range(2) for p in layer]
    save_file({n: torch.zeros(1) for n in names}, folder / "model.safetensors")
    (folder / "config.json").write_text(json.dumps(dict(model_type="qwen3", num_hidden_layers=2, **config)))
    (folder / "tokenizer.json").write_text("{}")
    return folder


@pytest.fixture
def drive(tmp_path, monkeypatch):
    """The lab's own models folder and a second drive, both empty."""
    monkeypatch.setattr(paths, "STATE", tmp_path / "state")
    monkeypatch.setattr(models, "STATE", tmp_path / "state")
    monkeypatch.setattr(models, "MODELS", tmp_path / "main")
    monkeypatch.setattr(paths, "EXPERIMENTS", tmp_path / "experiments")
    (tmp_path / "main").mkdir()
    (tmp_path / "experiments").mkdir()
    (tmp_path / "usb").mkdir()
    return tmp_path / "usb"


def found():
    return {m["id"]: m for m in models.registry() if m["id"] not in models.CATALOG}


def test_models_on_another_drive_are_found_and_never_written_to(drive):
    gguf(drive / "publisher/Some Model/Some.Model-Q4_K_M.gguf")
    gguf(drive / "loose/mmproj-x.gguf")
    original(drive / "Qwen3-0.6B")
    before = {p: p.stat().st_mtime_ns for p in drive.rglob("*")}
    assert client.post("/api/folders", json=dict(path=str(drive))).status_code == 200
    items = found()
    assert set(items) == {"some-model-q4_k_m", "qwen3-0-6b"}
    file = items["some-model-q4_k_m"]
    assert file["ready"] and file["fixed"] == "gguf" and file["quant"] == "Q4_K_M" and file["layers"] == 3
    assert file["context"] == 4096 and file["can"] == ["chat", "test"]
    assert "prune" in items["qwen3-0-6b"]["can"] and items["qwen3-0-6b"]["original"]
    assert client.put("/api/models/qwen3-0-6b/notes", json=dict(note="hello")).status_code == 200
    assert found()["qwen3-0-6b"]["note"] == "hello"
    assert {p: p.stat().st_mtime_ns for p in drive.rglob("*")} == before


def test_ollama_models_are_read_from_their_manifests(drive):
    digest = "a" * 64
    gguf(drive / f"blobs/sha256-{digest}", architecture="qwen3")
    file = drive / "manifests/registry.ollama.ai/library/qwen/4b"
    file.parent.mkdir(parents=True)
    layer = dict(mediaType="application/vnd.ollama.image.model", digest="sha256:" + digest)
    file.write_text(json.dumps(dict(layers=[layer])))
    (file.parent / "bad").write_text(json.dumps(dict(layers=[{**layer, "digest": "sha256:../../secret"}])))
    folders.add(str(drive))
    assert list(found()) == ["qwen-4b"]
    assert models.ggufs("qwen-4b") == [drive / f"blobs/sha256-{digest}"]
    with pytest.raises(ValueError, match="Ollama manages"):
        folders.move("qwen-4b", str(models.MODELS))


def test_an_unplugged_drive_keeps_its_models_known(drive):
    original(drive / "tiny")
    folders.add(str(drive))
    away = drive.with_name("unplugged")
    drive.rename(away)
    folders.scan()
    item = found()["tiny"]
    assert not item["ready"] and "not connected" in item["problem"]
    with pytest.raises(ValueError, match="not connected"):
        models.resolve(models.Selection(model="tiny"))
    # Another model of the same name must not take its place.
    other = drive.with_name("second")
    original(other / "tiny")
    folders.add(str(other))
    assert set(found()) == {"tiny", "tiny-2"} and models.locate("tiny-2") == other / "tiny"
    away.rename(drive)
    folders.scan()
    assert found()["tiny"]["ready"] and models.locate("tiny") == drive / "tiny"


def test_files_copied_into_the_labs_own_folder_are_found(drive):
    gguf(models.MODELS / "Copied In/model.gguf")
    gguf(models.MODELS / "loose-one.gguf")
    original(models.MODELS / "by-hand")
    folders.scan()
    assert set(found()) == {"model", "loose-one", "by-hand"}


def test_split_and_damaged_files(drive):
    gguf(drive / "big-00001-of-00002.gguf")
    (drive / "broken.gguf").write_bytes(b"GGUF\x03\x00\x00\x00" + b"\xff" * 40)
    gguf(drive / "silent.gguf", chat=False)
    folders.add(str(drive))
    items = found()
    assert set(items) == {"big", "broken", "silent"} and not any(m["ready"] for m in items.values())
    assert "missing" in items["big"]["problem"] and "chat format" in items["silent"]["problem"]
    gguf(drive / "big-00002-of-00002.gguf")
    folders.scan()
    assert found()["big"]["ready"] and len(models.ggufs("big")) == 2


@pytest.mark.parametrize("path", ["models", "", "Z:/does/not/exist"])
def test_bad_folders_are_refused(drive, path):
    with pytest.raises(ValueError):
        folders.add(path)


def test_folders_cannot_overlap(drive):
    folders.add(str(drive))
    (drive / "a").mkdir()
    for path in (drive, drive / "a", drive.parent, models.MODELS):
        with pytest.raises(ValueError, match="already"):
            folders.add(str(path))


def test_downloads_can_go_to_another_drive(drive):
    folders.add(str(drive))
    assert folders.downloads() == models.MODELS
    assert client.put("/api/folders/downloads", json=dict(path=str(drive))).status_code == 200
    assert folders.downloads() == drive
    with pytest.raises(ValueError, match="Add this folder first"):
        folders.choose(str(drive.parent))
    assert client.request("DELETE", "/api/folders", json=dict(path=str(drive))).status_code == 200
    assert folders.downloads() == models.MODELS and drive.is_dir()


def test_moving_keeps_the_name_and_every_byte(drive):
    source = original(models.MODELS / "tiny")
    (source / "notes.json").write_text('{"note": "mine"}')
    want = {p.name: store.digest(p) for p in source.iterdir()}
    folders.add(str(drive))
    _, args = pipelines.command("move", {"model": "tiny", "to": str(drive)})
    assert args[3:5] == ["lab.folders", "move"]
    folders.move("tiny", str(drive))
    assert not source.exists() and models.locate("tiny") == drive / "tiny" and found()["tiny"]["ready"]
    assert {p.name: store.digest(p) for p in (drive / "tiny").iterdir()} == want
    folders.move("tiny", str(models.MODELS))
    assert models.locate("tiny") == source and not (drive / "tiny").exists() and found()["tiny"]["ready"]


def test_a_move_waits_for_a_program_that_reads_the_new_files(drive, monkeypatch):
    source, rename, refused = original(models.MODELS / "tiny"), Path.rename, []

    def busy(self, target):
        if self.name.endswith(".moving") and len(refused) < 2:
            refused.append(self)
            raise PermissionError(5, "Access is denied")
        return rename(self, target)

    monkeypatch.setattr(Path, "rename", busy)
    monkeypatch.setattr(folders.time, "sleep", lambda s: None)
    folders.add(str(drive))
    folders.move("tiny", str(drive))
    assert len(refused) == 2 and not source.exists() and models.locate("tiny") == drive / "tiny"


def test_a_finished_model_is_kept_when_its_name_is_refused(tmp_path, monkeypatch):
    """Hours of work must survive a virus scanner that holds one of the new files."""
    rename, hidden, held = Path.rename, tmp_path / f".{'a' * 32}.4194307", [True]
    store.write(hidden / "model.json", "{}")

    def busy(self, target):
        if held[0]:
            raise PermissionError(5, "Access is denied")
        return rename(self, target)

    monkeypatch.setattr(Path, "rename", busy)
    monkeypatch.setattr(folders.time, "sleep", lambda s: None)
    monkeypatch.setattr(jobs, "MODELS", tmp_path)
    monkeypatch.setattr(jobs, "JOBS", tmp_path / "jobs")
    with pytest.raises(RuntimeError, match="finished and safe"):
        folders.finish(hidden, tmp_path / "mine")
    jobs.recover()  # Still held: the next start leaves it alone instead of tidying it away.
    assert (hidden / "model.json").exists() and not (tmp_path / "mine").exists()
    held[0] = False
    store.write(tmp_path / "mine" / "model.json", "another model took the name")
    jobs.recover()
    assert [f.name for f in (tmp_path / "mine-2").iterdir()] == ["model.json"] and not hidden.exists()
    assert (tmp_path / "mine" / "model.json").read_text() == "another model took the name"


def test_a_bad_copy_never_costs_the_original(drive, monkeypatch):
    source = original(models.MODELS / "tiny")
    folders.add(str(drive))
    monkeypatch.setattr(store, "digest", lambda p: str(p))  # Every comparison fails.
    with pytest.raises(ValueError, match="Nothing was removed"):
        folders.move("tiny", str(drive))
    assert len(list(source.iterdir())) == 3 and not list(drive.iterdir())


def test_a_move_needs_a_folder_that_was_added(drive):
    original(models.MODELS / "tiny")
    with pytest.raises(ValueError, match="not available"):
        pipelines.command("move", {"model": "tiny", "to": str(drive)})


def names(parts, layers=2):
    return [f"model.layers.{i}.{p}.weight" for i in range(layers) for p in parts]


def test_abilities_follow_the_structure_not_the_brand():
    plain = dict(num_hidden_layers=2)
    can, cannot = families.abilities(plain, None, names(LAYER))
    assert {"train", "prune", "silence", "remove_layers", "switch"} <= set(can) and set(cannot) == {"trim_experts"}
    # A mixture of experts: attention as usual, many small feed-forward blocks.
    experts = [*LAYER[3:], "mlp.experts.0.up_proj", "mlp.experts.0.gate_proj", "mlp.experts.0.down_proj"]
    can, cannot = families.abilities({**plain, "num_experts": 8}, None, names(experts))
    assert {"train", "trim_experts"} <= set(can) and "experts" in cannot["prune"] and "silence" in cannot
    # One fused attention matrix, as Phi has.
    can, cannot = families.abilities(plain, None, names(["mlp.up_proj", "mlp.down_proj", "self_attn.qkv_proj"]))
    assert {"train", "prune"} <= set(cannot) and "quantize" in can
    # Some full-attention layers of the 12B have no v_proj.
    odd = [n for n in names(LAYER) if n != "model.layers.1.self_attn.v_proj.weight"]
    assert "train" in families.abilities(plain, None, odd)[0]
    shared = families.abilities({**plain, "num_kv_shared_layers": 1}, None, names(LAYER))[1]
    assert "Switch it off" in shared["remove_layers"]


def test_weights_in_a_format_the_lab_cannot_load_are_explained(drive):
    original(drive / "squeezed", quantization_config=dict(quant_method="gptq", bits=4))
    original(drive / "small", quantization_config=dict(quant_method="bitsandbytes", load_in_4bit=True))
    folders.add(str(drive))
    items = found()
    assert not items["squeezed"]["ready"] and "gptq" in items["squeezed"]["problem"]
    assert items["small"]["fixed"] == "nf4" and "train" not in items["small"]["can"]


def test_browsing_lists_folders_only(drive):
    (drive / "a").mkdir()
    (drive / "secret.txt").write_text("x")
    body = client.get("/api/folders/browse", params=dict(path=str(drive))).json()
    assert [f["name"] for f in body["folders"]] == ["a"]
    assert client.get("/api/folders/browse").json()["folders"]


def test_a_folder_is_found_however_its_path_is_written(drive):
    folders.add(str(drive))
    written = str(drive).replace("\\", "/") + "/"
    folders.choose(written)
    assert folders.read()["downloads"] == folders.read()["folders"][0]
    folders.forget(written)
    assert folders.read()["folders"] == [] and folders.read()["downloads"] is None


def test_two_changes_at_the_same_moment_are_both_seen(drive, monkeypatch):
    """The clock of Windows moves in steps. Two quick changes can carry the same date."""
    import os

    folders.write(dict(folders=["a"], downloads=None, models={}))
    stamp = folders.record().stat().st_mtime_ns
    assert folders.read()["folders"] == ["a"]
    folders.write(dict(folders=["b"], downloads=None, models={}))
    os.utime(folders.record(), ns=(stamp, stamp))
    assert folders.read()["folders"] == ["b"]
