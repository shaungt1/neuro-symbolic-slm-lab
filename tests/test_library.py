"""The library holds true, checkable cards, and lets new ones in without letting nonsense in."""

import io
import shutil
import zipfile

import pytest
import yaml
from fastapi.testclient import TestClient

from lab import intake, library, metrics, store
from lab.api import app

client = TestClient(app, base_url="http://127.0.0.1:8000")
SHIPPED = library.HOME
# Results and tests of the real experiments are not copied for these checks, so their existence is checked apart.


@pytest.fixture
def shelf(monkeypatch, tmp_path):
    """A copy of the library that a test may change."""
    home = tmp_path / "library"
    shutil.copytree(SHIPPED, home, ignore=shutil.ignore_patterns("inbox"))
    (home / "inbox").mkdir()
    monkeypatch.setattr(library, "HOME", home)
    monkeypatch.setattr(intake, "INBOX", home / "inbox")
    monkeypatch.setattr(library, "evidence", lambda text: None if text.startswith(("test:", "https", "docs/")) else "No")
    return home


METHOD = dict(type="method", id="two_votes", name="Two votes", kind="capability", status="draft", goal="Be right more often.",
              how="Ask twice.", changes="answer", makes="switch", improves=[dict(measure="accuracy", at_least=0.05)],
              protects=[dict(measure="valid_format", allowed_loss=0.02)], controls=[dict(name="Ask once")],
              undo="Switch it off.")  # fmt: skip


def text(**changes):
    return yaml.safe_dump(METHOD | changes)


def test_every_shipped_card_is_valid_and_every_ability_has_one(monkeypatch):
    monkeypatch.setattr(library, "evidence", lambda t: None if t.startswith(("test:", "https", "docs/")) else "No")
    for kind in library.TYPES:
        found, problems = library.cards(kind)
        assert found and problems == [], kind
    methods = library.cards("methods")[0]
    assert {i: p for i, c in methods.items() if (p := library.check(c))} == {}
    assert library.without_card() == []
    for c in methods.values():
        assert not c.tried or all(t.evidence for t in c.tried)
        assert set(c.conflicts) <= set(methods)


def test_evidence_must_exist():
    assert library.evidence("docs/PRUNING.md") is None and library.evidence("https://arxiv.org/abs/2106.09685") is None
    assert "does not exist" in library.evidence("test:" + "0" * 32)
    assert library.evidence("../outside.md") and library.evidence("I saw it once")


def test_templates_are_valid_cards():
    for kind in library.SINGLE:
        assert library.parse(intake.template(kind))[1]
    assert library.check(library.parse(intake.template("method"))[1]) == []


@pytest.mark.parametrize("change,why", [
    (dict(improves=[dict(measure="luck", at_least=0.1)]), "no measure called luck"),
    (dict(protects=[dict(measure="accuracy", allowed_loss=0)]), "greater than 0"),
    (dict(status="proven", run="capability:rules"), "proven needs an entry"),
    (dict(run="capability:magic"), "does not exist"),
    (dict(run="capability:instructions", preset=dict(volume=3)), "no setting called volume"),
    (dict(controls=[]), "also needs controls"),
    (dict(works_with=dict(families=["parrot"])), "no model family called parrot"),
    (dict(improves=[dict(measure="size_gb", at_least=0.5)]), "say by: share"),
])  # fmt: skip
def test_a_card_that_cannot_be_true_is_refused(shelf, change, why):
    with pytest.raises(ValueError, match=why):
        library.save(text(**change))


def test_cards_get_versions_and_remember_results(shelf):
    assert library.save(text(), by="Test").version == 1
    assert library.save(text()).version == 1  # Nothing changed.
    assert library.save(text(goal="Be right much more often.")).version == 2
    assert library.cards("methods")[0]["two_votes"].made_by == "Test"
    library.save(text(id="with_code", name="Runs here", status="trial", run="capability:instructions"))
    done = library.remember("with_code", dict(family="gemma4", model="e2b", result="works", what="Better by 9 points",
                                              evidence="test:abc", date="2026-01-01"))  # fmt: skip
    assert done.status == "proven" and len(done.tried) == 1
    with pytest.raises(ValueError, match="retired"):
        library.remove("methods", "with_code")
    library.remove("methods", "two_votes")
    assert "two_votes" not in library.cards("methods")[0]


def test_a_damaged_card_hides_nothing(shelf):
    before = len(library.cards("methods")[0])
    (shelf / "methods" / "broken.yaml").write_text("type: [", "utf8")
    found, problems = library.cards("methods")
    assert len(found) == before and problems[0]["file"] == "broken.yaml"
    assert client.get("/api/library").json()["problems"]


def test_a_method_becomes_a_switch_in_an_experiment(shelf, fresh):
    made = client.post("/api/library/use", json=dict(method="say_unknown", experiment=fresh)).json()
    assert made["kind"] == "instructions" and "The facts do not say" in made["settings"]["text"]
    assert store.load(fresh).capabilities[0].name == "Say when it does not know"
    refused = client.post("/api/library/use", json=dict(method="qlora", experiment=fresh))
    assert refused.status_code == 422 and "Pipelines" in refused.json()["detail"]


def test_which_methods_fit_a_model():
    methods, families = library.cards("methods")[0], library.cards("families")[0]
    original = dict(id="m", family="gemma4_text", fixed=None, can=["train", "silence", "quantize", "convert"],
                    cannot=dict(remove_layers="Its layers share information"))  # fmt: skip
    small = dict(id="g", family="qwen3", fixed="gguf", can=["chat", "test"], cannot={})

    def state(name, model):
        found = library.fit(methods[name], model, None, families)
        return found["state"], " ".join(found["stop"])

    assert state("rules", original)[0] == state("rules", small)[0] == "yes"
    assert state("remove_layers", original) == ("no", "Its layers share information")
    assert state("fixed_format", small)[0] == "yes" and "Compress" in state("fixed_format", original)[1]
    assert state("qlora", small)[0] == "no" and state("fused_norm", small)[0] == "no"
    assert state("steering", original)[0] == "no"


# --- What arrives


def test_the_inbox_keeps_raw_material(shelf):
    i = client.post("/api/library/inbox", json=dict(text="# Ask twice\nA paper says so.", link="https://example.com/p")).json()
    assert i["title"] == "Ask twice" and i["state"] == "new"
    assert client.post("/api/library/inbox", json=dict(link="https://example.com/p")).status_code == 422
    brief = client.get(f"/api/library/brief?item={i['id']}").text
    assert "A paper says so." in brief and "`accuracy`" in brief and "capability:instructions" in brief and "rules" in brief
    said = "Here it is.\n```yaml\n" + text(status="proven", tried=[dict(x=1)]) + "```\n```yaml\nid: x\n```\n"
    drafted = client.post(f"/api/library/inbox/{i['id']}/answer", json=dict(text=said)).json()
    good, bad = drafted["drafts"]
    assert drafted["state"] == "drafted" and good["problems"] == [] and bad["problems"]
    assert "status: draft" in good["text"] and "tried" not in good["text"]  # It cannot call itself tested.
    client.post("/api/library/cards", json=dict(text=good["text"], item=i["id"], by="AI draft"))
    assert client.get("/api/library/inbox").json() == [] and intake.item(i["id"])["cards"] == ["two_votes"]
    assert library.cards("methods")[0]["two_votes"].made_by == "AI draft"


def test_an_answer_without_a_card_is_explained(shelf):
    i = intake.receive("Something")
    with pytest.raises(ValueError, match="I could not open it"):
        intake.answer(i["id"], "I could not open it.")


def test_the_connected_assistant_can_write_drafts(shelf, monkeypatch):
    from lab import assistant

    i = intake.receive("Ask twice")
    with pytest.raises(ValueError, match="Connect an assistant"):
        intake.ask(i["id"])
    monkeypatch.setitem(assistant.session, "provider", "openai")
    monkeypatch.setitem(assistant.session, "model", "m")
    monkeypatch.setattr(assistant, "reply", lambda found, system, turns: ("```yaml\n" + text() + "```", False))
    assert "ChatGPT" in intake.ask(i["id"])["drafted_by"]

    # A card with mistakes goes back once, with the mistakes named.
    said, answers = [], [text(makes="answer"), text()]
    monkeypatch.setattr(assistant, "reply", lambda found, system, turns: (
        said.append(turns[-1]["content"]) or "```yaml\n" + answers[len(said) - 1] + "```", False))  # fmt: skip
    assert intake.ask(i["id"])["drafts"][0]["problems"] == []
    assert len(said) == 2 and "makes" in said[1]


def test_an_unchanged_template_is_not_a_card(shelf):
    for kind in ("method", "tool", "rubric", "family", "measure"):
        with pytest.raises(ValueError, match="still the template"):
            library.save(intake.template(kind))


CSV = """Name;Category;Description;How;Changes;Makes;Improves;Protects;Controls;Undo;Colour
Ask twice;capability;Be right more often;Asks two times;answer;switch;Fully correct +5 points;response_ms 50%; Ask once;Switch it off;red
Only an idea;optimization;Be much faster;;;;;;;;
No goal at all;;;;;;;;;;
Decision rules;capability;The same as before;;;;;;;;
Wrong target;capability;Something nice;x;answer;switch;luck a lot;;;;
"""


def test_a_table_is_sorted_into_drafts_ideas_and_the_inbox(shelf):
    before = set(library.cards("methods")[0])
    (shelf / "methods" / "same.yaml").write_text(text(id="decision_rules", name="Same", status="idea"), "utf8")
    url = "/api/library/import?name=list.csv"
    found = client.post(url, content=CSV.encode()).json()
    assert [r["becomes"] for r in found["rows"]] == ["draft", "idea", "inbox", "skipped", "problem"]
    assert "colour" in found["rows"][0]["why"] and set(library.cards("methods")[0]) == before | {"decision_rules"}
    client.post(url + "&apply=true&by=Me", content=CSV.encode())
    made = library.cards("methods")[0]
    assert made["ask_twice"].improves[0].at_least == 0.05 and made["ask_twice"].protects[0].allowed_loss == 0.5
    assert made["only_an_idea"].status == "idea" and made["ask_twice"].made_by == "Me"
    assert [i["title"] for i in intake.inbox()] == ["No goal at all"]


def excel(rows):
    cells = "".join("<row>" + "".join(f'<c r="{chr(65 + i)}{n}" t="inlineStr"><is><t>{v}</t></is></c>' for i, v in enumerate(r) if v)
                    + "</row>" for n, r in enumerate(rows, 1))  # fmt: skip
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("xl/worksheets/sheet1.xml", f"<worksheet {ns}><sheetData>{cells}</sheetData></worksheet>")
    return out.getvalue()


def test_excel_and_json_tables(shelf):
    rows = [["name", "", "kind", "goal"], ["From Excel", "", "runtime", "Be faster with less"]]
    found = intake.table("list.xlsx", excel(rows))
    assert found["rows"][0]["becomes"] == "idea" and found["rows"][0]["id"] == "from_excel"
    tool = b'[{"name": "Some tool", "use_for": "scoring; charts", "what": "Draws charts", "licence": "MIT", "link": "https://example.com"}]'
    assert intake.table("list.json", tool, apply=True)["counts"]["tool"] == 1
    assert library.cards("tools")[0]["some_tool"].use_for == ["scoring", "charts"]
    with pytest.raises(ValueError, match="Not a readable Excel file"):
        intake.table("list.xlsx", b"not a zip")


def test_the_audit_is_a_work_list(shelf, monkeypatch):
    intake.receive("Look at this one day")
    library.save(text(name="Decision rules in the prompts", status="idea"))
    rows = library.audit()
    assert any(r["what"].startswith("Waiting in the inbox") for r in rows)
    assert any(r["card"] in ("two_votes", "rules") and "Looks like" in r["what"] for r in rows)
    assert not [r for r in rows if r["level"] == "broken"]


def test_how_many_questions_are_needed():
    assert metrics.needed(0.05) == 314 and metrics.needed(0.02) > 1900


def test_the_inbox_can_be_worked_through_by_command(monkeypatch, tmp_path):
    from lab import intake

    monkeypatch.setattr(intake, "INBOX", tmp_path)
    for n in range(4):
        intake.receive(f"Idea number {n} about faster answers", title=f"Idea {n}")
    asked = []

    def send(method, path):
        asked.append((method, path))
        if path == "assistant":
            return dict(connected=True, name="Test", model="tiny", leaves=False)
        if len(asked) == 3:
            raise ValueError("The answer was cut off")
        return dict(drafts=[dict(problems=[])])

    said = list(intake.work(3, send))
    assert said[0].endswith("Nothing leaves this computer.") and "cut off" in said[2]
    assert said[-1].startswith("2 drafted, 1 failed, 1 still wait") and len(asked) == 4
    with pytest.raises(ValueError, match="Connect an assistant"):
        list(intake.work(3, lambda *a: dict(connected=False)))


def test_models_that_do_not_continue_a_text_are_refused():
    from lab import families

    assert families.abilities(dict(architectures=["BertForSequenceClassification"]), None, ())[0] == []
    can, cannot = families.abilities(dict(architectures=["T5ForConditionalGeneration"], is_encoder_decoder=True), None, ())
    assert can == [] and "cannot run it" in cannot["chat"]
    assert "chat" in families.abilities(dict(architectures=["Qwen3ForCausalLM"]), None, ())[0]
    assert "chat" in families.abilities({}, None, ())[0]  # Says nothing, so it is not refused.
