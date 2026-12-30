"""The part that runs inside a tool's own environment: make a model, read one back, or talk with one.

Called as `python -P runner.py job.json`. Nothing here may need the lab's packages. Only
`lab.surgery` is borrowed, because it needs nothing but PyTorch.
"""

import json
import os
import queue
import subprocess
import sys
import threading
from pathlib import Path


def open_model(folder, device, **options):
    """Load the text model. The published Gemma 4 files hold a picture and sound part too."""
    import torch
    from transformers import AutoConfig, AutoModelForCausalLM

    config = AutoConfig.from_pretrained(folder, local_files_only=True)
    options.setdefault("dtype", torch.bfloat16)
    options.setdefault("device_map", {"": device})
    if config.model_type in ("gemma4", "gemma4_unified"):
        options.update(config=config.text_config, key_mapping={r"^model\.language_model\.": "model."})
    model, info = AutoModelForCausalLM.from_pretrained(
        folder, local_files_only=True, output_loading_info=True, use_kernels=False, **options)  # fmt: skip
    if info["missing_keys"]:
        raise ValueError(f"Weights are missing: {sorted(info['missing_keys'])[:5]}")
    return model.eval()


def open_tokenizer(folder):
    from transformers import AutoTokenizer

    return AutoTokenizer.from_pretrained(folder, local_files_only=True)


def save(model, job, **options):
    model.save_pretrained(job["dest"], **options)
    open_tokenizer(job["source"]).save_pretrained(job["dest"])


def token_rows(job, longest):
    tokenizer = open_tokenizer(job["source"])
    return [tokenizer(t, truncation=True, max_length=longest)["input_ids"] for t in job["texts"]]


# ---- Makers. One per tool. `job` holds source, dest, setting, texts, device and options. ----


def bitsandbytes(job):
    import torch
    from transformers import BitsAndBytesConfig

    how = dict(job["setting"])
    if how.get("load_in_4bit"):
        how["bnb_4bit_compute_dtype"] = torch.bfloat16
    save(open_model(job["source"], job["device"], quantization_config=BitsAndBytesConfig(**how)), job)


def group(source, size=128):
    """Tools round weights in groups. A group must divide the row, so take the next smaller one."""
    config = json.loads((Path(source) / "config.json").read_bytes())
    config = config.get("text_config", config)
    widths = [config[k] for k in ("hidden_size", "intermediate_size") if config.get(k)]
    while size > 16 and any(w % size for w in widths):
        size //= 2
    return size


def gptqmodel(job):
    import gptqmodel as tool

    name, values = job["setting"]
    how = getattr(tool, name)(group_size=group(job["source"]), **values)
    model = tool.GPTQModel.load(job["source"], how, device=job["device"])
    # For AWQ the tool would compile its own GPU code, which needs a C++ compiler. TORCH does without.
    more = dict(backend=tool.BACKEND.TORCH) if name == "AWQConfig" else {}
    model.quantize(tool.CalibrationConfig(dataset=job["texts"]) if job["texts"] else None, **more)
    model.save(job["dest"])


def llmcompressor(job):
    from compressed_tensors.quantization import preset_name_to_scheme
    from llmcompressor import oneshot
    from llmcompressor.modifiers.gptq import GPTQModifier
    from llmcompressor.modifiers.quantization import QuantizationModifier
    from llmcompressor.modifiers.transform.awq import AWQModifier

    from datasets import Dataset

    how = job["setting"]
    final = GPTQModifier if how.get("method") == "gptq" else QuantizationModifier
    model, extra = open_model(job["source"], job["device"]), {}
    scheme = preset_name_to_scheme(how["scheme"], ["Linear"])
    if scheme.weights.group_size:
        scheme.weights.group_size = group(job["source"], scheme.weights.group_size)
    recipe = [final(config_groups=dict(all=scheme), ignore=["lm_head"])]
    if how.get("method") == "awq":
        recipe.insert(0, AWQModifier())
    if job["texts"]:
        rows = token_rows(job, 512)
        extra = dict(
            dataset=Dataset.from_list([dict(input_ids=r, attention_mask=[1] * len(r)) for r in rows]),
            num_calibration_samples=len(rows), max_seq_length=512)  # fmt: skip
    oneshot(model=model, tokenizer=open_tokenizer(job["source"]), recipe=recipe, **extra)
    save(model, job, save_compressed=True)


def modelopt(job):
    import copy

    import modelopt.torch.quantization as mtq
    import torch
    from modelopt.torch.export import export_hf_checkpoint

    model = open_model(job["source"], job["device"])
    rows = token_rows(job, 512)
    recipe = copy.deepcopy(getattr(mtq, job["setting"]))
    for rule in recipe["quant_cfg"]:
        blocks = (rule.get("cfg") or {}).get("block_sizes")
        if blocks and blocks.get(-1, 0) > 16:  # The tool refuses rows that its 128 does not divide.
            blocks[-1] = group(job["source"], blocks[-1])

    def feed(m):
        for row in rows:
            m(torch.tensor([row], device=job["device"]))

    with torch.inference_mode():
        model = mtq.quantize(model, recipe, feed)
        export_hf_checkpoint(model, export_dir=job["dest"])
    open_tokenizer(job["source"]).save_pretrained(job["dest"])


def torchao(job):
    import torchao.quantization as q
    from transformers import TorchAoConfig

    name, values = job["setting"]
    if name == "Int4WeightOnlyConfig":
        # The default layout needs the separate MSLK package. This one runs with PyTorch alone.
        # torchao skips tables that the group size does not divide, without saying so.
        from torchao.quantization.quantize_.workflows import Int4PackingFormat

        values = dict(group_size=group(job["source"]), int4_packing_format=Int4PackingFormat.TILE_PACKED_TO_4D)
    how = TorchAoConfig(quant_type=getattr(q, name)(**values))
    save(open_model(job["source"], job["device"], quantization_config=how), job)


def hqq(job):
    # Transformers 5.27.1 documents HqqConfig but answers "not available yet", so use HQQ directly.
    import torch
    from hqq.core.quantize import BaseQuantizeConfig
    from hqq.models.hf.base import AutoHQQHFModel

    model = open_model(job["source"], "cpu")
    AutoHQQHFModel.quantize_model(model, quant_config=BaseQuantizeConfig(**job["setting"]),
                                  compute_dtype=torch.bfloat16, device=job["device"])  # fmt: skip
    AutoHQQHFModel.save_quantized(model, job["dest"])
    open_tokenizer(job["source"]).save_pretrained(job["dest"])


def autoround(job):
    from auto_round import AutoRound

    tuner = AutoRound(job["source"], scheme=job["setting"], dataset=job["texts"],
                      group_size=group(job["source"]),
                      nsamples=len(job["texts"]), seqlen=job["options"].get("seqlen", 64),
                      iters=job["options"].get("iters", 200), batch_size=1,
                      device_map=job["device"])  # fmt: skip
    tuner.quantize_and_save(output_dir=job["dest"], format="auto_round")
    dest = Path(job["dest"])  # The tool adds a folder with a name of its own. Move the files up.
    for inner in [p for p in dest.iterdir() if p.is_dir()]:
        for file in inner.iterdir():
            file.rename(dest / file.name)
        inner.rmdir()


def exllamav3(job):
    from exllamav3.conversion.convert_model import main, parser, prepare

    work = Path(job["dest"]).with_name(Path(job["dest"]).name + "-work")
    args = parser.parse_args(["-i", job["source"], "-o", job["dest"], "-w", str(work),
                              "-b", str(job["setting"]), "-hb", str(min(8, max(6, round(job["setting"])))),
                              "-cr", str(job["options"].get("rows", 100)), "-d", job["device"].split(":")[-1]])  # fmt: skip
    ready, job_state, ok, error = prepare(args)
    if not ok:
        raise ValueError(error)
    main(ready, job_state)


def onnx_genai(job):
    precision, provider = job["setting"]
    subprocess.run([sys.executable, "-m", "onnxruntime_genai.models.builder", "-i", job["source"],
                    "-o", job["dest"], "-p", precision, "-e", provider,
                    "-c", job["dest"] + "/cache", "--extra_options", "hf_token=false"], check=True)  # fmt: skip


def openvino(job):
    program = Path(sys.executable).with_name("optimum-cli" + (".exe" if sys.platform == "win32" else ""))
    subprocess.run([program, "export", "openvino", "--model", job["source"], "--task",
                    "text-generation-with-past", *job["setting"], "--group-size",
                    str(group(job["source"])), job["dest"]], check=True)  # fmt: skip


# ---- Openers. Each returns a PyTorch or OpenVINO model with the usual Transformers interface. ----


def open_gptqmodel(folder, device):
    from gptqmodel import GPTQModel

    return GPTQModel.load(folder, device=device).model.eval()


def open_hqq(folder, device):
    import torch
    from hqq.models.hf.base import AutoHQQHFModel

    return AutoHQQHFModel.from_quantized(folder, compute_dtype=torch.bfloat16, device=device).eval()


def unpack_modelopt(value, scale, second):
    """Turn one rounded table back into normal numbers. The reverse of ModelOpt's export code."""
    import torch

    scale = scale.float()
    if value.dtype != torch.uint8:  # FP8 or INT8: one scale for the table or one per row.
        return value.float() * (scale[:, None] if scale.ndim == 1 else scale)
    low, high = value & 15, value >> 4  # Two 4-bit numbers per byte.
    if second is None:  # INT4: the pair comes from two neighboring rows.
        codes = torch.stack([low, high], 1).flatten(0, 1).float()
        numbers = torch.where(codes > 7, codes - 16, codes)
    else:  # NVFP4: the pair comes from two neighboring columns, and there is a second scale.
        steps = torch.tensor([0, 0.5, 1, 1.5, 2, 3, 4, 6])
        numbers = torch.cat([steps, -steps])[torch.stack([low, high], -1).flatten(-2).long()]
        scale = scale * second.float()
    return numbers * scale.repeat_interleave(numbers.shape[1] // scale.shape[1], 1)


def open_modelopt(folder, device):
    """Transformers opens this file but skips the scales, and then talks nonsense. Undo the rounding here.

    This checks the weights. The rounding of activations happens in the server and is not included.
    """
    import torch
    from safetensors.torch import load_file
    from transformers import AutoConfig, AutoModelForCausalLM

    weights = {}
    for file in sorted(Path(folder).glob("*.safetensors")):
        weights.update(load_file(file))
    plain = {}
    for name, value in weights.items():
        scale = weights.get(name + "_scale")
        if name.endswith(".weight") and scale is not None:
            value = unpack_modelopt(value, scale, weights.get(name + "_scale_2"))
            # AWQ and SmoothQuant may ask the server to multiply the input. Do it to the weights instead.
            if (before := weights.get(name.removesuffix("weight") + "pre_quant_scale")) is not None:
                value = value * before.float()
        if not name.endswith(("weight_scale", "weight_scale_2", "input_scale", "pre_quant_scale")):
            plain[name] = value.to(torch.bfloat16)
    config = AutoConfig.from_pretrained(folder, local_files_only=True)
    if hasattr(config, "quantization_config"):
        del config.quantization_config
    model = AutoModelForCausalLM.from_config(config, dtype=torch.bfloat16)
    missing, extra = model.load_state_dict(plain, strict=False)
    if extra or [m for m in missing if m != "lm_head.weight"]:
        raise ValueError(f"Names do not match: {[*missing, *extra][:5]}")
    model.tie_weights()
    return model.to(device).eval()


def open_openvino(folder, device):
    from optimum.intel import OVModelForCausalLM

    return OVModelForCausalLM.from_pretrained(folder, local_files_only=True)


OPENERS = dict(transformers=open_model, gptqmodel=open_gptqmodel, hqq=open_hqq, modelopt=open_modelopt,
               openvino=open_openvino)  # fmt: skip


# ---- Readers. Each returns a function: token list -> scores for every next token (a tensor). ----


def read_torch(opener):
    def read(folder, device):
        from lab.surgery import predictions

        model = opener(folder, device)
        return lambda ids: predictions(model, ids)

    return read


def read_onnx(folder, device):
    import onnxruntime_genai as og
    import torch

    model = og.Model(folder)

    def score(ids):
        settings = og.GeneratorParams(model)
        settings.set_search_options(max_length=len(ids) + 1)
        generator = og.Generator(model, settings)
        generator.append_tokens(ids)
        return torch.tensor(generator.get_output("logits")[0]).float().log_softmax(-1)

    return score


def read_openvino(folder, device):
    import torch

    model = open_openvino(folder, device)

    def score(ids):
        rows = torch.tensor([ids])
        out = model(input_ids=rows, attention_mask=torch.ones_like(rows))
        return out.logits[0].float().log_softmax(-1)

    return score


def read_exl3(folder, device):
    import torch
    from exllamav3 import Config, Model

    model = Model.from_config(Config.from_directory(folder))
    model.load(device)

    def score(ids):
        with torch.inference_mode():
            return model.forward(torch.tensor([ids]))[0].float().log_softmax(-1).cpu()

    return score


READERS = {name: read_torch(opener) for name, opener in OPENERS.items()}
READERS.update(onnx=read_onnx, openvino=read_openvino, exl3=read_exl3)


# ---- Talkers. Each returns a function that writes an answer: (token list, settings, emit, stopped). ----


def talk_torch(opener):
    def talk(folder, device):
        model = opener(folder, device)

        def answer(ids, how, emit, stopped):
            import torch

            class Out:
                first = True

                def put(self, value):
                    if self.first:  # Transformers sends the question back first.
                        self.first = False
                    else:
                        emit(value.reshape(-1).tolist())

                def end(self):
                    pass

            torch.manual_seed(how["seed"])
            rows = torch.tensor([ids], device=getattr(model, "device", "cpu"))
            more = dict(do_sample=how["temperature"] > 0)
            if more["do_sample"]:
                more.update({k: how[k] for k in ("temperature", "top_p", "top_k", "min_p") if how[k] is not None})
            if how["repetition_penalty"]:
                more["repetition_penalty"] = how["repetition_penalty"]
            if how["ends"]:
                more.update(eos_token_id=how["ends"], pad_token_id=how["ends"][0])
            with torch.inference_mode():
                model.generate(input_ids=rows, attention_mask=torch.ones_like(rows), max_new_tokens=how["limit"],
                               streamer=Out(), stopping_criteria=[lambda *a, **k: stopped()], **more)  # fmt: skip

        return answer

    return talk


def talk_onnx(folder, device):
    import onnxruntime_genai as og

    model = og.Model(folder)

    def answer(ids, how, emit, stopped):
        if how["min_p"]:
            raise ValueError("ONNX Runtime has no Min P. Leave it empty")
        more = {k: how[k] for k in ("top_p", "top_k", "repetition_penalty") if how[k] is not None}
        if how["temperature"]:
            more.update(temperature=how["temperature"], random_seed=how["seed"])
        settings = og.GeneratorParams(model)
        settings.set_search_options(max_length=len(ids) + how["limit"], do_sample=how["temperature"] > 0, **more)
        generator = og.Generator(model, settings)
        generator.append_tokens(ids)
        for _ in range(how["limit"]):
            if stopped() or generator.is_done():
                break
            generator.generate_next_token()
            token = int(generator.get_next_tokens()[0])
            emit([token])
            if token in how["ends"]:
                break

    return answer


def talk_exl3(folder, device):
    import torch
    from exllamav3 import Cache, Config, Generator, Job, Model, Tokenizer
    from exllamav3.generator.sampler import ArgmaxSampler, ComboSampler

    config = Config.from_directory(folder)
    model = Model.from_config(config)
    cache = Cache(model, max_num_tokens=8192)
    model.load(device)
    generator = Generator(model=model, cache=cache, tokenizer=Tokenizer.from_config(config))

    def answer(ids, how, emit, stopped):
        sampler = ArgmaxSampler()
        if how["temperature"]:
            sampler = ComboSampler(temperature=how["temperature"], top_p=how["top_p"] or 1.0, top_k=how["top_k"] or 0,
                                   min_p=how["min_p"] or 0.0, rep_p=how["repetition_penalty"] or 1.0)  # fmt: skip
        elif how["repetition_penalty"]:
            sampler = ComboSampler(temperature=0.0, rep_p=how["repetition_penalty"])
        job = Job(input_ids=torch.tensor([ids]), max_new_tokens=how["limit"], sampler=sampler, seed=how["seed"],
                  stop_conditions=how["ends"])  # fmt: skip
        generator.enqueue(job)
        while generator.num_remaining_jobs():
            if stopped():
                generator.cancel(job)
                break
            for row in generator.iterate():
                if row.get("stage") == "streaming" and row.get("token_ids") is not None:
                    emit(row["token_ids"].reshape(-1).tolist())

    return answer


TALKERS = {name: talk_torch(opener) for name, opener in OPENERS.items()}
TALKERS.update(onnx=talk_onnx, exl3=talk_exl3)


def serve(job):
    """Load once, then answer until the lab goes away. One JSON object per line in both directions.

    In:   {"n": 1, "ids": [...], "how": {...}} or {"stop": 1}
    Out:  {"ready": true}, then {"n": 1, "tokens": [...]} many times and {"n": 1, "done": true} or an error
    """
    # Tools print to the normal output, which would break the lines. They get the log instead.
    out, lines = os.fdopen(os.dup(1), "w", encoding="utf8"), os.fdopen(os.dup(0), encoding="utf8")
    os.dup2(2, 1)
    empty = os.open(os.devnull, os.O_RDONLY)
    os.dup2(empty, 0)

    def say(**row):
        out.write(json.dumps(row) + "\n")
        out.flush()

    answer = TALKERS[job["reader"]](job["folder"], job["device"])
    todo, ended = queue.Queue(), [0]

    def listen():
        for line in lines:
            row = json.loads(line)
            if "stop" in row:
                ended[0] = max(ended[0], row["stop"])
            else:
                todo.put(row)
        ended[0] = float("inf")  # The lab is gone.
        todo.put(None)

    threading.Thread(target=listen, daemon=True).start()
    say(ready=True)
    while row := todo.get():
        n = row["n"]
        try:
            answer(row["ids"], row["how"], lambda tokens: say(n=n, tokens=tokens), lambda: ended[0] >= n)  # noqa: B023
            say(n=n, done=True)
        except Exception as e:
            say(n=n, error=str(e) or type(e).__name__)


def measure(job):
    """The next word the model would choose at every place, its loss, and a short answer."""
    from lab.surgery import loss

    score = READERS[job["reader"]](job["folder"], job["device"])
    rows = []
    for ids in job["rows"]:
        logp = score(ids)
        rows.append(dict(top=logp.argmax(-1).tolist(), loss=loss(logp, ids),
                         finite=bool(logp.isfinite().all())))  # fmt: skip
    answer = list(job["rows"][0][:8])
    for _ in range(job.get("words", 12)):
        answer.append(int(score(answer)[-1].argmax()))
    return dict(rows=rows, answer=answer)


def main(path):
    job = json.loads(Path(path).read_text(encoding="utf8"))
    for key in ("source", "dest", "folder"):  # AutoRound splits names at "/", also on Windows.
        if key in job:
            job[key] = job[key].replace("\\", "/")
    sys.path.append(job["root"])  # Last, so the tool's own packages always win.
    if job["action"] == "serve":
        return serve(job)
    if job["action"] == "measure":
        out = measure(job)
    else:
        MAKERS[job["action"]](job)
        out = {}
    Path(job["report"]).write_text(json.dumps(out), encoding="utf8")


MAKERS = dict(bitsandbytes=bitsandbytes, gptqmodel=gptqmodel, llmcompressor=llmcompressor,
              modelopt=modelopt, torchao=torchao, hqq=hqq, autoround=autoround,
              exllamav3=exllamav3, onnx_genai=onnx_genai, openvino=openvino)  # fmt: skip

if __name__ == "__main__":
    main(sys.argv[1])
