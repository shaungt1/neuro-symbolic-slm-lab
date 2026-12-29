"""Keys are encrypted, shown only by their last characters, and used one after another."""

import sys

import pytest
from fastapi.testclient import TestClient

from lab import assistant, keys
from lab.api import app
from lab.paths import STATE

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
