"""Pipelines, jobs, edits and exports, on a tiny randomly initialized Gemma 4."""

import copy
import json
import re
import sys
import time

import pytest
import torch
from fastapi.testclient import TestClient
from transformers import AutoModelForCausalLM, Gemma4TextConfig

from lab import (
    distill,
    export,
    gguf_convert,
    jobs,
    layers,
    llama,
    models,
    operations,
    optimizations,
    pipelines,
    store,
    surgery,
)
from lab.api import app
from lab.paths import ROOT

client = TestClient(app)
ANSWER = '{"criteria":{},"decision":"clarify","evidence":[]}'


def tiny(**changes):
    torch.manual_seed(0)
    settings = dict(
        vocab_size=128, hidden_size=32, intermediate_size=512, num_hidden_layers=6,
        num_attention_heads=2, num_key_value_heads=1, head_dim=16, sliding_window=16,
        layer_types=["sliding_attention", "full_attention"] * 3,
        hidden_size_per_layer_input=0, num_kv_shared_layers=0, pad_token_id=0,
    )  # fmt: skip
    config = Gemma4TextConfig(**{**settings, **changes})
    return AutoModelForCausalLM.from_config(config, dtype=torch.float32).eval()


def logits(model):
    with torch.no_grad():
        return model(torch.tensor([[2, 5, 9, 11]]), use_cache=False).logits


class Letters:
    """One token per character, and a 12B-style template that differs when generating."""

    joined = "ins"  # Read as one token, so "ineligible" and "insufficient" differ at once.

    def ids(self, text):
        return [ord(c) for c in text.replace(self.joined, "\x14")]

    def apply_chat_template(self, messages, add_generation_prompt=False, **kwargs):
        prompt = [2, *self.ids(messages[0]["content"]), 3]
        if add_generation_prompt:
            return [*prompt, 4, 5]
        return [*prompt, *self.ids(messages[1]["content"]), 6]


def test_mask_and_prune_silence_the_same_channels(tmp_path):
    masked, cut = tiny(), tiny()
    first, second = [], []
    operations.prune(masked, 0.5, ledger=first, mask=True)
    stats = operations.prune(cut, 0.5, ledger=second)
    assert first == second and len(second) == 6 and len(second[0]["removed"]) == 256
    assert masked.num_parameters() == stats["parameters_before"] > stats["parameters_after"]
    torch.testing.assert_close(logits(masked), logits(cut), atol=1e-4, rtol=1e-4)
    cut.save_pretrained(tmp_path)
    again = AutoModelForCausalLM.from_pretrained(tmp_path, use_kernels=False).eval()
    torch.testing.assert_close(logits(again), logits(cut))
    assert layers.describe(tmp_path)["config"]["intermediate_size"] == 256
    with pytest.raises(ValueError, match="Choose another share"):
        operations.prune(tiny(), 0.01)


def test_only_the_chosen_layers_are_silenced():
    masked, ledger = tiny(), []
    operations.prune(masked, 0.5, ledger=ledger, mask=True, only=[1, 4])
    assert [x["layer"] for x in ledger] == [1, 4]
    zeros = [float((x.mlp.down_proj.weight == 0).all(0).float().mean()) for x in masked.model.layers]
    assert zeros == [0, 0.5, 0, 0, 0.5, 0]
    with pytest.raises(ValueError, match="one feed-forward width"):
        operations.prune(tiny(), 0.5, only=[1, 4])


def test_layer_numbers():
    assert surgery.numbers("") is None and surgery.numbers("7-9, 3") == [3, 7, 8, 9]
    for bad in ("a", "9-7", "3;4", "-1"):
        with pytest.raises(ValueError):
            surgery.numbers(bad)
    with pytest.raises(ValueError, match="0 to 5"):
        surgery.numbers("6", 6)


def test_variants_of_published_files_load_again(monkeypatch, tmp_path):
    """Published files hold a multimodal layout. Every saved variant must still open."""
    import transformers
    from safetensors.torch import load_file, save_file

    class Words:
        def save_pretrained(self, folder):
            pass

    monkeypatch.setattr(models, "MODELS", tmp_path)
    monkeypatch.setattr(models, "resolve", lambda s: dict(id=s.model))
    monkeypatch.setattr(transformers.AutoTokenizer, "from_pretrained", lambda *a, **k: Words())
    source, home = tiny().to(torch.bfloat16), tmp_path / "source"
    source.save_pretrained(home)
    weights = load_file(home / "model.safetensors")
    weights = {k.replace("model.", "model.language_model.", 1): v for k, v in weights.items()}
    weights["model.vision_tower.x.weight"] = torch.zeros(1)
    save_file(weights, home / "model.safetensors", dict(format="pt"))
    config = json.loads((home / "config.json").read_text())
    (home / "config.json").write_text(json.dumps(dict(model_type="gemma4", text_config=config)))

    tokenizer, model = models.load(models.Selection(model="source"), cpu=True)
    torch.testing.assert_close(logits(model), logits(source), atol=0.02, rtol=0)
    operations.prune(model, 0.5)
    operations.save_checkpoint(model, tokenizer, tmp_path / "cut")
    again = models.load(models.Selection(model="cut"), cpu=True)[1]
    torch.testing.assert_close(logits(again), logits(model))


def test_layer_removal_survives_a_reload(tmp_path):
    model = tiny()
    blocks = list(model.model.layers)
    stats = operations.drop_layers(model, [1, 2])
    assert [blocks.index(x) for x in model.model.layers] == [0, 3, 4, 5]
    assert model.config.layer_types[1] == "full_attention"
    assert stats["parameters_after"] < stats["parameters_before"]
    model.save_pretrained(tmp_path)
    again = AutoModelForCausalLM.from_pretrained(tmp_path, use_kernels=False).eval()
    torch.testing.assert_close(logits(again), logits(model))
    shared = tiny(hidden_size_per_layer_input=8, vocab_size_per_layer_input=128)
    with pytest.raises(ValueError, match="supported for 12B"):
        operations.drop_layers(shared, [1])


def test_fused_norm_changes_nothing():
    model = tiny()
    before = logits(model)
    assert optimizations.apply(model, ["fused_norm"])["fused_norm"] > 6
    torch.testing.assert_close(logits(model), before, atol=1e-5, rtol=1e-5)
    with pytest.raises(ValueError):
        optimizations.check(["kv_q8"], "torch")


def test_decision_distillation_moves_the_student():
    records = [operations.Case(prompt="Q", answer=ANSWER)]
    choices = ["clarify", "eligible", "ineligible", "insufficient"]
    ids, tokens, right = distill.site(Letters(), "Q", ANSWER, "decision", choices)
    assert ids[:5] == [2, ord("Q"), 3, 4, 5]  # The generation form, not the finished one.
    assert ids[-1] == ord('"') and choices[right] == "clarify"
    with pytest.raises(ValueError, match="does not separate"):
        distill.site(Clash(), "Q", ANSWER, "decision", choices)
    target = [0.7, 0.1, 0.1, 0.1]
    model = tiny()

    def gap(m):
        with torch.no_grad():
            row = m(torch.tensor([ids]), use_cache=False).logits[0, -1]
        return float(distill.loss(row, tokens, target))

    before = gap(model)
    opts = operations.parser().parse_args(
        ["distill", "--epochs", "4", "--lr", "0.01", "--soft-weight", "4", "--targets", "all_linear"]
    )
    opts.choices = choices
    trained, stats = operations.fit(model, Letters(), records, opts, [target])
    assert gap(trained.eval()) < before and stats["losses"][-1] < stats["losses"][0]


class Clash(Letters):
    joined = "none"


@pytest.mark.parametrize("extra", [["--dora"], ["--rslora"], []])
def test_adapter_merge_matches(extra, tmp_path):
    from peft import PeftModel

    base = tiny()
    fresh = copy.deepcopy(base)
    records = [operations.Case(prompt=p, answer="ok") for p in "abcd"]
    opts = operations.parser().parse_args(
        ["lora", "--lr", "0.01", "--validation", "0.25", "--accumulate", "2", *extra]
    )
    trained, stats = operations.fit(base, Letters(), records, opts)
    assert stats["examples"] == 3 and len(stats["validation_losses"]) == 1
    trained.save_pretrained(tmp_path)
    loaded = PeftModel.from_pretrained(fresh, tmp_path).eval()
    adapted = logits(loaded)
    merged = loaded.merge_and_unload(safe_merge=True)
    torch.testing.assert_close(logits(merged), adapted, atol=1e-4, rtol=1e-4)


def test_window_message_names_the_fix():
    record = operations.Case(prompt="x" * 50, answer="ok")
    with pytest.raises(ValueError, match="Raise --window"):
        list(operations.examples(Letters(), [record], 10))


def test_converter_gets_the_global_head_size_back():
    config = dict(text_config=dict(model_type="gemma4_text", head_dim=256, per_layer_config={
        "05": dict(head_dim=512, num_key_value_heads=1)}))  # fmt: skip
    text = gguf_convert.restore(config)["text_config"]
    assert text["global_head_dim"] == 512 and text["num_global_key_value_heads"] == 1
    assert "global_head_dim" not in gguf_convert.restore(dict(model_type="llama"))


def test_converter_accepts_text_only_copies_of_the_12b():
    config = gguf_convert.restore(dict(architectures=["Gemma4UnifiedForCausalLM"]))
    assert config["architectures"] == ["Gemma4UnifiedForConditionalGeneration"]
    config = gguf_convert.restore(dict(architectures=["Gemma4ForCausalLM"]))
    assert config["architectures"] == ["Gemma4ForCausalLM"]


def test_gguf_prefers_one_gpu():
    old = dict(id="V1", total_mb=8192, free_mb=7000)
    new = dict(id="V0", total_mb=12288, free_mb=11000)
    assert llama.device_flags(3 * 2**30, [old, new]) == ["-dev", "V0"]
    assert llama.device_flags(15 * 2**30, [old, new]) == ["-fit", "off"]


def test_calibration_uses_one_gpu_and_leaves_the_rest_on_the_processor():
    old = dict(id="V1", total_mb=8192, free_mb=7000)
    new = dict(id="V0", total_mb=12288, free_mb=11000)
    dense = dict(num_hidden_layers=48)
    assert llama.partial_flags(24 * 2**30, dense, [old, new]) == [
        "-dev", "V0", "-ngl", "18", "-fit", "off"]  # fmt: skip
    small = dict(num_hidden_layers=35, hidden_size_per_layer_input=256,
                 vocab_size_per_layer_input=262144)  # fmt: skip
    assert "99" in llama.partial_flags(9 * 2**30, small, [old, new])
    assert llama.partial_flags(9 * 2**30, small, []) == ["-ngl", "0", "-fit", "off"]


def test_image_and_audio_parts_are_skipped_and_text_is_not():
    def skipped(name):
        return any(re.search(p, name) for p in models.SKIPPED)

    assert all(map(skipped, [
        "model.vision_tower.encoder.layers.0.w", "model.vision_embedder.patch_dense.bias",
        "model.audio_tower.output_proj.weight", "model.embed_vision.embedding_projection.weight",
    ]))  # fmt: skip
    assert not skipped("model.language_model.embed_tokens_per_layer.weight")


def test_pruning_ranks_by_measured_use_unless_told_otherwise():
    # Ranking the 12B by weight at 5% left a model that wrote only random text.
    parsed = operations.parser().parse_args(["prune", "--model", "e2b", "--out", "x"])
    assert parsed.importance == "activation"
    form = {f["name"]: f for f in pipelines.BY_ID["prune"]["fields"]}
    assert form["importance"]["default"] == "activation"


def test_failed_tools_are_named():
    with pytest.raises(ValueError, match="failed with code 3"):
        export.call([sys.executable, "-c", "raise SystemExit(3)"])


@pytest.fixture
def ready(monkeypatch):
    items = [dict(id=m, ready=True, adapters=["a1"] if m == "e2b" else [], can=["train", "prune"])
             for m in ("e2b", "e4b")]  # fmt: skip
    monkeypatch.setattr(pipelines, "registry", lambda: items)


def test_forms_become_fixed_commands(ready):
    form = dict(model="e2b", fraction=0.1, out="small", reason="--model=evil", mask=True)
    _, args = pipelines.command("prune", form, "EXP-000")
    assert args[:4] == [sys.executable, "-u", "-m", "lab.operations"]
    assert "--reason=--model=evil" in args and "--mask" in args
    parsed = operations.parser().parse_args(args[4:])
    assert parsed.model == "e2b" and parsed.reason == "--model=evil" and parsed.experiment == "EXP-000"
    for spec in pipelines.PIPELINES:
        assert {f["kind"] for f in spec["fields"]} <= {
            "text", "model", "adapter", "number", "choice", "flag", "data", "set",
            "techniques", "optimizations", "folder",
        }  # fmt: skip
        assert all(f["help"] for f in spec["fields"])
    with pytest.raises(ValueError, match="experiment first"):
        pipelines.command("prune", form)


@pytest.mark.parametrize(
    "name, values",
    [
        ("nope", {}),
        ("prune", dict(model="e2b", out="x")),
        ("prune", dict(model="e2b", out="../x", reason="r")),
        ("prune", dict(model="missing", out="x", reason="r")),
        ("prune", dict(model="e2b", out="x", reason="r", fraction=2)),
        ("prune", dict(model="e2b", out="x", reason="r", shell="rm")),
        ("merge", dict(model="e4b", adapter="a1", out="x")),
        ("drop-layers", dict(model="e2b", layers="1,2", out="x", reason="r")),
        ("benchmark", dict(model="e2b", set="demo", techniques=["bad"])),
    ],
)
def test_bad_forms_are_refused(ready, name, values):
    with pytest.raises(ValueError):
        pipelines.command(name, values, "EXP-000")


def wait(job, until, seconds=20):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        row = next(j for j in client.get("/api/jobs").json() if j["id"] == job)
        if row["status"] in until:
            return row
        time.sleep(0.05)
    raise AssertionError(row)


def test_jobs_queue_run_and_stop(monkeypatch):
    monkeypatch.setattr(jobs.runs.engine, "clear", lambda: None)
    script = "print('2/4 working', flush=True); import time; time.sleep(%s)"
    seconds = {"quick": 0, "slow": 60}
    monkeypatch.setattr(jobs, "command", lambda name, values, experiment=None, promised=None: (
        dict(id=name, name=name, module="operations"), [sys.executable, "-c", script % seconds[name]]))  # fmt: skip

    def start(*names):
        body = dict(jobs=[dict(pipeline=n) for n in names])
        return [j["id"] for j in client.post("/api/jobs", json=body).json()]

    done = wait(start("quick")[0], ["complete"])
    assert "working" in client.get(f"/api/jobs/{done['id']}/log").text
    slow, waiting, last = start("slow", "slow", "quick")
    wait(slow, ["running"])
    assert wait(waiting, ["queued"]) and jobs.runs.lock.locked()
    assert client.delete(f"/api/jobs/{waiting}").status_code == 200
    assert client.delete(f"/api/jobs/{slow}").status_code == 200
    assert wait(slow, ["stopped"])["exit_code"] != 0
    assert wait(waiting, ["stopped"]) and wait(last, ["complete"])
    end = time.monotonic() + 5
    while jobs.runs.lock.locked() and time.monotonic() < end:
        time.sleep(0.02)
    assert not jobs.runs.lock.locked()


def test_a_plan_hands_each_result_to_the_next_job(monkeypatch):
    """The second job uses a model that the first one will make. When a job fails, what needs it is skipped."""
    monkeypatch.setattr(jobs.runs.engine, "clear", lambda: None)
    model = dict(id="big", name="Big", ready=True, adapters=[], family="llama", layers=6, fixed=None, experiment=None,
                 can=["chat", "test", "switch", "train", "prune", "quantize", "convert", "remove_layers", "silence"])  # fmt: skip
    for module in (jobs, pipelines):
        monkeypatch.setattr(module, "registry", lambda: [model])
    from lab import workbench

    monkeypatch.setattr(workbench, "registry", lambda: [model])
    made = store.create(name="Plan").id
    cut = dict(pipeline="arrange", values=dict(model="big", design="0-3,5", out="cut", reason="smaller"))
    small = dict(pipeline="gguf", values=dict(model="cut", quant="Q4_K_M", out="cut-q4"))
    test = dict(pipeline="quantize", values=dict(model="big", precision="nf4", out="alone"))
    with pytest.raises(ValueError, match="not available"):
        jobs.planned([small], made)
    with pytest.raises(ValueError, match="cannot be used here"):
        jobs.planned([cut, small, dict(pipeline="prune", values=dict(model="cut-q4", out="x", reason="y"))], made)
    assert [after for *_, after in jobs.planned([cut, small, test], made)] == [[], [0], []]
    real = jobs.planned
    script = lambda code: [sys.executable, "-c", f"raise SystemExit({code})"]  # noqa: E731
    monkeypatch.setattr(jobs, "planned", lambda items, experiment: [
        (i, s, script(1 if n == 0 else 0), after) for n, (i, s, _, after) in enumerate(real(items, experiment))])  # fmt: skip
    first, second, third = (j["id"] for j in jobs.batch([cut, small, test], made))
    assert wait(first, ["failed"]) and "did not finish" in wait(second, ["skipped"])["error"]
    assert wait(third, ["complete"])


def test_other_websites_cannot_start_work():
    body, outside = dict(jobs=[dict(pipeline="quantize")]), {"origin": "https://outside.invalid"}
    assert client.post("/api/jobs", json=body, headers=outside).status_code == 403
    assert client.delete("/api/jobs/" + "a" * 32, headers=outside).status_code == 403
    ours = {"origin": "http://127.0.0.1:5173"}
    assert client.post("/api/jobs", json=dict(jobs=[dict(pipeline="nope")]), headers=ours).status_code == 422
    assert client.get("/api/jobs/..%2f..%2fpyproject/log").status_code == 404


def test_catalog_endpoint():
    found = client.get("/api/pipelines").json()
    assert {"qlora", "dora", "distill", "prune", "gguf", "onnx"} <= {p["id"] for p in found["pipelines"]}


def test_notes_and_lineage(monkeypatch, tmp_path):
    monkeypatch.setattr(models, "MODELS", tmp_path)
    for name, base in (("cut", "12b"), ("cut-q4", "cut")):
        (tmp_path / name).mkdir()
        (tmp_path / name / "experiment.json").write_text(json.dumps(dict(base=base, method="x")))
        (tmp_path / name / "config.json").write_text("{}")
    assert models.lineage("cut-q4") == ["cut-q4", "cut", "12b"]
    body = dict(tags=["keep"], note="Best so far")
    assert client.put("/api/models/cut/notes", json=body).status_code == 200
    item = next(m for m in models.registry() if m["id"] == "cut")
    assert item["tags"] == ["keep"] and item["parent"] == "12b"
    assert client.put("/api/models/cut/notes", json=dict(tags=["a b"])).status_code == 422
    assert client.put("/api/models/none/notes", json=body).status_code == 404


def test_viewer_finds_exported_graphs(monkeypatch, tmp_path):
    monkeypatch.setattr(models, "MODELS", tmp_path)
    (tmp_path / "e2b-graph").mkdir()
    (tmp_path / "e2b-graph/model.onnx").write_bytes(b"x")
    (tmp_path / "e2b-graph/experiment.json").write_text(json.dumps(dict(base="e2b", graph="Two layers")))
    found = client.get("/api/viewer?model=e2b").json()
    assert found == [dict(name="e2b-graph/model.onnx", bytes=1, graph=True, note="Two layers")]
    assert client.get("/api/viewer?model=e4b").json() == []
    body = dict(model="e2b", file="../../secrets.txt")
    assert client.post("/api/viewer", json=body).status_code == 422


def test_planned_work_points_to_a_real_document():
    for item in optimizations.OPTIMIZATIONS:
        if item.status == "planned":
            assert list(ROOT.glob(item.where + "*.md")), item.where
