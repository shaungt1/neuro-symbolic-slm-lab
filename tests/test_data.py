"""Bringing tables and public sets in, and looking at what is in the data."""

import io
import json
import random
import zipfile

import pytest

from lab import (
    explore,
    importing,
    intake,
    library,
    quality,
    resources,
    store,
    workspace,
)
from lab.paths import ROOT


@pytest.fixture
def key(fresh):
    return fresh


def rows(n, **more):
    return [dict(question=f"What is {i} plus {i}?", answer=f"Add them. #### {2 * i}", **more) for i in range(n)]


def public(monkeypatch, table, features=()):
    """A public set without the internet. It answers like the real address does."""

    def ask(path):
        if path.startswith("splits"):
            return dict(splits=[dict(config="main", split="train"), dict(config="main", split="test")])
        at = dict(x.split("=") for x in path.split("?")[1].split("&"))
        start, size = int(at["offset"]), int(at["length"])
        asked.append(start)
        return dict(features=list(features), num_rows_total=len(table),
                    rows=[dict(row_idx=start + i, row=r, truncated_cells=[]) for i, r in enumerate(table[start : start + size])])  # fmt: skip

    asked = []
    monkeypatch.setattr(importing, "ask", ask)
    monkeypatch.setattr(importing, "about", lambda repo: dict(licence="mit", version="abc123"))
    return asked


# --- Matching columns


def test_columns_are_guessed_from_their_names_and_contents():
    got = importing.guess(rows(20))
    assert (got["prompt"], got["answer"], got["after"], got["scoring"]) == ("question", "answer", "####", "number")
    labels = [dict(text=f"Request number {i}", intent=["refund", "status"][i % 2]) for i in range(20)]
    got = importing.guess(labels)
    assert (got["prompt"], got["answer"], got["scoring"], got["labels"]) == ("text", "intent", "label", ["refund", "status"])
    # Without a known name, the longest text is the question.
    assert importing.guess([dict(nummer="1", frage="Wie viele Beine hat eine Spinne?", antwort="8")])["prompt"] == "frage"


@pytest.mark.parametrize("answer, marks, letter", [
    ("B", ["A", "B", "C"], "B"), (1, [], "B"), ("green", [], "B"), ("2", ["1", "2", "3"], "B"), ("(c)", [], "C"),
    ("purple", [], ""), (7, [], ""),
])  # fmt: skip
def test_right_choice_becomes_a_letter(answer, marks, letter):
    assert importing.letter_of(answer, ["red", "green", "blue"], marks) == letter


def test_multiple_choice_with_letters_that_do_not_start_at_a():
    row = dict(q="Pick one", choices=dict(text=["red", "green"], label=["1", "2"]), key="2")
    kept, wrong = importing.convert([row], dict(prompt="q", answer="key", options="choices", scoring="label"))
    assert not wrong and kept == [dict(prompt="Pick one\n\nA. red\nB. green", answer="B")]


def test_nested_columns_patterns_and_missing_answers():
    table = [dict(p="The sky is blue.", q="Which colour?", answers=dict(text=["blue", "Blue"])),
             dict(p="The sky is blue.", q="Which size?", answers=dict(text=[]))]  # fmt: skip
    recipe = dict(prompt="Text: {p}\nQuestion: {q}", answer="answers.text.0", accept="answers.text")
    kept, wrong = importing.convert(table, recipe)
    assert len(kept) == 1 and len(wrong) == 1  # Nothing is invented for the empty one.
    kept, wrong = importing.convert(table, recipe | dict(if_empty="unknown"))
    assert [k["answer"] for k in kept] == ["blue", "unknown"] and not wrong
    assert kept[0]["prompt"] == "Text: The sky is blue.\nQuestion: Which colour?" and kept[0]["accept"] == ["Blue"]


def test_false_and_zero_are_answers():
    kept, _ = importing.convert([dict(q="Is it?", a=False), dict(q="How many?", a=0)], dict(prompt="q", answer="a"))
    assert [k["answer"] for k in kept] == ["no", "0"]


def test_uploaded_table_becomes_a_question_set_with_its_own_marking(key):
    held = workspace.receive(key, "", "fragen.csv", b"Frage;Antwort\nWie viele Beine hat eine Spinne?;8\nWie viele Tage?;366\n")
    source = dict(token=held["token"], file=held["files"][0]["id"])
    seen = importing.look(source)
    assert [c["name"] for c in seen["columns"]] == ["frage", "antwort"]
    new = importing.bring(key, source, seen["recipe"] | dict(answer="antwort", scoring="number"), split="development")
    assert len(new["files"]) == 1 and new["files"][0]["report"]["errors"] == []
    done = workspace.commit(key, new["token"], new["files"], "Own table", "Me")
    e = store.load(key)
    assert done["failed"] == [] and e.resources[0].count == 2
    assert e.marking(e.resources[0].id).scoring == "number" and e.task.scoring == "exact"
    from lab.usecases import task_for

    case = task_for(key).cases(e.resources[0].id, True)[0]
    assert case.judge("It has 8 legs, so 8.", [])["score"]["total"] is True


# --- Public sets


def test_public_set_is_a_repeatable_sample_from_all_over(key, monkeypatch):
    asked = public(monkeypatch, rows(5000))
    seen = importing.look(dict(repo="https://huggingface.co/datasets/someone/sums"))
    assert seen["part"] == "main/test" and seen["total"] == 5000 and not seen["known"]
    asked.clear()
    first = importing.bring(key, seen["source"], seen["recipe"], take=50)
    assert len(set(asked)) <= importing.PAGES + 1 and max(asked) > 2500
    assert first["files"][0]["report"]["count"] == 50
    assert "version abc123" in first["source"] and "licence mit" in first["source"]
    texts = [(workspace.STATE / "uploads" / h["token"] / h["files"][0]["id"]).read_text("utf8")
             for h in (first, importing.bring(key, seen["source"], seen["recipe"], take=50))]  # fmt: skip
    assert texts[0] == texts[1]


def test_numbered_classes_get_their_names(key, monkeypatch):
    table = [dict(text=f"Request {i}", label=i % 3) for i in range(30)]
    public(monkeypatch, table, [dict(name="label", type=dict(names=["card", "loan", "other"]))])
    seen = importing.look(dict(repo="a/b"))
    held = importing.bring(key, seen["source"], seen["recipe"] | dict(instructions="One of: {labels}"), take=30)
    assert held["task"]["labels"] == ["card", "loan", "other"] and held["task"]["instructions"] == "One of: card, loan, other"


def test_every_recipe_in_the_library_is_complete():
    known = [t for t in library.cards("tools")[0].values() if t.recipe]
    assert len(known) >= 15
    for t in known:
        assert "/datasets/" in t.link and t.recipe.config and t.recipe.split, t.id
        assert t.recipe.answer or t.recipe.to == "calibration", t.id


@pytest.mark.parametrize("name", ["../../etc", "https://evil.example/a/b", "a/b?x=1", "one"])
def test_odd_names_are_refused(name):
    with pytest.raises(ValueError):
        importing.parts(name)


# --- Looking at the data


def test_near_copies_are_found_exactly():
    luck = random.Random(1)
    texts = [" ".join(luck.choice("abcdefgh") for _ in range(luck.randint(3, 9))) for _ in range(300)]

    def share(a, b):
        a, b = explore.shingles(a), explore.shingles(b)
        return len(a & b) / len(a | b)

    slow = {(i, j) for i in range(300) for j in range(i + 1, 300) if share(texts[i], texts[j]) >= 0.4}
    assert slow and {(a, b) for a, b, _ in explore.alike(texts, 0.4)} == slow


@pytest.mark.parametrize("text, kinds", [
    ("Write to anna.berg@firma.de", ["email"]), ("Write to anna@example.com", []), ("Call +49 170 1234567 today", ["phone"]),
    ("Card 4111 1111 1111 1111", ["card"]), ("Order 1234 5678 9012 3456", []), ("In 2024 we sold 1,200 of 3.5", []),
    ("Pay to DE89 3704 0044 0532 0130 00", ["iban"]), ("sk-abcdefghijklmnop1234", ["key"]), ("Total: 10 20 30 40", []),
])  # fmt: skip
def test_private_data(text, kinds):
    assert explore.private(text) == kinds


def add(key, name, table, kind="questions"):
    data = "".join(json.dumps(r) + "\n" for r in table).encode()
    return workspace.attach(key, name, data, kind, split="development" if kind == "questions" else None)


def test_leaks_repeats_and_contradictions_are_reported(key):
    long = "The members of the northern chapter met on Monday to vote about the new rule for {} mentors in the group."
    add(key, "test.jsonl", [dict(prompt=long.format("young"), answer="a"), dict(prompt="Is it raining?", answer="yes"),
                            dict(prompt="Is it raining? ", context="", answer="no", facts=dict())])  # fmt: skip
    add(key, "train.jsonl", [dict(prompt=long.format("older"), answer="b")], "training")
    seen = explore.look(key)
    titles = {f["title"]: f for f in seen["findings"]}
    assert any("more than one file" in t for t in titles)
    assert any("two different answers" in t and f["level"] == "problem" for t, f in titles.items())
    assert {f["name"]: f["rows"] for f in seen["files"]} == {"test": 3, "train": 1}


def test_pairs_may_be_alike(key):
    long = "The members of the northern chapter met on Monday to vote about the new rule for {} mentors in the group."
    add(key, "pairs.jsonl", [dict(id=x, prompt=long.format(x), answer=x, pair="p1", pair_expects="change") for x in ("young", "older")])
    assert not any("nearly" in f["title"] and f["level"] != "ok" for f in explore.look(key)["findings"])


def test_smallest_visible_gain_shrinks_with_the_square_root():
    assert explore.smallest(400) == pytest.approx(explore.smallest(100) / 2) and 0.08 < explore.smallest(100) < 0.09


# --- Marking of one set


def test_own_marking_can_be_set_and_removed_and_belongs_to_a_locked_plan(key):
    r = add(key, "a.jsonl", [dict(prompt="Two plus two?", answer="4")])
    before = store.plan(store.load(key))["hash"]
    workspace.change(key, r.id, dict(marking=dict(scoring="number")))
    assert store.load(key).marking(r.id).scoring == "number"
    assert store.plan(store.load(key))["hash"] == before  # A development set is not part of the final plan.
    workspace.change(key, r.id, dict(split="test"))
    assert store.plan(store.load(key))["hash"] != before
    workspace.change(key, r.id, dict(marking=None))
    assert store.load(key).marking(r.id).scoring == "exact" and store.plan(store.load(key))["hash"] == before
    with pytest.raises(ValueError):
        workspace.change(key, r.id, dict(marking=dict(scoring="magic")))


# --- What tests give back


@pytest.fixture
def tested(key, monkeypatch):
    """Two brought-in tests on a public set with two topics."""
    from lab import benchmark

    table = [dict(question=f"What is {i} plus {i}?", answer=f"#### {2 * i}", topic="small" if i < 10 else "large") for i in range(40)]
    public(monkeypatch, table)
    seen = importing.look(dict(repo="a/b"))
    held = importing.bring(key, seen["source"], seen["recipe"] | dict(group="topic"), take=40)
    assert workspace.commit(key, held["token"], held["files"], held["source"], held["made_by"])["failed"] == []
    e = store.load(key)
    cases = {c.id: c for c in benchmark.task_for(key).cases(e.resources[0].id, True)}
    good = [dict(id=i, answer=f"=2+3 is wrong, it is {c.key}") for i, c in cases.items()]
    weak = [dict(r, answer="7") if cases[r["id"]].record["group"] == "large" else r for r in good]
    return key, [benchmark.bring(key, e.resources[0].id, n, a, allow_draft=True)["id"] for n, a in (("Weak", weak), ("Good", good))]


def test_topics_exports_and_general_skill(tested):
    import csv
    import io

    from lab import benchmark, measures

    key, ids = tested
    c = benchmark.compare(ids)
    assert [(t["name"], [r["rate"] for r in t["rates"]]) for t in c["topics"]] == [("large", [0, 1]), ("small", [1, 1])]
    assert "## By topic" in benchmark.markdown(c)
    assert measures.values(benchmark.load(ids[1], rows=True))["general_skill"]["value"] == 1  # Its questions are public.
    rows = list(csv.DictReader(io.StringIO(benchmark.results_table(key).lstrip("\ufeff"))))
    assert {r["test"]: float(r["accuracy"]) for r in rows} == {ids[0]: 0.25, ids[1]: 1} and float(rows[0]["accuracy_low"]) < 1
    answers = list(csv.DictReader(io.StringIO(benchmark.answers_table(ids[0]).lstrip("\ufeff"))))
    assert len(answers) == 40 and {a["result"] for a in answers} == {"right", "wrong"}
    assert not any(a["answer"].startswith("=") for a in answers)  # A spreadsheet must not run an answer.


def test_the_assistant_can_read_a_pdf(key, monkeypatch):
    from lab import assistant, intake

    r = workspace.attach(key, "rules.pdf", b"%PDF-1.4 made up", "document")
    monkeypatch.setattr(intake, "words_of", lambda name, data: "Members need five years.")
    assert "five years" in assistant.documents(store.load(key), [r.id])
    monkeypatch.setattr(intake, "words_of", lambda name, data: "  ")
    with pytest.raises(ValueError, match="pictures"):
        assistant.documents(store.load(key), [r.id])


def test_a_table_can_be_added_from_the_terminal(key, tmp_path, capsys):
    from types import SimpleNamespace as Args

    table = tmp_path / "list.csv"
    table.write_text("Nr;Aufgabe;Loesung\n1;What is 2 plus 2?;4\n2;What is 3 plus 3?;6\n3;No answer here;\n", "utf8")
    args = dict(what=str(table), split="", set=["prompt=Aufgabe", "answer=Loesung"], purpose="development", source="", made_by="")
    importing.command(Args(action="look", **args))
    seen = json.loads(capsys.readouterr().out)
    assert seen["recipe"]["answer"] == "loesung" and seen["usable"] == 2
    assert importing.from_file(table, ["prompt=Nr. {Nr}: {Aufgabe}"])["rows"][0]["prompt"] == "Nr. 1: What is 2 plus 2?"
    with pytest.raises(ValueError, match="--source"):
        importing.command(Args(action="add", experiment=key, **args))
    importing.command(Args(action="add", experiment=key, **args | dict(source="Class test", made_by="A teacher")))
    r = store.load(key).resources[0]
    assert (r.source, r.made_by) == ("Class test", "A teacher") and "could not be used" in capsys.readouterr().out
    with pytest.raises(ValueError, match="name=value"):
        importing.changed(dict(prompt="x"), ["nonsense"])


def template():
    """The table in the skill for turning a document into questions, as CSV."""
    import csv
    import io

    text = (ROOT / ".agents/skills/build-dataset/template.md").read_text("utf8")
    out = io.StringIO()
    csv.writer(out).writerows([c.strip() for c in line.strip("|").split("|")] for line in text.splitlines()
                              if line.startswith("|") and "---" not in line)  # fmt: skip
    return out.getvalue().encode()


def test_the_template_of_the_skill_is_a_valid_question_set(key):
    body = template()
    assert resources.detect("handbook.csv", body) == "questions"
    report = resources.inspect("questions", "handbook.csv", body)
    assert not report["errors"] and report["count"] == 4
    r = workspace.attach(key, "handbook.csv", body, "questions", split="development", source="Handbook", made_by="Test")
    case = benchmark_cases(key, r.id)[0]
    assert case.record["accept"] == ["$120"] and case.record["source"] == "handbook.pdf, page 4"
    assert "handbook" not in json.dumps(case.messages([])[0])  # The model must not see where the answer is.


def benchmark_cases(key, rid):
    from lab import benchmark

    return benchmark.task_for(key).cases(rid, True)


def test_matching_keeps_the_columns_of_the_lab():
    rows = importing.intake.rows_of("handbook.csv", template())
    kept, wrong = importing.convert(rows, importing.guess(rows))
    assert not wrong and kept[0]["accept"] == ["$120"] and kept[1]["pair"] == "years-5" and kept[1]["source"].endswith("page 7")


def test_a_mistake_in_a_question_table_is_named():
    body = b"id,prompt,answer,facts\nq1,How many?,3,not json\n"
    assert resources.detect("list.csv", body) == "questions"
    assert "facts must be JSON" in resources.inspect("questions", "list.csv", body)["errors"][0]
    assert resources.several('["a; b", "c"]') == ["a; b", "c"] and resources.several("120") == ["120"]


# --- Excel


@pytest.mark.parametrize("old, day", [("0", 46082), ("1", 44620)])
def test_excel_cells_read_the_way_a_person_sees_them(old, day):
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    cells = [f'<c s="1"><v>{day}</v></c>', f'<c s="2"><v>{day}.5</v></c>', '<c t="b"><v>1</v></c>', "<c><v>1.1000000000000001</v></c>",
             '<c s="3"><v>12.5</v></c>', "<c><v>46082</v></c>"]  # fmt: skip
    body = "".join(f'<row>{c.replace("<c", f"""<c r="A{n}" """, 1)}</row>' for n, c in enumerate(cells, 1))
    file = io.BytesIO()
    with zipfile.ZipFile(file, "w") as z:
        z.writestr("xl/workbook.xml", f'<workbook {ns}><workbookPr date1904="{old}"/></workbook>')
        z.writestr("xl/styles.xml", f'<styleSheet {ns}><numFmts><numFmt numFmtId="164" formatCode="[$-409]d\\-mmm\\-yy h:mm"/>'
                   '<numFmt numFmtId="165" formatCode="[Red]0.0 &quot;days&quot;"/></numFmts><cellXfs><xf numFmtId="0"/>'
                   '<xf numFmtId="14"/><xf numFmtId="164"/><xf numFmtId="165"/></cellXfs></styleSheet>')  # fmt: skip
        z.writestr("xl/worksheets/sheet1.xml", f"<worksheet {ns}><sheetData>{body}</sheetData></worksheet>")
    assert [r[0] for r in intake.sheet(file.getvalue())] == ["2026-03-01", "2026-03-01 12:00", "TRUE", "1.1", "12.5", "46082"]


GRAPHML = """<?xml version="1.0" encoding="utf-8"?>
<graphml xmlns="http://graphml.graphdrawing.org/xmlns">
  <key id="k0" for="node" attr.name="kind" attr.type="string" />
  <key id="k1" for="node" attr.name="label" attr.type="string" />
  <key id="k2" for="node" attr.name="role" attr.type="string" />
  <key id="k3" for="node" attr.name="years" attr.type="long" />
  <key id="k4" for="edge" attr.name="relation" attr.type="string" />
  <graph edgedefault="directed">
    <node id="m1"><data key="k0">Member</data><data key="k1">Dana</data>
      <data key="k2">mentor</data><data key="k3">9</data></node>
    <node id="g1"><data key="k0">Group</data><data key="k1">Board</data></node>
    <edge source="m1" target="g1"><data key="k4">participates in</data></edge>
  </graph>
</graphml>
"""


def test_a_graph_keeps_every_field_its_records_carry():
    """A GraphML file written from real records holds a field per column. Dropping them made a
    complete graph look like it was missing half of itself, and an ontology naming those fields
    could not be checked at all."""
    data = resources.graph_data("people.graphml", GRAPHML.encode())
    member = next(n for n in data["nodes"] if n["id"] == "m1")
    assert member["label"] == "Dana" and member["kind"] == "Member"
    assert member["role"] == "mentor" and member["years"] == 9  # The fields the lab does not name.
    assert data["edges"][0]["relation"] == "participates in"
    # The four the lab needs are always there, even on a node that declares none of them.
    group = next(n for n in data["nodes"] if n["id"] == "g1")
    assert group["kind"] == "Group" and group["description"] == ""


def test_an_ontology_can_check_the_fields_a_graph_carries():
    """The point of keeping them: a kind that names its fields is checkable against the graph."""
    graph = resources.graph_data("people.graphml", GRAPHML.encode())
    ontology = dict(kinds=dict(Member=dict(fields=["role", "years"]), Group=dict(fields=[])),
                    relations={"participates in": {}})  # fmt: skip
    missing = [
        f"{n['id']}: {f} is missing"
        for n in graph["nodes"]
        for f in (ontology["kinds"].get(n["kind"], {}).get("fields") or [])
        if f not in n
    ]
    assert missing == []


def test_a_file_a_script_rewrote_is_read_again(key):
    """An experiment's own script may rewrite its data. Until the lab reads it, nothing can use it."""
    r = add(key, "set.jsonl", [dict(prompt=f"Question {i}?", answer=str(i)) for i in range(4)])
    e = store.load(key)
    path = store.locate(e, next(x for x in e.resources if x.id == r.id))

    # A script of the experiment writes two more questions, the way a person would outside the lab.
    path.write_text("".join(json.dumps(dict(prompt=f"Question {i}?", answer=str(i))) + "\n" for i in range(6)), encoding="utf8", newline="\n")
    assert any("was changed outside the lab" in f["title"] for f in quality.report(key)["findings"])

    found = {x["id"]: x for x in workspace.reseal(key)}
    assert found[r.id]["state"] == "resealed" and (found[r.id]["was"], found[r.id]["now"]) == (4, 6)
    assert store.load(key).resources[-1].count == 6
    assert not any("was changed outside the lab" in f["title"] for f in quality.report(key)["findings"])
    assert workspace.reseal(key)[0]["state"] == "unchanged"  # reading it twice changes nothing


def test_a_rewritten_file_that_no_longer_fits_is_refused_and_the_old_record_kept(key):
    """A broken file must not quietly replace a good one, and must say what is wrong with it."""
    r = add(key, "set.jsonl", [dict(prompt=f"Question {i}?", answer=str(i)) for i in range(4)])
    e = store.load(key)
    path = store.locate(e, next(x for x in e.resources if x.id == r.id))
    path.write_text("this is not a question set at all\n", encoding="utf8", newline="\n")

    found = workspace.reseal(key, (r.id,))[0]
    assert found["state"] == "refused" and found["why"]
    kept = next(x for x in store.load(key).resources if x.id == r.id)
    assert kept.count == 4 and kept.sha256 == r.sha256  # the experiment keeps what it had


def test_files_can_be_grouped_into_collections_the_owner_names(key):
    """Twenty files of one kind are unreadable as twenty rows. A collection is the owner's own name
    for a group of them, invented when they name it and never required."""
    a = add(key, "first.jsonl", [dict(prompt="One?", answer="1")])
    b = add(key, "second.jsonl", [dict(prompt="Two?", answer="2")])
    assert store.load(key).resource(a.id).collection == ""   # nothing is grouped until it is said

    workspace.change(key, a.id, {"collection": "Reviewed answers"})
    workspace.change(key, b.id, {"collection": "Reviewed answers"})
    held = store.load(key)
    assert {r.collection for r in held.resources if r.id in (a.id, b.id)} == {"Reviewed answers"}

    workspace.change(key, b.id, {"collection": ""})           # and a file can leave one
    assert store.load(key).resource(b.id).collection == ""


def test_a_collection_is_listed_with_how_many_it_holds(key):
    a = add(key, "first.jsonl", [dict(prompt="One?", answer="1")])
    b = add(key, "second.jsonl", [dict(prompt="Two?", answer="2")])
    for rid in (a.id, b.id):
        workspace.change(key, rid, {"collection": "Source records"})
    from fastapi.testclient import TestClient

    from lab.api import app

    found = TestClient(app).get(f"/api/experiments/{key}").json()["collections"]
    assert found == [dict(name="Source records", files=2)]
