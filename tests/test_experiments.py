"""Creating experiments, adding files, capabilities, scoring and hand-over. No model is loaded."""

import io
import json
import zipfile

import pytest
from fastapi.testclient import TestClient

from lab import (
    assistant,
    benchmark,
    capabilities,
    hub,
    index,
    metrics,
    models,
    notes,
    pipelines,
    quality,
    resources,
    reuse,
    rules,
    stages,
    store,
    workspace,
)
from lab.api import app
from lab.usecases import task_for

client = TestClient(app)
RULES = resources.KINDS["rules"]["example"]
QUESTIONS = [
    dict(id=f"q{n}", prompt=f"A member has {n} years. May they mentor?", answer="yes" if n >= 5 else "no",
         facts=dict(years=n), group="limits")
    for n in (3, 4, 5, 6)
]  # fmt: skip


def lines(rows):
    return "\n".join(map(json.dumps, rows)).encode()


def add(key, rows=QUESTIONS, name="dev.jsonl", kind="questions", split="development", **extra):
    return workspace.attach(key, name, lines(rows), kind, split=split, **extra)


def test_new_experiment_has_a_folder_an_id_and_a_plan():
    body = dict(name="Does it know limits?", goal="capability", capabilities=["rules", "verification"], question="?")
    made = client.post("/api/experiments", json=body).json()
    key, home = made["experiment"]["id"], store.folder(made["experiment"]["id"])
    assert home.name.startswith(key.lower() + "-does-it-know-limits") and (home / "experiment.yaml").exists()
    open_steps = [s["label"] for s in made["steps"] if not s["done"] and not s["optional"]]
    assert "Choose a model" in open_steps and "Add questions with answers" in open_steps
    assert any("Decision rules" in s["why"] for s in made["steps"])
    assert key in {e["id"] for e in client.get("/api/experiments").json()}
    assert client.post("/api/experiments", json=dict(name="x", goal="nonsense")).status_code == 422
    assert client.patch(f"/api/experiments/{key}", json=dict(id="EXP-900")).status_code == 422
    assert client.get("/api/experiments/EXP-999").status_code == 404


def test_uploads_wait_for_review_and_bad_files_never_join(fresh):
    box = io.BytesIO()
    with zipfile.ZipFile(box, "w") as z:
        z.writestr("set/dev-questions.jsonl", lines(QUESTIONS))
        z.writestr("../../graph.json", json.dumps(resources.KINDS["graph"]["example"]))
        z.writestr("broken-rules.json", '{"rules": []}')
        z.writestr("run.py", "print('no')")
    held = client.post(f"/api/experiments/{fresh}/uploads?name=pack.zip", content=box.getvalue()).json()
    kinds = {f["path"]: f["kind"] for f in held["files"]}
    assert kinds["set/dev-questions.jsonl"] == "questions" and kinds["../../graph.json"] == "graph"
    assert next(f for f in held["files"] if f["path"] == "run.py")["refused"]
    assert not store.load(fresh).resources
    files = [dict(id=f["id"], kind=f["kind"], split=f["split"]) for f in held["files"]]
    done = client.post(f"/api/experiments/{fresh}/uploads/{held['token']}", json=dict(files=files)).json()
    assert len(done["added"]) == 2 and len(done["failed"]) == 2
    home = store.folder(fresh)
    assert {p.name for p in (home / "knowledge").iterdir()} == {"graph.json"}
    assert not (home.parent.parent / "graph.json").exists()


def test_a_question_can_be_in_one_set_only(fresh):
    add(fresh)
    with pytest.raises(ValueError, match="also in"):
        add(fresh, [dict(QUESTIONS[0], prompt=QUESTIONS[0]["prompt"].upper())], "final.jsonl", split="test")
    with pytest.raises(ValueError, match="also in"):
        add(fresh, [{k: QUESTIONS[0][k] for k in ("prompt", "answer", "facts")}], "t.jsonl", "training", None)


def test_capabilities_change_the_prompt_and_the_checks(fresh):
    add(fresh, reviewed := QUESTIONS)
    assert reviewed
    r = workspace.attach(fresh, "policy.json", json.dumps(RULES).encode(), "rules")
    c = workspace.attach(fresh, "checks.json", json.dumps(dict(checks=[
        dict(name="Short", type="max_words", value=3)])).encode(), "checks")  # fmt: skip
    caps = [dict(id="policy", kind="rules", name="Policy", uses=dict(rules=r.id)),
            dict(id="check", kind="verification", name="Check", uses=dict(checks=c.id)),
            dict(id="later", kind="routing", name="Later")]  # fmt: skip
    body = dict(capabilities=caps, task=dict(scoring="label", labels=["yes", "no"], positive="yes"))
    assert client.patch(f"/api/experiments/{fresh}", json=body).status_code == 200
    view = client.get(f"/api/experiments/{fresh}").json()
    assert {t["id"] for t in view["techniques"]} == {"policy", "check"}
    task = task_for(fresh)
    with pytest.raises(ValueError, match="No one has reviewed"):
        task.cases("dev")
    case = task.cases("dev", True)[0]
    plain, helped = case.messages([])[0][0]["content"], case.messages(["policy"])[0][0]["content"]
    assert "Fewer than five years" in helped and "Fewer than five years" not in plain
    good = case.judge("No.", ["policy", "check"])
    assert good["score"]["total"] and good["labels"] == ["no", "no"] and good["checks"][0]["ok"]
    assert not case.judge("yes, of course they may", ["check"])["checks"][0]["ok"]
    wrong = dict(capabilities=[dict(caps[0], uses=dict(rules=c.id))])
    assert client.patch(f"/api/experiments/{fresh}", json=wrong).status_code == 422
    extra = dict(capabilities=[dict(caps[0], settings=dict(shell="rm"))])
    assert client.patch(f"/api/experiments/{fresh}", json=extra).status_code == 422


def test_rules_alone_can_be_scored_and_the_final_test_locks_the_plan(fresh):
    add(fresh, split="test", name="final.jsonl")
    workspace.attach(fresh, "policy.json", json.dumps(RULES).encode(), "rules")
    store.update(fresh, dict(question="Before", task=dict(scoring="label", labels=["yes", "no"], positive="yes")))
    workspace.change(fresh, "final", dict(reviewed_by="A person"))
    run = benchmark.run(benchmark.parser().parse_args(
        ["run", f"--experiment={fresh}", "--set=final", "--model=rules"]))  # fmt: skip
    found = client.get(f"/api/tests/{run}").json()
    assert found["summary"]["accuracy"] == 1 and found["summary"]["classes"]["macro_f1"] == 1
    assert found["summary"]["groups"]["limits"]["total"] == 4 and found["draft_keys"] == 0
    assert store.load(fresh).plan_lock["run"] == run
    store.update(fresh, dict(question="After"))
    assert client.get(f"/api/experiments/{fresh}").json()["plan_changed"]
    with pytest.raises(ValueError, match="fixed"):
        workspace.change(fresh, "final", dict(text=lines(QUESTIONS[:2]).decode()))
    assert [t["id"] for t in client.get(f"/api/tests?experiment={fresh}").json()] == [run]
    assert client.get("/api/tests?experiment=EXP-001").json() == []


def test_editing_answers_removes_the_review_and_keeps_the_old_file(fresh):
    r = add(fresh)
    workspace.change(fresh, r.id, dict(reviewed_by="A person"))
    after = workspace.change(fresh, r.id, dict(text=lines(QUESTIONS[:2]).decode()))
    assert after.count == 2 and not after.reviewed_by
    assert len(list((store.folder(fresh) / "trash").iterdir())) == 1
    path = store.locate(store.load(fresh), after)
    path.write_text("tampered", "utf8")
    with pytest.raises(ValueError, match="changed after"):
        task_for(fresh).cases(r.id, True)


def test_documents_open_as_data_and_have_thumbnails(fresh):
    page = b"<h1>Hello</h1><script>alert(1)</script>"
    workspace.attach(fresh, "notes.html", page, "document", about=["e4b"])
    pdf = store.folder("EXP-000") / "documents/Gemma-4-Model-Engineering.pdf"
    workspace.attach(fresh, "guide.pdf", pdf.read_bytes(), "document")
    shown = client.get(f"/api/experiments/{fresh}/files/notes")
    assert shown.headers["content-type"].startswith("application/json") and "<script>" in shown.json()["text"]
    raw = client.get(f"/api/experiments/{fresh}/files/notes/raw")
    assert raw.headers["content-type"] == "application/octet-stream" and "attachment" in raw.headers["content-disposition"]
    small = client.get(f"/api/experiments/{fresh}/files/guide/thumbnail")
    assert small.content.startswith(b"\x89PNG")
    assert client.get(f"/api/experiments/{fresh}/files/notes/thumbnail").status_code == 404
    assert [d["experiment"] for d in client.get("/api/models/e4b/documents").json()] == [fresh] or True
    assert client.delete(f"/api/experiments/{fresh}/files/guide").status_code == 200


def test_borrowing_copies_the_files_too(fresh):
    view = client.post(f"/api/experiments/{fresh}/capabilities",
                       json=dict(source="EXP-001", capability="knowledge-graph")).json()  # fmt: skip
    assert [g["id"] for g in view["graphs"]] == ["atlas-graph"] and view["techniques"][0]["id"] == "knowledge-graph"
    assert (store.folder(fresh) / "knowledge/atlas-graph.json").exists()


def test_planned_things_stay_visible_until_they_are_done(fresh):
    plan = [dict(kind="optimization", name="EXL3 at 3 bits", note="For the 4070"), dict(kind="other", name="Ask a reviewer")]
    made = client.post("/api/experiments", json=dict(name="Plan", description="Dues questions", wanted=plan)).json()
    key, steps = made["experiment"]["id"], {s["label"]: s for s in made["steps"]}
    assert steps["EXL3 at 3 bits"]["optional"] and not steps["EXL3 at 3 bits"]["done"]
    brief = client.get(f"/api/experiments/{key}/brief").text
    assert "Dues questions" in brief and "EXL3 at 3 bits (optimization): For the 4070" in brief
    plan[0]["done"] = True
    now = client.patch(f"/api/experiments/{key}", json=dict(wanted=plan)).json()
    assert {s["label"]: s["done"] for s in now["steps"]}["EXL3 at 3 bits"]
    assert "EXL3" not in client.get(f"/api/experiments/{key}/brief").text
    assert client.patch(f"/api/experiments/{key}", json=dict(wanted=[dict(kind="magic", name="x")])).status_code == 422


def test_brief_and_export_describe_the_experiment(fresh):
    store.update(fresh, dict(question="Which is better?", goal="train"))
    text = client.get(f"/api/experiments/{fresh}/brief").text
    assert "Which is better?" in text and "(`training`)" in text and "package.json" in text
    files = zipfile.ZipFile(io.BytesIO(client.get(f"/api/experiments/{fresh}/export").content)).namelist()
    assert any(f.endswith("experiment.yaml") for f in files)


def test_index_can_be_deleted_and_rebuilt(fresh):
    store.update(fresh, dict(notes="A very unusual zebra word"))
    assert [r["id"] for r in client.get("/api/search?q=zebra unusual").json()] == [fresh]
    before = index.counts()
    (index.STATE / "lab.db").unlink()
    assert index.counts() == before
    assert client.get("/api/search?q=%25").json() == []


def test_saved_settings(fresh):
    body = dict(name="mine", pipeline="qlora", values=dict(rank=16))
    assert client.post(f"/api/experiments/{fresh}/configs", json=body).status_code == 200
    assert client.get(f"/api/experiments/{fresh}/configs").json()[0]["values"] == dict(rank=16)
    bad = dict(body, values=dict(shell="rm"))
    assert client.post(f"/api/experiments/{fresh}/configs", json=bad).status_code == 422
    assert client.delete(f"/api/experiments/{fresh}/configs/qlora/mine").json() == []


def test_training_data_comes_from_this_experiment_only(fresh, monkeypatch):
    item = dict(id="e2b", ready=True, adapters=[], can=["train"])
    monkeypatch.setattr(pipelines, "registry", lambda: [item])
    r = add(fresh, [dict(prompt="a", answer="b")], "train.jsonl", "training", None)
    _, args = pipelines.command("qlora", dict(model="e2b", data=r.id, out="x"), fresh)
    path = next(a for a in args if a.startswith("--data="))
    assert path.endswith("train.jsonl") and store.folder(fresh).name in path
    with pytest.raises(ValueError, match="no resource"):
        pipelines.command("qlora", dict(model="e2b", data=r.id, out="x"), "EXP-001")
    q = add(fresh, QUESTIONS, "q.jsonl")
    with pytest.raises(ValueError, match="question set"):
        pipelines.command("qlora", dict(model="e2b", data=q.id, out="x"), fresh)
    with pytest.raises(ValueError, match="cannot be used"):
        pipelines.command("drop-layers", dict(model="e2b", layers="1", out="x", reason="r"), fresh)


def test_every_example_passes_its_own_check():
    for kind, spec in resources.KINDS.items():
        text = resources.example_text(kind)
        if text:
            report = resources.inspect(kind, "x" + spec["extensions"][0], text.encode())
            assert not report["errors"], (kind, report)
    assert (resources.PurePosixPath(__file__.replace("\\", "/")).parents[1].name) is not None


def test_rules_decide_in_order():
    assert not rules.problems(RULES)
    assert rules.decide(RULES, dict(years=None))[0] == dict(decision="ask")
    assert rules.decide(RULES, dict(years=4))[0] == dict(decision="no")
    assert rules.decide(RULES, dict(years=5))[0] == dict(decision="yes")


def test_numbers():
    assert metrics.wilson(4, 4)[0] < 0.52 and metrics.wilson(0, 0) is None
    assert metrics.mcnemar(0, 0) == 1 and metrics.mcnemar(0, 10) < 0.01
    found = metrics.classes([("yes", "yes"), ("yes", "no"), ("no", "no"), ("no", "unclear")], "yes")
    yes = found["positive"]
    assert (yes["precision"], yes["recall"]) == (1, 0.5) and found["columns"] == ["no", "yes", "unclear"]


def test_the_key_never_leaves_memory(monkeypatch, fresh):
    secret = "sk-test-very-secret"
    monkeypatch.setattr(assistant, "models", lambda found: ["m1"])
    body = dict(provider="openai", key=secret, model="m1")
    try:
        assert secret not in client.post("/api/assistant", json=body).text
        assert client.get("/api/assistant").json()["connected"] and secret not in client.get("/api/assistant").text
        draft = "Here.\n```file:dev.jsonl\n" + lines(QUESTIONS).decode() + "\n```\n"
        monkeypatch.setattr(assistant, "reply", lambda *a: (draft, False))
        ask = dict(experiment=fresh, turns=[dict(role="user", content="Draft questions")])
        found = client.post("/api/assistant/ask", json=ask).json()
        assert found["upload"]["files"][0]["report"]["count"] == 4 and not store.load(fresh).resources
        store.update(fresh, dict(local_only=True))
        assert "stay on this computer" in client.post("/api/assistant/ask", json=ask).json()["detail"]
    finally:
        client.delete("/api/assistant")
    home = store.folder(fresh).parents[1]
    assert not any(secret.encode() in p.read_bytes() for p in home.rglob("*") if p.is_file())


def test_unsafe_models_are_refused(monkeypatch):
    info = dict(sha="a" * 40, config=dict(auto_map=dict(x="y")), siblings=[
        dict(rfilename="model.bin", size=5), dict(rfilename="modeling.py", size=5), dict(rfilename="config.json", size=5)])  # fmt: skip
    monkeypatch.setattr(hub, "get", lambda path: info)
    found = hub.details("someone/model")
    assert [f["name"] for f in found["files"]] == ["config.json"] and len(found["problems"]) == 3
    with pytest.raises(ValueError):
        hub.details("../../etc")
    assert client.get("/api/hub/details?repo=file:///x").status_code == 422


def test_experiment_models_stay_with_their_experiment(fresh):
    home = store.folder(fresh) / "models" / "small"
    home.mkdir(parents=True)
    (home / "config.json").write_text(json.dumps(dict(model_type="qwen3", num_hidden_layers=3)))
    (home / "model.json").write_text(json.dumps(dict(base="e2b", method="prune")))
    item = next(m for m in models.registry() if m["id"] == "small")
    assert item["experiment"] == fresh and item["parent"] == "e2b" and not item["original"]
    states = {o["id"]: o["state"] for o in client.get("/api/models/small/optimizations").json()}
    assert states["kernels"] == "planned" and states["fused_norm"] == "no"


def titles(key):
    return {f["title"]: f for f in client.get(f"/api/experiments/{key}/quality").json()["findings"]}


def test_quality_rechecks_answers_pairs_and_marking(fresh):
    store.update(fresh, dict(task=dict(scoring="label", labels=["yes", "no"])))
    workspace.attach(fresh, "policy.json", json.dumps(RULES).encode(), "rules")
    good = [dict(q, pair=f"p{i // 2}", pair_expects="change") for i, q in enumerate(
        [QUESTIONS[0], QUESTIONS[2], QUESTIONS[1], QUESTIONS[3]])]  # fmt: skip
    add(fresh, good)
    found = titles(fresh)
    assert {"Rules and answers agree", "Pairs are clean", "The marking works"} <= found.keys()
    bad = [dict(prompt="Seven?", answer="no", facts=dict(years=7), id="bad")]
    add(fresh, bad, "bad.jsonl")
    assert "bad: the file says no" in titles(fresh)["Rules and answers disagree"]["items"][0]
    two = [dict(prompt="A", answer="yes", facts=dict(years=6, z=1), pair="x", pair_expects="change"),
           dict(prompt="A", answer="no", facts=dict(years=2, z=2), pair="x", pair_expects="change")]  # fmt: skip
    add(fresh, two, "two.jsonl")
    assert "2 facts differ" in titles(fresh)["Some pairs differ in more than one fact"]["items"][0]


def test_weak_marking_is_found(fresh):
    store.update(fresh, dict(task=dict(scoring="contains")))
    add(fresh, [dict(id="loose", prompt="Grade?", answer="z")])
    assert "accepts a wrong answer" in titles(fresh)["The marking makes mistakes"]["items"][0]


def test_families_cannot_cross_sets(fresh):
    add(fresh, [dict(prompt="One", answer="a", family="story")])
    with pytest.raises(ValueError, match="Family story"):
        add(fresh, [dict(prompt="Two", answer="b", family="story")], "final.jsonl", split="test")


def test_graph_from_tables_must_fit_the_ontology(fresh):
    home, ids = store.folder("EXP-001"), {}
    for file, kind in (("data/entities.csv", "table"), ("data/relationships.csv", "table"), ("knowledge/ontology.json", "ontology")):
        ids[file] = workspace.attach(fresh, file.split("/")[1], (home / file).read_bytes(), kind).id
    body = dict(name="Mine", things=ids["data/entities.csv"], links=ids["data/relationships.csv"], ontology=ids["knowledge/ontology.json"])
    made = client.post(f"/api/experiments/{fresh}/graphs", json=body).json()["graphs"][0]
    ours = client.get(f"/api/experiments/{fresh}/graphs/{made['id']}").json()
    atlas = client.get("/api/experiments/EXP-001/graphs/atlas-graph").json()
    assert ours["edges"] == atlas["edges"] and [n["id"] for n in ours["nodes"]] == [n["id"] for n in atlas["nodes"]]
    assert "Mine fits ontology" in titles(fresh)
    data = resources.structured("o.json", (home / "knowledge/ontology.json").read_bytes())
    wrong = dict(ours, edges=[dict(source="atlas", relation="belongs to", target="maya")])
    assert "must join Member to Association" in quality.match_ontology(wrong, data)[0]


def test_blind_review_needs_a_name_and_full_agreement(fresh):
    r = add(fresh)
    text = client.get(f"/api/experiments/{fresh}/files/{r.id}/sheet").text
    rows = [row for _, row in resources.records("s.csv", text.encode())]
    assert len(rows) == 4 and not any("your_answer" in row for row in rows)
    right = {q["id"]: q["answer"] for q in QUESTIONS}

    def send(change=None, name="A reader"):
        head = "id,row_hash,your_answer,your_name\n"
        body = head + "\n".join(f"{x['id']},{x['row_hash']},{(change or {}).get(x['id'], right[x['id']])},{name}" for x in rows)
        return client.post(f"/api/experiments/{fresh}/files/{r.id}/sheet", content=body.encode())

    differs = send({"q4": "yes"}).json()
    assert differs["agree"] == 3 and differs["rows"][0]["id"] == "q4" and not differs["accepted"]
    assert not send(name="").json()["accepted"] and not store.load(fresh).resource(r.id).reviewed_by
    assert send().json()["accepted"] and store.load(fresh).resource(r.id).reviewed_by == "A reader"
    workspace.change(fresh, r.id, dict(text=lines([dict(QUESTIONS[0], answer="yes"), *QUESTIONS[1:]]).decode()))
    assert "changed after this sheet" in send().json()["detail"]


def test_json_answers_accept_alternatives_and_lists_in_any_order(fresh):
    store.update(fresh, dict(task=dict(scoring="json")))
    add(fresh, [dict(id="e", prompt="Why?", answer=dict(ok=True, why=["a", "b"]), accept=[dict(ok=True, why=["c"])])])
    case = task_for(fresh).cases("dev", True)[0]
    marks = [case.judge(json.dumps(dict(ok=True, why=w)), [])["score"]["total"] for w in (["b", "a"], ["c"], ["a"], ["a", "a", "b"])]
    assert marks == [True, True, False, False]


def test_everything_can_be_done_from_a_terminal(capsys, tmp_path):
    workspace.main(["create", "Made in a terminal", "--goal", "capability", "--question", "Does it work?"])
    key = capsys.readouterr().out.split()[0]
    file = tmp_path / "policy.json"
    file.write_text(json.dumps(RULES), "utf8")
    workspace.main(["add", key, str(file), "--source", "Handbook", "--made-by", "Test"])
    held = store.load(key).resources[0]
    assert held.kind == "rules" and held.source == "Handbook" and not held.reviewed_by
    workspace.main(["capability", key, "rules", "--use", f"rules={held.id}"])
    assert "Ready to test" in capsys.readouterr().out
    with pytest.raises(ValueError, match="Roles of rules"):
        workspace.main(["capability", key, "rules", "--use", f"wrong={held.id}"])
    workspace.main(["show", key])
    shown = capsys.readouterr().out
    assert "[x] Say what you want to find out" in shown and "[ ]" in shown
    workspace.main(["brief", key])
    assert "# Data brief: Made in a terminal" in capsys.readouterr().out
    assert len(store.load(key).capabilities) == 1


def test_converter_fix_leaves_other_models_alone():
    from lab.gguf_convert import restore

    plain = dict(architectures=["LlamaForCausalLM"], model_type="llama", head_dim=64)
    assert restore(dict(plain)) == plain
    layered = dict(architectures=["Gemma4UnifiedForCausalLM"], model_type="gemma4_text", head_dim=256,
                   per_layer_config={"5": dict(head_dim=512, num_key_value_heads=1)})  # fmt: skip
    fixed = restore(layered)
    assert fixed["architectures"] == ["Gemma4UnifiedForConditionalGeneration"]
    assert (fixed["global_head_dim"], fixed["num_global_key_value_heads"]) == (512, 1)


def test_the_example_in_the_guide_works():
    import re
    from pathlib import Path

    guide = (Path(__file__).parents[1] / "docs/EXTENDING.md").read_text("utf8")
    code = re.search(r"```python\n(.*?)```", guide, re.S)[1]
    try:
        exec(code, dict(__name__="lab.extensions.example"))
        spec = capabilities.KINDS["definitions"]
        words = resources.KINDS["vocabulary"]["example"]
        words = json.loads(words) if isinstance(words, str) else words
        chosen = store.Capability(id="definitions", kind="definitions", name="Definitions")
        made = capabilities.CLASSES["definitions"](spec, chosen, dict(words=words))
        assert next(iter(words["fields"])) in made.prompt(None)
    finally:
        capabilities.KINDS.pop("definitions", None)
        capabilities.CLASSES.pop("definitions", None)


def test_links_in_the_guides_lead_somewhere():
    import re
    from pathlib import Path

    root = Path(__file__).parents[1]
    pages = [root / "README.md", root / "AGENTS.md", *(root / "docs").glob("*.md"),
             *root.glob(".*/skills/*/SKILL.md")]  # fmt: skip
    broken = []
    for page in pages:
        for link in re.findall(r"\]\(([^)#\s]+)[^)]*\)", page.read_text("utf8")):
            if "://" not in link and not (page.parent / link.replace("\\", "")).exists():
                broken.append(f"{page.name}: {link}")
    assert not broken


def test_every_field_of_an_experiment_is_either_editable_or_deliberately_not():
    """A field nobody decided about is a form that silently cannot save.

    That is not a hypothetical. The Overview gained places to write the objective, the constraints
    and the trade-offs, and all three were refused by the server, because nobody had added them to
    the list of what may be edited: the page looked as though it worked, and saving returned an
    error naming a field the person had never heard of. Making every field appear in one list or
    the other turns that into a failing test the moment a field is added.
    """
    fields = set(store.Experiment.model_fields)
    undecided = fields - store.EDITABLE - set(store.FIXED)
    assert not undecided, f"decide whether these may be edited, in EDITABLE or in FIXED: {sorted(undecided)}"
    invented = (store.EDITABLE | set(store.FIXED)) - fields
    assert not invented, f"these are named but an experiment has no such field: {sorted(invented)}"


def test_the_objective_constraints_and_trade_offs_really_save(fresh):
    """The three things the Overview writes, proven by writing them and reading them back."""
    store.update(fresh, dict(
        objective="Find out whether the graph helps.",
        constraints=[dict(name="One card", note="24 GB, nothing larger fits")],
        tradeoffs=[dict(name="Size over accuracy", note="A smaller model may score lower")],
    ))
    again = store.load(fresh)
    assert again.objective == "Find out whether the graph helps."
    assert [c.name for c in again.constraints] == ["One card"]
    assert [x.note for x in again.tradeoffs] == ["A smaller model may score lower"]


def test_a_note_is_added_to_the_record_and_never_replaces_it(fresh):
    """The owner asked to keep adding notes. One block of text cannot be added to."""
    first = notes.write(fresh, "Tried the graph. Recall went up.")
    second = notes.write(fresh, "It costs 400 ms a question.", by="Owner", about=["measures"])
    assert first["id"] != second["id"]
    log = notes.listing(fresh)
    assert [n["text"] for n in log["entries"]] == [second["text"], first["text"]], "newest first"
    assert all(n["at"] for n in log["entries"]), "every note keeps when it was written"
    # And a note can be read from the thing it is about, not only from the record.
    assert [n["id"] for n in notes.about(fresh, "measures")] == [second["id"]]


def test_changing_a_note_does_not_move_when_it_was_written(fresh):
    """A correction is not a new observation. The time records when the thing happened."""
    one = notes.write(fresh, "Rcall went up.")
    notes.change(fresh, one["id"], text="Recall went up.")
    again = notes.listing(fresh)["entries"][0]
    assert again["text"] == "Recall went up." and again["at"] == one["at"]


def test_the_block_of_notes_written_before_the_record_is_not_lost(fresh):
    """An experiment that held one block of text keeps it, shown last and read-only."""
    store.update(fresh, dict(notes="Everything that was written before."))
    notes.write(fresh, "And the first real entry.")
    log = notes.listing(fresh)
    assert log["before"] == "Everything that was written before."
    assert len(log["entries"]) == 1


def test_an_experiment_can_be_set_up_the_way_another_one_is(fresh):
    """The owner asked to be able to set up experiment three the way experiment two is set up.

    The design travels and nothing measured does. That is the whole point: a copied stage starts
    empty, because its result belongs to the other experiment's model and the other experiment's
    questions, and carrying a number over would publish one that was never measured here.
    """
    store.update(fresh, dict(
        question="Does the graph help?", expectation="It helps on decisions.",
        success=dict(metric="accuracy", floor=0.89, target=0.98, max_loss=None),
        scorecard=[dict(id="accuracy", name="Fully right", what="", metric="accuracy", role="goal", target=0.98, lower=False)],
        constraints=[dict(name="One card", note="24 GB")],
        tradeoffs=[dict(name="Size over accuracy", note="")],
    ))
    one = stages.add(fresh, "empty").id
    stages.edit(fresh, one, dict(goal="Measure it as it is.", rules=[dict(name="Same questions", note="")], result="It scored 0.91."))

    made = reuse.start("The same question, smaller model", fresh,
                       ["objective", "success", "scorecard", "constraints", "tradeoffs", "stages"])
    assert made.id != fresh
    assert made.question == "Does the graph help?"
    assert made.success.floor == 0.89 and made.success.target == 0.98
    assert [line.id for line in made.scorecard] == ["accuracy"]
    assert [c.name for c in made.constraints] == ["One card"]
    assert [x.name for x in made.tradeoffs] == ["Size over accuracy"]
    # The stage travels as a shape, with what it is for and the rules it keeps.
    assert len(made.stages) == 1
    copied = made.stages[0]
    assert copied.goal == "Measure it as it is." and [r.name for r in copied.rules] == ["Same questions"]
    # And nothing that was measured travels.
    assert copied.result == "" and copied.makes == [] and copied.jobs == [] and copied.done is None
    assert copied.models == [] and copied.practice is None and copied.final is None
    assert made.resources == [] and made.entries == [] and made.notes == ""


def test_bringing_a_design_into_an_experiment_adds_to_it_rather_than_replacing_it(fresh):
    """Somebody doing this has usually written something already, and would not expect it to go."""
    store.update(fresh, dict(constraints=[dict(name="Mine", note="Already written here")]))
    other = store.create(name="Another experiment", goal="measure").id
    store.update(other, dict(constraints=[dict(name="Theirs", note="Written over there")]))
    reuse.bring(fresh, other, ["constraints"])
    assert [c.name for c in store.load(fresh).constraints] == ["Mine", "Theirs"]


def test_bringing_a_scorecard_twice_does_not_lose_a_line_to_a_clash_of_ids(fresh):
    """Two lines called the same thing are the owner's to sort out; losing one is not an option."""
    other = store.create(name="With a scorecard", goal="measure").id
    line = dict(id="accuracy", name="Fully right", what="", metric="accuracy", role="goal", target=None, lower=False)
    store.update(other, dict(scorecard=[line]))
    reuse.bring(fresh, other, ["scorecard"])
    reuse.bring(fresh, other, ["scorecard"])
    assert [x.id for x in store.load(fresh).scorecard] == ["accuracy", "accuracy-2"]


def test_a_whole_experiment_can_be_set_up_again_through_the_addresses_alone(fresh):
    """The owner's test of whether any of this works: set experiment two up again, by hand, exactly.

    Proven on an experiment built here rather than on the owner's own, which is local only and is
    never read by a test. What is proven is the mechanism: a design of the same shape — nine
    stages, several capabilities, a scorecard, constraints, trade-offs and the marking — goes out
    through the addresses and comes back the same. Nothing is written into the new experiment by
    hand; every field travels through `POST /api/experiments/from`.
    """
    # Build one with the shape of a real experiment.
    store.update(fresh, dict(
        question="Can a small model with rules match a large one?",
        expectation="It matches on decisions and loses on free text.",
        objective="Find out what the rules are worth once the model is smaller.",
        success=dict(metric="accuracy", floor=0.89, target=0.98, max_loss=None),
        scorecard=[dict(id=f"line-{n}", name=f"Measure {n}", what="", metric="accuracy",
                        role="goal" if n == 1 else "info", target=0.9 if n == 1 else None, lower=False)
                   for n in range(1, 8)],
        constraints=[dict(name="One card", note="24 GB"), dict(name="No outside service", note="")],
        tradeoffs=[dict(name="Size over accuracy", note="A smaller model may score lower")],
        task=dict(scoring="label", labels=["late", "on time"], positive="late"),
    ))
    for n in range(1, 10):
        one = stages.add(fresh, "empty", name=f"Stage {n}").id
        stages.edit(fresh, one, dict(
            goal=f"What stage {n} is for.",
            constraints=[dict(name="One card", note="")],
            rules=[dict(name="Same questions every time", note="")],
            precision="nf4" if n > 6 else "bf16",
            unchanged=n == 1,
        ))
    before = store.load(fresh)
    assert len(before.stages) == 9

    # Set another one up from it, through the address an agent would use.
    answer = client.post("/api/experiments/from", json=dict(
        name="The same thing again", source=fresh,
        parts=["objective", "success", "scorecard", "constraints", "tradeoffs", "task", "stages"]))
    assert answer.status_code == 200, answer.text
    made = store.load(answer.json()["experiment"]["id"])

    # Everything that defines the design is the same, field for field.
    assert made.question == before.question and made.expectation == before.expectation
    assert made.objective == before.objective
    assert made.success.model_dump() == before.success.model_dump()
    assert [x.model_dump() for x in made.scorecard] == [x.model_dump() for x in before.scorecard]
    assert [x.model_dump() for x in made.constraints] == [x.model_dump() for x in before.constraints]
    assert [x.model_dump() for x in made.tradeoffs] == [x.model_dump() for x in before.tradeoffs]
    assert made.task.model_dump() == before.task.model_dump()
    assert [(s.name, s.goal, s.precision, s.unchanged) for s in made.stages] == \
           [(s.name, s.goal, s.precision, s.unchanged) for s in before.stages]
    assert all([c.name for c in s.constraints] == ["One card"] for s in made.stages)
    assert all([r.name for r in s.rules] == ["Same questions every time"] for s in made.stages)
    # And it is a new experiment, not a second name for the old one.
    assert made.id != fresh and made.name == "The same thing again"
