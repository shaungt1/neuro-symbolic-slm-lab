"""The catalogue of described methods: the data holds together and the commands answer."""

import pytest
import yaml
from fastapi.testclient import TestClient

from lab import catalogue
from lab.paths import ROOT


@pytest.fixture(scope="module")
def rows():
    assert catalogue.FILE.exists(), f"the catalogue is missing: {catalogue.FILE}"
    return catalogue.entries()


def test_every_entry_has_the_fields_an_info_dialog_needs(rows):
    for entry in rows:
        missing = [k for k in ["id", "name", "family", "template", "attaches", "sources", "customize",
                               *catalogue.TEXT] if not entry.get(k)]
        assert not missing, f"{entry.get('id')}: {missing}"
        assert entry["family"] in catalogue.FAMILIES
        assert entry["template"] in catalogue.TEMPLATES
        assert entry["maturity"] in ("established", "emerging", "research")
        assert set(entry["attaches"]) <= set(catalogue.PLACES), entry["id"]
        assert 3 <= len(entry["customize"]) <= 8, entry["id"]
        for source in entry["sources"]:
            assert source["title"] and source["url"].startswith("http"), entry["id"]


def test_ids_are_unique_and_links_between_entries_lead_somewhere(rows):
    ids = [entry["id"] for entry in rows]
    assert len(ids) == len(set(ids)), [i for i in ids if ids.count(i) > 1]
    for entry in rows:
        for other in entry.get("see_also") or []:
            assert other in ids, f"{entry['id']} points at {other}, which is not in the catalogue"
            assert other != entry["id"]


def test_the_counts_the_documents_quote_are_the_counts_in_the_data(rows):
    counts = catalogue.counts()
    assert counts["total"] == len(rows)
    assert counts["neuro_symbolic"] + counts["universal"] + counts["optimizations"] == counts["total"]
    assert sum(counts["by_family"].values()) == counts["total"]
    assert sum(counts["by_maturity"].values()) == counts["neuro_symbolic"]
    document = ROOT / catalogue.DOCUMENT
    assert document.exists(), f"the rendered catalogue is missing: {catalogue.DOCUMENT}"
    head = document.read_text("utf8")[:1200]
    for number in (counts["total"], counts["neuro_symbolic"], counts["optimizations"]):
        assert str(number) in head, f"{number} is not in the first lines of {catalogue.DOCUMENT}"


def test_no_entry_claims_to_be_built_or_proven(rows):
    """The catalogue is a reading list. Nothing in it may read as a result from this lab."""
    for entry in rows:
        text = " ".join(entry[key].lower() for key in catalogue.TEXT)
        for forbidden in ("in this lab", "we measured", "our experiment", "proven here"):
            assert forbidden not in text, f"{entry['id']} says '{forbidden}'"


def test_finding_and_showing_a_method(rows, capsys):
    assert catalogue.by_id("text-to-sql"), "text-to-sql should be in the catalogue"
    assert catalogue.by_id("no-such-method") is None
    found = catalogue.find("sql")
    assert found and all("sql" in (e["id"] + e["name"] + e["simple"] + e["what"]).lower() for e in found)
    assert catalogue.main(["show", "text-to-sql"]) == 0
    assert "In plain words" in capsys.readouterr().out
    assert catalogue.main(["show", "no-such-method"]) == 1


def test_selecting_by_place_family_and_template(rows):
    assert all("decoding" in e["attaches"] for e in catalogue.select(place="decoding"))
    assert all(e["family"] == "logic" for e in catalogue.select(family="logic"))
    assert all(e["template"] == "verifier" for e in catalogue.select(template="verifier"))
    assert catalogue.select(family="universal", maturity="established")


def test_the_skill_table_is_up_to_date(rows):
    """The agents' table is generated. If it drifts from the data, the skill misleads whoever reads it."""
    table = ROOT / ".agents" / "skills" / "choose-capabilities" / "every-method.md"
    assert table.exists(), "run: python -m lab.catalogue index"
    assert table.read_text("utf8") == catalogue.index_table(), "run: python -m lab.catalogue index"


def test_the_data_file_stays_readable_as_yaml():
    loaded = yaml.safe_load(catalogue.FILE.read_text("utf8"))
    assert isinstance(loaded, list) and loaded and isinstance(loaded[0], dict)


@pytest.fixture(scope="module")
def client():
    from lab.api import app

    return TestClient(app)


def test_the_api_serves_the_list_and_one_entry(client, rows):
    listing = client.get("/api/catalogue", params={"find": "sql", "limit": 5})
    assert listing.status_code == 200
    body = listing.json()
    assert body["found"] >= 1 and len(body["methods"]) <= 5
    assert body["counts"]["total"] == len(rows)
    assert set(body["methods"][0]) == {"id", "name", "family", "simple", "attaches", "template", "maturity"}

    one = client.get("/api/catalogue/" + body["methods"][0]["id"])
    assert one.status_code == 200
    entry = one.json()
    assert entry["place_names"] and entry["family_name"] and entry["sources"]
    for key in catalogue.TEXT + ["customize"]:
        assert entry[key]

    assert client.get("/api/catalogue/not-a-method").status_code == 404
    assert client.get("/api/catalogue", params={"family": "nonsense"}).status_code == 422


def test_filters_narrow_the_list(client):
    body = client.get("/api/catalogue", params={"family": "logic", "maturity": "established", "limit": 600}).json()
    assert body["found"] == len(catalogue.select(family="logic", maturity="established"))
    assert all(m["family"] == "logic" and m["maturity"] == "established" for m in body["methods"])


def test_every_filter_value_says_what_it_is_for():
    """Someone who does not know the words has to be able to choose."""
    assert set(catalogue.SHAPES) == set(catalogue.TEMPLATES)
    assert set(catalogue.PLACE_TEXT) == set(catalogue.PLACES) and set(catalogue.FAMILY_TEXT) == set(catalogue.FAMILIES)
    assert set(catalogue.INSIDE) < set(catalogue.PLACES)
    for text in [t for _, t in catalogue.SHAPES.values()] + [*catalogue.PLACE_TEXT.values(), *catalogue.FAMILY_TEXT.values()]:
        assert len(text) > 50 and text.endswith("."), text


def test_the_book_says_which_methods_run_in_this_lab():
    from fastapi.testclient import TestClient

    from lab import library
    from lab.api import app

    client = TestClient(app)
    cards = library.cards("methods")[0]
    assert all(catalogue.by_id(c.described_by) for c in cards.values() if c.described_by)
    found = client.get("/api/catalogue?here=true&limit=600").json()
    assert 20 < found["found"] < found["counts"]["total"] and {m["id"] for m in found["methods"]} == set(found["here"])
    assert client.get("/api/catalogue/lora").json()["here"] == [dict(id="lora", name="LoRA")]
    idea = next(c for c in cards.values() if c.status == "idea" and c.described_by == "activation-steering")
    assert idea.described_by not in found["here"], "an idea is not something the lab can run"
