"""Formats: the list, the refusals, the rules after quantizing and the hand-over folders.

No network, no GPU and none of the extra tools. The real tools are tried by hand, see docs/FORMATS.md.
"""

import json
import re
import shutil
import subprocess

import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("transformers")

from safetensors.torch import load_file, save_file  # noqa: E402

from lab import formats  # noqa: E402
from lab.formats import checks, runner  # noqa: E402
from lab.formats.catalog import BY_ID, FORMATS, RESULTS, TOOLS  # noqa: E402

TEMPLATE = "{% for m in messages %}{{ m['role'] }}: {{ m['content'] }}\n{% endfor %}"


@pytest.fixture(scope="module")
def original(tmp_path_factory):
    """A tiny random Llama with a real tokenizer of its own."""
    from tokenizers import Tokenizer, models, pre_tokenizers, trainers
    from transformers import LlamaConfig, LlamaForCausalLM, PreTrainedTokenizerFast

    from lab.surgery import PROBES

    folder = tmp_path_factory.mktemp("formats") / "tiny"
    raw = Tokenizer(models.BPE(unk_token="<unk>"))
    raw.pre_tokenizer = pre_tokenizers.ByteLevel()
    raw.train_from_iterator(PROBES, trainers.BpeTrainer(vocab_size=300, special_tokens=["<unk>", "<s>", "</s>"]))
    tokenizer = PreTrainedTokenizerFast(tokenizer_object=raw, bos_token="<s>", eos_token="</s>", unk_token="<unk>")
    tokenizer.chat_template = TEMPLATE
    torch.manual_seed(1)
    config = LlamaConfig(vocab_size=len(tokenizer), hidden_size=64, intermediate_size=128, num_hidden_layers=2,
                         num_attention_heads=4, num_key_value_heads=2, tie_word_embeddings=False)  # fmt: skip
    LlamaForCausalLM(config).to(torch.bfloat16).save_pretrained(folder)
    tokenizer.save_pretrained(folder)
    return folder


def shrink(original, dest, change=None):
    """A copy whose layers are stored in 8 bits, the way torchao names them."""
    shutil.copytree(original, dest)
    weights, out = load_file(original / "model.safetensors"), {}
    for name, value in weights.items():
        if ".layers." in name and value.ndim == 2:
            scale = value.float().abs().amax(1, keepdim=True) / 127
            out[name.replace(".weight", "._weight_qdata")] = (value.float() / scale).round().to(torch.int8)
            out[name.replace(".weight", "._weight_scale")] = scale
        else:
            out[name] = value
    if change:
        change(out)
    save_file(out, dest / "model.safetensors")
    return dest


def by_id(rows):
    return {r["id"]: r for r in rows}


def quick(original, made):
    return by_id(checks.verify(original, made, "torchao", "int8", deep=False))


def test_catalog_is_complete():
    names = {f["id"] for f in FORMATS}
    assert {"gguf", "bitsandbytes", "gptq", "awq", "compressed-tensors", "modelopt", "exl2", "exl3", "torchao", "hqq",
            "aqlm", "spqr", "autoround", "onnx", "openvino", "mlx", "coreml", "litert", "qnn", "rkllm",
            "hailo"} == names  # fmt: skip
    for f in FORMATS:
        assert f["sources"] and all(url.startswith("https://") for _, url in f["sources"]), f["id"]
        assert f["where"] in ("lab", "own", "elsewhere")
        ids = [v["id"] for v in f["variations"]]
        assert ids and len(ids) == len(set(ids))
        assert all(re.fullmatch(r"[A-Za-z0-9_-]+", i) for i in ids)
        if f["where"] == "own":
            assert f["tool"] in TOOLS
        if f["where"] != "elsewhere":
            assert f["action"] == "gguf" or f["action"] in runner.MAKERS
            assert f["reader"] == "gguf" or f["reader"] in runner.READERS
        else:
            assert not f["tested"], "Nothing that needs another machine was tested here"


def test_listing_says_state_and_family(original):
    rows = by_id(formats.listing(original))
    assert rows["rkllm"]["state"] == "elsewhere" and "Linux" in rows["rkllm"]["why"]
    assert rows["gptq"]["state"] in ("installable", "elsewhere")
    assert rows["gptq"]["family"]["supported"] is True
    assert rows["mlx"]["family"] == dict(model_type="llama", supported=None, note="Not checked")
    json.dumps(list(rows.values()))


def test_gemma_with_a_lookup_table_is_refused_by_exl3(tmp_path):
    table = dict(model_type="gemma4", text_config=dict(model_type="gemma4_text", hidden_size_per_layer_input=256))
    (tmp_path / "config.json").write_text(json.dumps(table))
    entry = formats.find("exl3")
    assert formats.family(entry, tmp_path)["supported"] is False
    table["text_config"].pop("hidden_size_per_layer_input")
    (tmp_path / "config.json").write_text(json.dumps(table))
    assert formats.family(entry, tmp_path)["supported"] is True


@pytest.fixture
def ready(monkeypatch):
    """Pretend that every tool is installed. The tool itself is replaced by the test."""
    monkeypatch.setattr(formats, "state", lambda entry, cards=None: ("ready", ""))
    monkeypatch.setattr(formats, "device_for", lambda *a: "cpu")

    def use(work):
        monkeypatch.setattr(formats, "run", lambda tool, job, log=None: work(job) or {})

    return use


def test_make_refuses_with_a_reason(original, tmp_path, ready):
    def refuse(words, *args, **kw):
        with pytest.raises(ValueError, match=words):
            formats.make(*args, **kw)

    refuse("Unknown format", "nope", original, tmp_path / "a", "w4")
    refuse("no variation", "gptq", original, tmp_path / "a", "w5")
    refuse("needs calibration", "gptq", original, tmp_path / "a", "w4")
    refuse("Unknown options", "gptq", original, tmp_path / "a", "rtn4", options=dict(speed=1))
    refuse("already exists", "torchao", original, original, "int8")
    refuse("inside the original", "torchao", original, original / "new", "int8")
    twice = tmp_path / "twice"
    shutil.copytree(original, twice)
    config = json.loads((twice / "config.json").read_text())
    (twice / "config.json").write_text(json.dumps(dict(config, quantization_config={})))
    refuse("already quantized", "torchao", twice, tmp_path / "a", "int8")


def test_make_refuses_a_missing_tool_and_other_machines(original, tmp_path):
    with pytest.raises(ValueError, match="cannot be made here"):
        formats.make("rkllm", original, tmp_path / "a", "w8a8")
    if formats.state(formats.find("gptq"))[0] == "installable":
        with pytest.raises(ValueError, match="--format gptq"):
            formats.make("gptq", original, tmp_path / "a", "rtn4")


def test_make_saves_a_copy_and_leaves_the_original(original, tmp_path, ready):
    ready(lambda job: shrink(original, type(original)(job["dest"])))
    before = formats.snapshot(original)
    out = formats.make("torchao", original, tmp_path / "made", "int8", info=dict(experiment="EXP-000"))
    card = json.loads((tmp_path / "made" / "model.json").read_text())
    assert card["format"] == "torchao" and card["variation"] == "int8" and card["experiment"] == "EXP-000"
    assert out["folder"] == str(tmp_path / "made") and formats.snapshot(original) == before
    assert not [p for p in tmp_path.iterdir() if p.name.startswith(".")]
    rows = checks.verify(original, tmp_path / "made", deep=False)
    assert checks.summary(rows) == "passed", rows


def test_make_throws_away_a_failed_or_harmful_run(original, tmp_path, ready):
    copy = tmp_path / "models" / "tiny"
    shutil.copytree(original, copy)

    def fail(job):
        (type(copy)(job["dest"])).mkdir()
        raise ValueError("out of memory")

    def beside(job):
        shrink(original, type(copy)(job["dest"]))
        (copy.parent / "tiny-w4g128").mkdir()

    def harm(job):
        shrink(original, type(copy)(job["dest"]))
        (copy / "config.json").write_text("{}")

    for work, words in ((fail, "out of memory"), (lambda job: None, "without saving"), (beside, "beside the original"),
                        (harm, "changed the original")):  # fmt: skip
        ready(work)
        with pytest.raises(ValueError, match=words):
            formats.make("torchao", copy, tmp_path / "out" / "made", "int8")
        assert not list((tmp_path / "out").iterdir())


def test_rules_find_each_kind_of_damage(original, tmp_path):
    good = quick(original, shrink(original, tmp_path / "good"))
    assert all(r["ok"] for r in good.values()), good
    assert set(good) == {"file", "layers", "bits", "size", "numbers", "words", "template"}

    key = "model.layers.1.mlp.up_proj"
    lost = quick(original, shrink(original, tmp_path / "lost", lambda w: [w.pop(k) for k in list(w) if key in k]))
    assert lost["layers"]["ok"] is False and key in lost["layers"]["detail"]

    def skip(w):
        w.pop(key + "._weight_scale")
        w.pop(key + "._weight_qdata")
        w[key + ".weight"] = load_file(original / "model.safetensors")[key + ".weight"].clone()

    skipped = quick(original, shrink(original, tmp_path / "skipped", skip))
    assert skipped["layers"]["ok"] and skipped["bits"]["ok"] is False and key in skipped["bits"]["detail"]

    broken = quick(original, shrink(original, tmp_path / "nan", lambda w: w[key + "._weight_scale"].fill_(float("nan"))))
    assert broken["numbers"]["ok"] is False
    zero = quick(original, shrink(original, tmp_path / "zero", lambda w: w[key + "._weight_scale"].zero_()))
    assert "all zero" in zero["numbers"]["detail"]

    cut = shrink(original, tmp_path / "cut")
    data = (cut / "model.safetensors").read_bytes()
    (cut / "model.safetensors").write_bytes(data[:-100])
    assert quick(original, cut)["file"]["ok"] is False

    template = shrink(original, tmp_path / "template")
    for f in template.glob("*"):
        if f.suffix in (".json", ".jinja") and "messages" in f.read_text(encoding="utf8"):
            f.write_text(f.read_text(encoding="utf8").replace("m['role']", "'x'"), encoding="utf8")
    found = quick(original, template)
    assert found["words"]["ok"] and found["template"]["ok"] is False


def test_unrounded_copy_is_not_called_quantized(original, tmp_path):
    shutil.copytree(original, tmp_path / "same")
    rows = quick(original, tmp_path / "same")
    assert rows["bits"]["ok"] is False and "100% left at full size" in rows["bits"]["detail"]


def test_short_layer_names_are_understood(original, tmp_path):
    def rename(w):
        for k in list(w):
            if "_proj." in k:
                new = k.replace("o_proj", "out").replace("_proj", "")
                w[new.replace("_weight_qdata", "qweight").replace("_weight_scale", "scales")] = w.pop(k)

    rows = quick(original, shrink(original, tmp_path / "short", rename))
    assert rows["layers"]["ok"] and rows["bits"]["ok"]


def test_the_same_model_measures_as_the_same(original, tmp_path):
    """The deep check with the lab's own packages: a real run of runner.py in a second process."""
    shutil.copytree(original, tmp_path / "same")
    rows = by_id(checks.verify(original, tmp_path / "same"))
    assert rows["same"]["ok"] and rows["same"]["detail"].startswith("100.0%")
    assert rows["loss"]["ok"] and "+0.000" in rows["loss"]["detail"]


def test_judge_uses_the_labels_of_the_lab():
    def rows(top, loss):
        return dict(rows=[dict(top=top, loss=loss, finite=True)])

    base = rows([1] * 10, 1.0)
    fine = by_id(checks.judge(base, rows([1] * 10, 1.0), [10]))
    look = by_id(checks.judge(base, rows([1] * 8 + [2, 2], 1.1), [10]))
    bad = by_id(checks.judge(base, rows([2] * 10, 9.0), [10]))
    assert [x["same"]["ok"] for x in (fine, look, bad)] == [True, None, False]
    assert [x["loss"]["ok"] for x in (fine, look, bad)] == [True, None, False]
    unknown = checks.judge(base, rows([1] * 10, None), [10])
    assert [r["id"] for r in unknown] == ["same"]


def test_group_size_always_fits(tmp_path):
    for hidden, wide, size in ((576, 1536, 64), (1536, 6144, 128), (640, 2048, 128), (100, 200, 16)):
        (tmp_path / "config.json").write_text(json.dumps(dict(hidden_size=hidden, intermediate_size=wide)))
        assert runner.group(tmp_path) == size


@pytest.mark.parametrize("id", [f["id"] for f in FORMATS if f["where"] == "elsewhere"])
def test_handover_folder(original, tmp_path, id):
    entry = formats.find(id)
    way = entry["variations"][0]
    out = formats.handover(id, original, tmp_path / "go", way["id"], ["Example text"], copy=id == "mlx")
    text = (tmp_path / "go" / "README.md").read_text(encoding="utf8")
    assert "The lab has not run these steps" in text and f"--format {id}" in text and not out["tested"]
    assert "probes.json" in out["files"]
    assert ("calibration.json" in out["files"]) == bool(way["calibration"])
    script = tmp_path / "go" / "convert.sh"
    if script.exists():
        body = script.read_text(encoding="utf8")
        assert "{" not in re.sub(r"\$\{[^}]*\}", "", body), "A placeholder was left in the script"
        if bash := shutil.which("bash"):
            done = subprocess.run([bash, "-n"], input=body.encode(), capture_output=True)
            assert done.returncode == 0, done.stderr
    if (tmp_path / "go" / "convert.py").exists():
        compile((tmp_path / "go" / "convert.py").read_text(encoding="utf8"), "convert.py", "exec")
    if id == "mlx":
        assert (tmp_path / "go" / "model" / "config.json").exists()


def test_the_page_names_every_format_and_result():
    page = (formats.ROOT / "docs/FORMATS.md").read_text(encoding="utf8")
    for entry in FORMATS:
        assert f"`{entry['id']}`" in page
    for format, variation in RESULTS:
        assert f"| `{variation}` |" in page and BY_ID[format]["tested"]


def test_modelopt_tables_are_unpacked_to_the_right_numbers():
    # INT4: two rows share a byte. Row 0 is 3 and -2, row 1 is -1 and 7. The scales are 0.5 and 2.
    packed = torch.tensor([[0xF3, 0x7E]], dtype=torch.uint8)
    out = runner.unpack_modelopt(packed, torch.tensor([[0.5], [2.0]]), None)
    assert out.tolist() == [[1.5, -1.0], [-2.0, 14.0]]
    # NVFP4: two columns share a byte. Code 7 is 6 and code 9 is -0.5.
    packed = torch.tensor([[0x97]], dtype=torch.uint8)
    assert runner.unpack_modelopt(packed, torch.tensor([[2.0]]), torch.tensor(0.5)).tolist() == [[6.0, -0.5]]


# ---- Formats as jobs of the lab, and talking with a copy


@pytest.fixture
def lab(original, tmp_path, monkeypatch):
    """A lab with one tiny original, one experiment and one copy that is stored in 8 bits."""
    from lab import models, paths, store

    monkeypatch.setattr(paths, "STATE", tmp_path / "state")
    monkeypatch.setattr(models, "STATE", tmp_path / "state")
    monkeypatch.setattr(models, "MODELS", tmp_path / "models")
    monkeypatch.setattr(paths, "EXPERIMENTS", tmp_path / "experiments")
    monkeypatch.setattr(formats, "HOMES", tmp_path / "tools")
    shutil.copytree(original, tmp_path / "models" / "tiny")
    key = store.create(name="Formats").id
    made = store.folder(key) / "models" / "tiny-ao"
    made.parent.mkdir(parents=True, exist_ok=True)
    shrink(original, made)
    (made / "model.json").write_text(json.dumps(dict(method="format", format="torchao", variation="int8", precision="torchao",
                                                     quant="torchao INT8 weights", base="tiny", root="tiny", experiment=key)))  # fmt: skip
    return key


def entry_of(name):
    from lab.models import registry

    return next(m for m in registry() if m["id"] == name)


def test_every_format_belongs_to_a_place_where_it_runs():
    from lab.formats.catalog import TARGETS

    placed = {id for _, _, ids in TARGETS for id in ids}
    assert placed == set(BY_ID)


def test_a_copy_says_why_it_cannot_answer_here(lab):
    item = entry_of("tiny-ao")
    assert item["ready"] and item["checked"] == "never" and item["can"] == ["check"]
    assert "not installed" in item["cannot"]["chat"]
    assert "check" not in entry_of("tiny")["can"]


def test_checks_are_kept_and_only_open_ones_can_be_decided(lab):
    from lab.formats import work

    rows = by_id(work.check("tiny-ao", quick=True))
    assert rows["bits"]["ok"] and rows["words"]["ok"]
    assert entry_of("tiny-ao")["checked"] == "passed"
    path = work.locate("tiny-ao") / work.RECORD
    found = json.loads(path.read_text("utf8"))
    found["rows"] += [dict(id="same", name="The same next word", ok=None, detail="80%", why="x")]
    path.write_text(json.dumps(found), "utf8")
    assert work.record("tiny-ao")["result"] == "look"
    assert work.seen("tiny-ao", "same", True)["result"] == "passed"
    assert work.seen("tiny-ao", "same", False)["result"] == "failed"
    assert "A person said: not fine" in work.report("tiny-ao")
    with pytest.raises(ValueError, match="already decided"):
        work.seen("tiny-ao", "bits", True)


def test_format_jobs_are_refused_before_they_start(lab, monkeypatch):
    from lab import pipelines

    ask = dict(model="tiny", out="mine", format="openvino", variation="int8")
    with pytest.raises(ValueError, match="not installed yet"):
        pipelines.command("format", ask, lab)
    with pytest.raises(ValueError, match="folder for another computer"):
        pipelines.command("format", {**ask, "format": "mlx", "variation": "q4"}, lab)
    with pytest.raises(ValueError, match="cannot be used here"):
        pipelines.command("format", {**ask, "model": "tiny-ao"}, lab)
    monkeypatch.setattr(formats, "state", lambda *a: ("ready", ""))
    with pytest.raises(ValueError, match="no variation"):
        pipelines.command("format", {**ask, "variation": "w4a16"}, lab)
    with pytest.raises(ValueError, match="calibration"):
        pipelines.command("format", {**ask, "format": "gptq", "variation": "w4"}, lab)
    args = pipelines.command("format", ask, lab)[1]
    assert args[3:5] == ["lab.formats", "make"] and "--variation=int8" in args


def test_handover_ends_up_in_the_experiment(lab):
    from lab import store
    from lab.formats import work

    work.elsewhere("mlx", "q4", "tiny", "for-the-mac", lab)
    assert (store.folder(lab) / "handovers" / "for-the-mac" / "README.md").exists()


def test_a_copy_answers_through_its_own_program(lab, monkeypatch):
    """The real helper process, with the lab's own Python in place of the tool's."""
    import threading

    from lab.formats import talk
    from lab.models import Engine, Sampling, Selection, locate

    folder = locate("tiny-ao")
    shutil.copy(locate("tiny") / "model.safetensors", folder / "model.safetensors")  # So that Transformers can open it.
    monkeypatch.setattr(formats, "python", lambda tool: __import__("pathlib").Path(__import__("sys").executable))
    monkeypatch.setattr(talk, "python", formats.python)
    monkeypatch.setattr(talk, "installed", lambda tool: dict(packages=[]))
    engine, words = Engine(), []
    target = Selection(model="tiny-ao", precision="torchao")
    ask = [dict(role="user", content="Hello")]
    try:
        first = engine.generate(target, ask, Sampling(limit=6), threading.Event(), words.append)
        again = engine.generate(target, ask, Sampling(limit=6), threading.Event(), lambda t: None)
        assert 1 <= first["output_tokens"] <= 6 and first["output_tokens"] == again["output_tokens"]
        assert "processor" in first["device"]
        stop = threading.Event()
        stop.set()
        assert engine.generate(target, ask, Sampling(limit=4000), stop, lambda t: None)["output_tokens"] < 4000
        helper = engine.residents[target.model_dump_json()][1][1]
        helper.process.kill()
        with pytest.raises(ValueError, match="stopped"):
            engine.generate(target, ask, Sampling(limit=6), threading.Event(), lambda t: None)
    finally:
        engine.clear()
    assert helper.process.poll() is not None
