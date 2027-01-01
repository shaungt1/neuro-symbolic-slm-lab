"""The explanation of the pipelines, and the check before one is started."""

from collections import namedtuple

import pytest

from lab import manual, pipelines, review

OFFERED = [p["id"] for p in pipelines.PIPELINES if p["group"] not in ("Measure", "Models")]


def test_every_pipeline_is_offered_once_and_fully_explained():
    ways = [w[0] for t in manual.TASKS for w in t["ways"]]
    assert sorted(ways) == sorted(OFFERED)
    for ident in ways:
        assert set(manual.ABOUT[ident]) == {k for k, _ in manual.PARTS}
        assert all(len(text) > 15 and text.endswith(".") for text in manual.ABOUT[ident].values()), ident
    assert all(t["what"].endswith(".") and t["picture"] for t in manual.TASKS)


@pytest.mark.parametrize("ident", OFFERED)
def test_a_chapter_explains_every_setting(ident):
    text = manual.chapter(ident)
    for field in pipelines.BY_ID[ident]["fields"]:
        if field["name"] != "model":
            assert field["help"].replace("|", "/") in text, field["name"]


def test_the_documentation_file_is_up_to_date():
    assert manual.FILE.read_text("utf8") == manual.document(), "Run ./start.sh manual"


def test_every_step_is_a_piece_of_work():
    for ident in OFFERED:
        steps = pipelines.BY_ID[ident]["steps"].rstrip(".").split(",")
        assert all(2 <= len(s.split()) <= 14 and "." not in s.strip().replace(".gguf", "") for s in steps), (ident, steps)


Usage = namedtuple("Usage", "total used free")


@pytest.fixture
def small(tmp_path, monkeypatch):
    """A model of 4 GB that exists only as numbers, a card with 12 GB and no earlier runs."""
    model = dict(id="m", name="Model", bytes=4 * 2**30, memory_mb=dict(bf16=4200, nf4=1400, int8=2400))
    monkeypatch.setattr(review, "registry", lambda: [model])
    monkeypatch.setattr(review, "locate", lambda _: tmp_path / "gone" / "m")
    monkeypatch.setattr(review.devices, "nvidia", lambda: [dict(name="Card", total_mb=12288)])
    monkeypatch.setattr(review.jobs, "listing", lambda **_: [])
    monkeypatch.setattr(review.pipelines, "command", lambda *_: (None, ["python", "-u", "-m", "lab.operations", "x"]))
    monkeypatch.setattr(review.shutil, "disk_usage", lambda _: Usage(0, 0, 100 * 2**30))
    return model


def state(found, title):
    return next(c["state"] for c in found["checks"] if c["title"] == title)


def test_the_check_names_space_memory_and_time(small, monkeypatch):
    found = review.look("gguf", dict(model="m", quant="Q4_K_M"), None)
    assert found["stop"] is None and state(found, "Space on the drive") == "ok" and found["kind"] == "model"
    assert state(found, "Time") == "note"  # Nothing was measured, so nothing is claimed.
    runs = [dict(pipeline="gguf", status="complete", seconds=s, values=dict(model="m")) for s in (100, 200, 900)]
    monkeypatch.setattr(review.jobs, "listing", lambda **_: runs)
    text = next(c["text"] for c in review.look("gguf", dict(model="m"), None)["checks"] if c["title"] == "Time")
    assert "3 minutes" in text and "3 earlier runs" in text


def test_the_check_stops_when_the_drive_is_too_full(small, monkeypatch):
    monkeypatch.setattr(review.shutil, "disk_usage", lambda _: Usage(0, 0, 5 * 2**30))
    found = review.look("merge", dict(model="m"), None)
    assert found["stop"] and state(found, "Space on the drive") == "stop"
    assert review.look("qlora", dict(model="m"), None)["stop"] is None  # An add-on is small.


def test_the_space_for_a_gguf_counts_both_files(small):
    from lab.export import room

    gb = 2**30
    assert room(4 * gb, "BF16") == round(4.2 * gb)
    assert 5.4 * gb < room(4 * gb, "Q4_K_M") < 5.6 * gb  # 16 bits, and 4.9 bits beside it.
    assert review.need("gguf", dict(quant="Q4_K_M"), 4 * gb) == room(4 * gb, "Q4_K_M")


def test_the_check_warns_when_the_card_is_too_small(small):
    small["memory_mb"]["bf16"] = 24000
    assert state(review.look("lora", dict(model="m"), None), "Graphics card") == "note"
    assert state(review.look("qlora", dict(model="m"), None), "Graphics card") == "ok"


def test_a_wrong_setting_is_said_in_a_sentence(small, monkeypatch):
    def refuse(*_):
        raise ValueError("Choose the examples to learn from")

    monkeypatch.setattr(review.pipelines, "command", refuse)
    found = review.look("qlora", dict(model="m"), None)
    assert found["stop"] == "Choose the examples to learn from" and found["command"] is None


def test_a_model_can_be_renamed_and_its_folder_stays(tmp_path, monkeypatch):
    from lab import models
    from lab.routes import models as routes

    monkeypatch.setattr(models, "notes_file", lambda m: tmp_path / f"{m}.json")
    monkeypatch.setattr(routes, "notes_file", lambda m: tmp_path / f"{m}.json")
    monkeypatch.setattr(routes, "known", lambda m: None)
    monkeypatch.setattr(routes, "registry", lambda: [dict(id="a", name="a"), dict(id="b", name="Small one")])
    routes.save_notes("a", routes.Notes(title="My model"))
    assert models.notes("a")["title"] == "My model"
    routes.save_notes("a", routes.Notes(note="only a note"))  # An older page sends no name. It must not remove one.
    assert models.notes("a") == dict(tags=[], note="only a note", title="My model")
    with pytest.raises(ValueError, match="already called"):
        routes.save_notes("a", routes.Notes(title="small ONE"))
