"""Keys are encrypted, shown only by their last characters, and used one after another."""

import os
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from lab import assistant, keys
from lab.api import app
from lab.paths import ROOT, STATE

client = TestClient(app, base_url="http://127.0.0.1:8000")
windows = pytest.mark.skipif(sys.platform != "win32", reason="Keys are encrypted by Windows")
ONE, TWO = "sk-first-key-0001", "sk-second-key-0002"


@pytest.fixture
def empty(monkeypatch, tmp_path):
    monkeypatch.setattr(keys, "ENV", tmp_path / ".env")
    (STATE / "keys.db").unlink(missing_ok=True)
    yield tmp_path / ".env"
    assistant.disconnect()
    (STATE / "keys.db").unlink(missing_ok=True)


@windows
def test_a_saved_key_is_encrypted_and_never_shown(empty):
    said = [client.post("/api/keys", json=dict(vendor="openai", key=k, label=n)).text
            for k, n in ((ONE, "Work"), (TWO, "Private"))]  # fmt: skip
    said += [client.get("/api/keys").text, client.get("/api/assistant").text]
    raw = b"".join(f.read_bytes() for f in STATE.rglob("*") if f.is_file())
    for secret in (ONE, TWO):
        assert secret.encode() not in raw and not any(secret in s for s in said)
    rows = client.get("/api/keys").json()["keys"]
    assert [(r["label"], r["hint"], r["preferred"]) for r in rows] == [("Work", "0001", 1), ("Private", "0002", 0)]
    assert client.post("/api/keys", json=dict(vendor="openai", key=ONE)).status_code == 422
    client.patch(f"/api/keys/{rows[1]['id']}", json=dict(preferred=True))
    assert keys.choose("openai")[0]["key"] == TWO
    client.delete(f"/api/keys/{rows[1]['id']}")
    assert [k["key"] for k in keys.choose("openai")] == [ONE]


@windows
def test_the_next_key_is_used_when_one_is_refused(empty, monkeypatch):
    keys.add("openai", ONE)
    keys.add("openai", TWO)
    asked = []

    def call(found, path, body=None, timeout=0):
        asked.append(found["key"])
        if found["key"] == ONE:
            raise assistant.Refused("ChatGPT did not accept this key")
        return dict(data=[dict(id="m1")])

    monkeypatch.setattr(assistant, "call", call)
    assert client.post("/api/assistant/models", json=dict(provider="openai")).json() == dict(models=["m1"])
    assert asked == [ONE, TWO]
    # The refused key is remembered, so it is not tried first again.
    assert client.post("/api/assistant", json=dict(provider="openai", model="m1")).json()["connected"]
    assert asked[2] == TWO
    client.delete("/api/assistant")
    assert client.get("/api/assistant").json()["last"] == dict(provider="openai", model="m1", url="")


def test_the_env_file_is_read_and_not_copied(empty):
    empty.write_text('# comment\nexport ANTHROPIC_API_KEY="sk-from-file-9999"\nOTHER=1\n', "utf8")
    row = client.get("/api/keys").json()["keys"][0]
    assert row["vendor"] == "claude" and row["hint"] == "9999" and row["id"] == "env:claude"
    assert keys.choose("claude")[0]["key"] == "sk-from-file-9999" and keys.choose("openai") == []
    assert client.get("/api/assistant").json()["providers"]["claude"]["saved"]
    refused = client.post("/api/assistant", json=dict(provider="openai", model="x"))
    assert refused.status_code == 422 and "needs an API key" in refused.json()["detail"]


def test_an_error_from_a_service_is_readable():
    assert assistant.reason('{"error": {"message": "Too long"}}') == "Too long"
    assert assistant.reason('[{"error": {"message": "Bad"}}]') == "Bad" and assistant.reason("<html>") == "<html>"


def test_a_rejected_key_is_not_repeated_in_the_error(empty):
    long = "sk-" + "z" * 700
    said = client.post("/api/keys", json=dict(vendor="openai", key=long))
    assert said.status_code == 422 and "zzzz" not in said.text


def test_keys_are_kept_outside_the_project():
    """Everything in the project folder may be published with Git. Asked of a fresh lab with no settings of its own."""
    clean = {k: v for k, v in os.environ.items() if not k.startswith("LAB_")}
    said = subprocess.run([sys.executable, "-c", "from lab import paths; print(paths.KEYS)"], cwd=ROOT, env=clean,
                          capture_output=True, text=True, check=True)  # fmt: skip
    place = Path(said.stdout.strip())
    assert place.is_absolute() and ROOT not in [place, *place.parents]


def test_the_published_file_holds_no_key():
    """runs/keys.db is in Git. It was left there empty, and has to stay empty."""
    if (old := ROOT / "runs" / "keys.db").is_file():
        with closing(sqlite3.connect(f"{old.as_uri()}?mode=ro", uri=True)) as db:
            count = db.execute("select count(*) from keys").fetchone()[0]
        assert count == 0, "A key is in the project folder. Restart the lab, open Settings, Your keys, and it is moved"


@windows
def test_a_key_saved_by_an_older_version_is_moved(empty, monkeypatch, tmp_path):
    keys.add("openai", ONE, "Work")  # KEYS is STATE here, so this is how an older version saved it.
    keys.last("openai|m1")
    monkeypatch.setattr(keys, "KEYS", tmp_path / "private")
    for _ in range(2):  # Opening it again changes nothing.
        assert [k["key"] for k in keys.choose("openai")] == [ONE] and keys.last() == "openai|m1"
        assert [(r["label"], r["preferred"]) for r in keys.listing()["keys"]] == [("Work", 1)]
    with closing(sqlite3.connect(STATE / "keys.db")) as old:
        assert old.execute("select count(*) from keys").fetchone()[0] == 0
    assert b"0001" not in (STATE / "keys.db").read_bytes()  # Overwritten, not only unlinked.
    # The older version is still running and saves another one.
    monkeypatch.setattr(keys, "KEYS", STATE)
    keys.add("openai", TWO, "Private")
    monkeypatch.setattr(keys, "KEYS", tmp_path / "private")
    assert [(r["label"], r["preferred"]) for r in keys.listing()["keys"]] == [("Work", 1), ("Private", 0)]
