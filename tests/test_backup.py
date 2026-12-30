"""Saving experiments and bringing them back."""

import io
import json
import zipfile

import pytest
import yaml
from fastapi.testclient import TestClient

from lab import backup, paths, store, workspace
from lab.api import app

client = TestClient(app)


def filled(key):
    rid = workspace.attach(key, "q.jsonl", b'{"id":"a","prompt":"What?","answer":"This"}\n', "questions", split="development", source="test").id
    home = store.folder(key)
    store.write(home / "runs" / "note.json", json.dumps(dict(experiment=key, request=dict(experiment=key, prompt="Hi"))))
    store.write(home / "models" / "saved-note" / "model.json", '{"id":"x"}')
    (home / "models" / "saved-note" / "model.safetensors").write_bytes(b"weights")
    return rid


def packed(files):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        for name, body in files.items():
            z.writestr(name, body)
    return out.getvalue()


def test_an_experiment_comes_back_beside_the_one_that_is_here(fresh):
    rid, before = filled(fresh), set(store.folders())
    body = client.get(f"/api/experiments/{fresh}/export").content
    r = client.post("/api/experiments/restore", content=body).json()
    assert r["was"] == fresh and r["id"] not in before and r["changed"] == []
    copy, home = store.load(r["id"]), store.folder(r["id"])
    assert store.locate(copy, copy.resource(rid)).read_bytes() == store.locate(store.load(fresh), copy.resource(rid)).read_bytes()
    note = json.loads((home / "runs" / "note.json").read_bytes())
    assert note["experiment"] == note["request"]["experiment"] == r["id"]
    # Without its weights it is no model, but how it was made is not lost.
    assert not (home / "models").exists() and (home / "left-out/models/saved-note/model.json").exists()
    assert json.loads((store.folder(fresh) / "runs" / "note.json").read_bytes())["experiment"] == fresh


def test_it_keeps_its_number_where_that_is_free_and_changed_files_are_named(fresh, tmp_path, monkeypatch):
    rid = filled(fresh)
    with (store.folder(fresh) / store.load(fresh).resource(rid).path).open("ab") as f:
        f.write(b"\n")
    file = tmp_path / "x.zip"
    file.write_bytes(workspace.export(fresh))
    monkeypatch.setattr(paths, "EXPERIMENTS", tmp_path / "elsewhere")
    r = backup.restore(file)
    assert r["id"] == r["was"] == fresh and len(r["changed"]) == 1 and store.load(fresh).resource(rid)


@pytest.mark.parametrize(
    "files, why",
    [
        ({"a/experiment.yaml": "id: 1", "a/../../evil.txt": "x"}, "Unexpected file"),
        ({"a/experiment.yaml": "id: 1", "/etc/evil": "x"}, "Unexpected file"),
        ({"a/experiment.yaml": "id: 1", "a/C:/evil": "x"}, "Unexpected file"),
        ({"a/experiment.yaml": "id: 1", "a/..\\..\\evil": "x"}, "Unexpected file"),
        ({"a/experiment.yaml": "id: 1", "a/run.exe": "x"}, "not accepted"),
        ({"a/experiment.yaml": "id: 1", "b/other.txt": "x"}, "not a saved experiment"),
        ({"a/readme.md": "x"}, "not a saved experiment"),
        ({"a/experiment.yaml": "id: 1"}, "cannot be read"),
        ({"a/experiment.yaml": "!!python/object/apply:os.system [echo]"}, "cannot be read"),
    ],
)
def test_foreign_or_dangerous_zips_leave_nothing_behind(files, why, fresh):
    before = sorted(p.name for p in paths.EXPERIMENTS.iterdir())
    r = client.post("/api/experiments/restore", content=packed(files))
    assert r.status_code == 422 and why in r.json()["detail"]
    assert sorted(p.name for p in paths.EXPERIMENTS.iterdir()) == before


def test_a_resource_cannot_point_out_of_the_experiment(fresh):
    filled(fresh)
    source = zipfile.ZipFile(io.BytesIO(workspace.export(fresh)))
    files = {n: source.read(n) for n in source.namelist()}
    name = next(n for n in files if n.endswith("/experiment.yaml"))
    e = yaml.safe_load(files[name])
    e["resources"][0]["path"] = "../../secret.txt"
    r = client.post("/api/experiments/restore", content=packed({**files, name: yaml.safe_dump(e)}))
    assert r.status_code == 422 and "leaves the experiment" in r.json()["detail"]


def test_damaged_zips_are_refused(fresh):
    body = bytearray(workspace.export(fresh))
    assert client.post("/api/experiments/restore", content=b"no zip").status_code == 422
    at = body.index(b"experiment.yaml") + 40
    body[at : at + 8] = b"\0" * 8
    r = client.post("/api/experiments/restore", content=bytes(body))
    assert r.status_code == 422, r.text


def test_backup_saves_every_experiment_and_says_what_it_left_out(fresh, tmp_path, capsys):
    filled(fresh)
    workspace.main(["backup", str(tmp_path)])
    out = capsys.readouterr().out
    saved = list(tmp_path.glob("neuroslm-*/*.zip"))
    assert len(saved) == len(store.folders()) and f"{fresh} models/saved-note" in out
    with pytest.raises(ValueError, match="outside"):
        backup.save_all(paths.EXPERIMENTS)
    workspace.main(["restore", str(next(z for z in saved if store.folder(fresh).name in z.name))])
    assert f"It was {fresh}" in capsys.readouterr().out
