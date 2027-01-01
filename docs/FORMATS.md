# Quantization formats

Quantizing stores each weight with fewer bits. The file gets smaller, often faster, and always a little less exact. The format decides which program can run the result.

This page says what the lab can make, what was really tried here, and which checks follow. Last checked: 2026-12-29.

## Choose by where the model will run

| It must run on | Use |
|---|---|
| Almost any computer, Ollama, LM Studio | GGUF |
| vLLM on a server | compressed-tensors |
| TensorRT-LLM | ModelOpt |
| One home NVIDIA card, with any average size | EXL3 |
| PyTorch, or as the base for QLoRA | bitsandbytes |
| Windows apps through ONNX Runtime | ONNX |
| Intel processors, graphics and NPUs | OpenVINO |
| Macs, and Apple apps | MLX, Core ML |
| Android and small boards | LiteRT |
| Snapdragon, Rockchip or Hailo NPUs | QNN, RKLLM, Hailo |

HQQ, torchao, AutoRound, AQLM and SpQR are other ways to round. Use them to compare methods.

## What works where

- **Lab**: works with the packages that the lab already has.
- **Own**: one command installs the tool in `runs/toolchains/`, apart from the lab. A tool takes up to several GB.
- **Elsewhere**: the lab cannot make it on this computer. It writes a **hand-over folder** with the script, your calibration texts, the steps and the checks for when you come back.

| Format | Id | Where | Tried here |
|---|---|---|---|
| GGUF | `gguf` | Lab | Yes: 1 of 15 variations |
| bitsandbytes | `bitsandbytes` | Lab | Yes: 3 of 3 variations |
| GPTQ | `gptq` | Own | Yes: 5 of 6 variations |
| AWQ | `awq` | Own | Yes: 1 of 1 variations |
| compressed-tensors | `compressed-tensors` | Own | Yes: 8 of 8 variations |
| NVIDIA ModelOpt for TensorRT-LLM | `modelopt` | Own | Yes: 4 of 4 variations |
| EXL3 | `exl3` | Own | Yes: 1 of 5 variations |
| EXL2 | `exl2` | Elsewhere | No |
| torchao | `torchao` | Own | Yes: 4 of 4 variations |
| HQQ | `hqq` | Own | Yes: 5 of 5 variations |
| AutoRound | `autoround` | Own | Yes: 2 of 4 variations |
| AQLM | `aqlm` | Elsewhere | No |
| SpQR | `spqr` | Elsewhere | No |
| ONNX for ONNX Runtime | `onnx` | Own | Yes: 2 of 5 variations |
| OpenVINO | `openvino` | Own | Yes: 3 of 3 variations |
| MLX | `mlx` | Elsewhere | No |
| Core ML | `coreml` | Elsewhere | No |
| LiteRT | `litert` | Elsewhere | No |
| Qualcomm QNN | `qnn` | Elsewhere | No |
| RKLLM | `rkllm` | Elsewhere | No |
| Hailo HAR and HEF | `hailo` | Elsewhere | No |

`./start.sh compress list` shows the same for your computer, with every variation, limit and source.

## In the app

**Pipelines, Quantize, For another program**: choose where the model will run, then the format, then the number of bits. **Install its tool** appears when the tool is missing. For another computer, choose **Make a folder for the other computer**.

The copy is checked as soon as it is made. You can then chat with it, ask it a question list and test it like any other model. The lab starts the format's own program in the background and talks to it. This works for every format marked Lab or Own, except the ONNX files for a graphics card or the browser.

## Commands

```bash
./start.sh compress list --model e2b                 # also says if the tool names this kind of model
./start.sh compress install --format openvino
./start.sh compress make --model e2b --format openvino --variation int8 --out e2b-ov --experiment EXP-002
./start.sh compress verify --model e2b-ov            # --quick reads the files only, --json is for programs
./start.sh compress handover --model e2b --format rkllm --variation w8a8 --data examples.jsonl --out e2b-rk --experiment EXP-002
```

`--data` holds example texts for **calibration**: the tool watches the model read them and protects what matters. Use texts like the ones the model will see. Never use test or demo questions.

`make` protects the original:

- It starts only from an unquantized safetensors model. Rounding twice adds damage.
- It compares the original before and after, and throws the result away if anything changed.
- It never overwrites a folder. The result appears under its name only when it is complete.
- `model.json` in the new folder records the format, variation, tool versions, device and parent.

## Rules after quantizing

`verify` compares the copy with the original. Each check says **ok**, **BAD** or **look**. "Look" means that you must judge it, or that it could not be checked here.

| Check | ok | BAD | It catches |
|---|---|---|---|
| The file opens | Complete, sizes match | Anything else | A cut-off file |
| Every layer is there | All weight tables found | One is missing | Lost layers |
| The number of bits | Within 12% of what you asked. Filler or larger types are "look" | More than 2% of the weights unrounded, or far off | Tools that skip layers and only print a warning |
| The size | Inside the expected range | Outside it | Missing or unrounded parts |
| No broken numbers | None | NaN, infinity, or scales that are all zero | Overflow during rounding |
| The same words | The same word pieces | A difference | A changed tokenizer |
| The same chat template | The same text | A difference | A lost template |
| It loads and answers | It writes text | It stops or writes nothing | A file that its own program refuses |
| The same next word | 90% or more. 70% to 90% is "look" | Under 70% | Damage to what the model knows |
| Added loss | Up to 0.05. Up to 0.2 is "look" | Above 0.2 | A model that is less sure about real text |

The cut-offs are this lab's own, not a standard. A low "same next word" with a small added loss can still be a usable model.

## Four ways to check

1. **Yourself.** The model's page has a **Checks** tab. Each point marked with an eye needs your decision. A failed check cannot be waved through.
2. **An agent outside the lab.** **Copy for an agent** copies the whole report as text.
3. **The assistant in the app.** **Ask the assistant** sends only the report to the service you connected in Settings. An experiment that must stay on this computer is refused, unless the assistant runs here too.
4. **In a terminal or in code.** `./start.sh compress verify --model NAME`, or `lab.formats.checks.verify(original, copy)`.

All four read the same file: `checks.json` beside the copy.

After the checks:

1. Read a few answers yourself.
2. Run the same scored test on the original and on the copy, with the same settings.
3. Test in the program that will run it. A file can be right in one program and wrong in another.
4. Keep the original. Train and prune the original, then quantize again.

## What was measured here

All runs used SmolLM2-135M-Instruct, except EXL3. The comparison covers 169 places in six short texts. **These numbers do not predict your model.** A model this small loses much more from 4 bits than a large one, and so few places give rough numbers. They show that the tool runs and that the checks work.

| Format | Variation | Made on | Same next word | Added loss | Result |
|---|---|---|---|---|---|
| GGUF | `Q4_K_M` | CPU | 89.3% | not measured | look |
| bitsandbytes | `nf4` | GPU | 71.0% | +0.161 | look |
| bitsandbytes | `fp4` | GPU | 64.5% | +0.338 | BAD |
| bitsandbytes | `int8` | GPU | 87.6% | -0.008 | look |
| GPTQ | `w4` | GPU | 73.4% | +0.312 | BAD |
| GPTQ | `w8` | GPU | 95.3% | -0.001 | ok |
| GPTQ | `w3` | GPU | 40.2% | +1.334 | BAD |
| GPTQ | `rtn8` | GPU | 94.7% | -0.010 | ok |
| GPTQ | `rtn4` | GPU | 63.3% | +0.299 | BAD |
| AWQ | `w4` | GPU | 69.2% | +0.157 | BAD |
| compressed-tensors | `w4a16-gptq` | GPU | 76.3% | +0.144 | look |
| compressed-tensors | `w4a16-awq` | GPU | 72.2% | +0.233 | BAD |
| compressed-tensors | `w4a16` | GPU | 68.0% | +0.339 | BAD |
| compressed-tensors | `w8a16` | GPU | 95.9% | -0.011 | ok |
| compressed-tensors | `w8a8` | GPU | 81.1% | +0.020 | look |
| compressed-tensors | `fp8` | GPU | 90.5% | -0.001 | ok |
| compressed-tensors | `nvfp4` | GPU | 68.6% | +0.109 | BAD |
| compressed-tensors | `mxfp4` | GPU | 45.6% | +1.237 | BAD |
| NVIDIA ModelOpt for TensorRT-LLM | `fp8` | GPU | 93.5% | -0.010 | ok |
| NVIDIA ModelOpt for TensorRT-LLM | `int4-awq` | GPU | 65.7% | +0.266 | BAD |
| NVIDIA ModelOpt for TensorRT-LLM | `nvfp4` | GPU | 71.0% | +0.113 | look |
| NVIDIA ModelOpt for TensorRT-LLM | `int8-sq` | GPU | 87.0% | +0.069 | look |
| EXL3 | `b4` | GPU | 75.1% | +0.015 | look |
| torchao | `int8` | GPU | 91.7% | -0.005 | ok |
| torchao | `int8-dynamic` | GPU | 83.4% | -0.027 | look |
| torchao | `int4` | GPU | 71.6% | +0.157 | look |
| torchao | `fp8` | GPU | 91.1% | -0.001 | ok |
| HQQ | `w8` | GPU | 95.3% | -0.012 | ok |
| HQQ | `w4` | GPU | 69.2% | +0.383 | BAD |
| HQQ | `w3` | GPU | 27.8% | +2.508 | BAD |
| HQQ | `w2` | GPU | 0.0% | +8.526 | BAD |
| HQQ | `w1` | GPU | 0.0% | +17.170 | BAD |
| AutoRound | `w4` | GPU | 72.8% | +0.066 | look |
| AutoRound | `w8` | GPU | 94.1% | -0.010 | ok |
| ONNX for ONNX Runtime | `int4-cpu` | CPU | 70.4% | +0.454 | BAD |
| ONNX for ONNX Runtime | `int8-cpu` | CPU | 94.1% | -0.004 | ok |
| OpenVINO | `int4` | CPU | 71.0% | +0.350 | BAD |
| OpenVINO | `int8` | CPU | 92.9% | -0.004 | ok |
| OpenVINO | `nf4` | CPU | 69.2% | +0.155 | BAD |

- "Result" covers only these two columns. `verify` may add "look" rows for formats whose files it cannot open.
- EXL3 could not convert SmolLM2, so a tiny model with random weights was used. That proves the conversion, not the quality.
- AutoRound ran 60 tuning steps instead of its usual 200. EXL3 used 8 calibration rows instead of 100.
- For GGUF the loss is not measured. llama.cpp was only asked for the next word.
- HQQ below 4 bits destroyed this small model.
- ONNX for NVIDIA, DirectML and WebGPU was made, but the installed tool cannot run those files.

## Not tried here

- No Gemma model was converted with any of these tools for this page. `list --model` shows what each tool's own pages say about Gemma 4.
- EXL2, AQLM, SpQR, MLX, Core ML, LiteRT, QNN, RKLLM and Hailo. Their hand-over scripts follow the documentation and have not been run.
- Running a file in vLLM, TensorRT-LLM, a browser, a phone or on an NPU.
- Every variation without a row in the table above.

## Surprises found while testing

- **A ModelOpt FP8 file opens in Transformers without an error and talks nonsense.** Transformers ignores the scales. The lab reads the file with its scales.
- **Group sizes matter.** Tools round weights in groups of 64 or 128. If the group does not divide the row, LLM Compressor stops, while OpenVINO left 59% unrounded and only printed a warning. The lab picks a size that fits.
- **GPT-QModel 7.15.0 uses its own layer names.** Transformers could not open its files. For vLLM, use compressed-tensors, which offers GPTQ and AWQ too.
- **torchao INT4 fills every row up to a multiple of 1,024.** Narrow models get much larger files than 4 bits suggest.
- **GGUF uses a larger type** for rows that are not a multiple of 256.
- **AutoRound can write beside the original** when a Windows path has backslashes. The lab passes another form and checks for stray files.
- **AWQ in GPT-QModel wants a C++ compiler on the GPU.** The lab asks for the version that does without.
- **HQQ saves a PyTorch file that can contain code.** Only open files that you made yourself.

## Hailo

Hailo's staff wrote on 25 June 2026 that you cannot compile your own language model. What is documented:

- **Ready models** for the **Hailo-10H**, including Gemma 4 E2B.
- **A LoRA on a model that Hailo supports.** This needs the HAR file of that model. The only one found was Qwen2 1.5B. A HAR for Gemma 4 was not found.
- **Hailo-15H:** no documentation for language models was found.
- **A community compiler** exists as an experiment for the Hailo-10H. Its author tried it on a model with 25 million parameters.

HAR is the working file on the PC. HEF is the file for the chip. Start from the original weights, not from a GGUF.

## Add a format

Follow [add-format](../.agents/skills/add-format/SKILL.md). The parts are in [lab/formats](../lab/formats/):

| File | Holds |
|---|---|
| `catalog.py` | Every format, its variations, limits and sources, exact tool versions, and `RESULTS` |
| `runner.py` | One maker, one reader and one talker per tool. Runs inside the tool's own environment |
| `talk.py` | Starts that program for Chat and tests, and sends it word numbers |
| `work.py` | The jobs: model names, folders of the experiment, saved checks and the report |
| `checks.py` | The rules above |
| `elsewhere.py` | The scripts for hand-over folders |

A format counts as tried only after `make` and `verify` ran. Then add it to `RESULTS`.

## Sources

Every format lists its pages in `catalog.py` and in `list --json`. The Hailo statement: [Hailo community, 25 June 2026](https://community.hailo.ai/t/is-there-a-documented-flow-for-compiling-a-custom-fine-tuned-llm-to-the-hailo-10h-llm-pipeline/19497).
