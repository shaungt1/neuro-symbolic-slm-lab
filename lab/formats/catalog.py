"""Every format the lab knows: what it is, what makes it, where that runs and what was tried here.

Facts come from the tool's own pages, listed under `sources`, or from a run in this lab, listed
under `tested`. Where neither exists the entry says "not checked".
"""

from ..export import QUANTS

CHECKED = "2026-12-29"  # When the sources below were read and the runs were made.
SMOL = "SmolLM2-135M-Instruct"


def way(id, name, bits, note, setting=None, calibration=False, gpu=False, whole=False, runs_on_gpu=False,
        runs_here=True, tested=""):  # fmt: skip
    """One variation. `bits` are per weight in the rounded layers. `whole` also rounds the word table
    or the output table. `gpu` is needed to make the file, `runs_on_gpu` also to read it back.
    `runs_here` is False when the installed tool can make the file but not run it."""
    return dict(id=id, name=name, bits=bits, note=note, setting=setting, calibration=calibration,
                gpu=gpu, whole=whole, runs_on_gpu=runs_on_gpu,
                runs_here=runs_here, tested=tested)  # fmt: skip


def entry(id, name, plain, variations, where, hardware, needs, sources, check, limits=(), tool=None,
          action=None, reader=None, families=None, tested="", gpu=False, answers=""):  # fmt: skip
    """`where`: lab (already installed), own (its own environment) or elsewhere (another machine).

    `families` maps a config.json model_type to "yes", "no: why" or a remark, from the tool's documents.
    "gemma4:table" is for models with a per-layer lookup table, which are Gemma 4 E2B and E4B.
    """
    return dict(id=id, name=name, plain=plain, variations=variations, where=where, hardware=hardware,
                needs=needs, sources=list(sources), check=check, limits=list(limits), tool=tool or id,
                action=action, reader=reader, families=families or {}, tested=tested, gpu=gpu,
                answers=answers)  # fmt: skip


# One environment per tool. `torch` is what uv calls the torch backend: auto, cpu or an exact CUDA build.
TOOLS = dict(
    gptqmodel=dict(packages=["gptqmodel==7.15.0", "accelerate"], torch="auto", systems=["win32", "linux", "darwin"]),
    llmcompressor=dict(packages=["llmcompressor==0.16.0", "accelerate"], torch="auto", systems=["win32", "linux"]),
    # ModelOpt 0.49 fails with PyTorch 2.16, which no longer has torch.jit.script.
    modelopt=dict(packages=["nvidia-modelopt[hf]==0.49.0", "torch==2.14.1", "accelerate"], torch="auto",
                  systems=["win32", "linux"]),
    exl3=dict(
        packages=["torch==2.10.0", "https://github.com/turboderp-org/exllamav3/releases/download/v1.7.6/"
                  "exllamav3-1.7.6+cu128.torch2.10.0-cp312-cp312-win_amd64.whl"],
        torch="cu128", systems=["win32"]),
    torchao=dict(packages=["torchao==0.18.0", "torch==2.16.0", "transformers==5.27.1", "accelerate", "safetensors"],
                 torch="auto", systems=["win32", "linux", "darwin"]),
    hqq=dict(packages=["hqq==0.2.8.post2", "torch==2.16.0", "transformers==5.27.1", "accelerate"], torch="auto",
             systems=["win32", "linux"]),
    autoround=dict(packages=["auto-round==0.17.0", "accelerate"], torch="auto", systems=["win32", "linux"]),
    onnx=dict(packages=["onnxruntime-genai==0.20.0", "onnx-ir", "torch==2.16.0", "transformers==5.27.1", "accelerate"],
              torch="cpu", systems=["win32", "linux"]),
    openvino=dict(packages=["optimum-intel[openvino]==2.4.1", "nncf"], torch="cpu", systems=["win32", "linux"]),
)  # fmt: skip

BITSANDBYTES = "https://huggingface.co/docs/transformers/quantization/bitsandbytes"
GPTQMODEL = "https://github.com/ModelCloud/GPTQModel"
LLMC = "https://github.com/vllm-project/llm-compressor"
MODELOPT = "https://github.com/NVIDIA/Model-Optimizer"
AUTOROUND = "https://github.com/intel/auto-round"
LITERT = "https://developers.google.com/edge/litert/conversion/pytorch/genai"
RKLLM = "https://github.com/airockchip/rknn-llm"
HERE = "yes, tried here"
GEMMA_GPTQ = dict.fromkeys(["llama", "gemma", "gemma2", "gemma3", "gemma3_text", "gemma3n", "gemma4", "gemma4_text",
                            "gemma4_unified", "gemma4_unified_text"], "yes")  # fmt: skip
LAYOUT = "Checks that read the file: count, bits, broken numbers. Then the same-next-word test."


def quality(name):
    """llama.cpp's own words give the bits, for example 'About 4.9 bits.'"""
    return float(next(w for w in QUANTS[name].split() if w[0].isdigit()))


FORMATS = [
    entry(
        "gguf", "GGUF", "One file for llama.cpp, Ollama and LM Studio. Runs on almost any computer.",
        [way(q, q, quality(q), note, setting=q, whole=True)
         for q, note in QUANTS.items()],
        "lab", "Any CPU. NVIDIA, AMD, Intel and Apple graphics.",
        "llama.cpp, already used by this lab.",
        [("llama.cpp", "https://github.com/ggml-org/llama.cpp")],
        "Read by the lab itself. llama.cpp also checks every number while loading.",
        ["Rows that are not a multiple of 256 fall back to a larger type, so the file gets bigger than expected."],
        action="gguf", reader="gguf", families=dict(llama="yes", gemma4="yes"),
    ),
    entry(
        "bitsandbytes", "bitsandbytes", "Rounds the weights while the model loads in PyTorch. The usual base for QLoRA.",
        [
            way("nf4", "NF4, 4-bit", 4, "4 bits, spaced for bell-shaped weights. The scales are rounded too.", gpu=True,
                setting=dict(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True)),
            way("fp4", "FP4, 4-bit", 4, "4-bit floating point. Usually compared with NF4.", gpu=True,
                setting=dict(load_in_4bit=True, bnb_4bit_quant_type="fp4")),
            way("int8", "INT8, 8-bit", 8, "8 bits. Unusually large values stay in 16 bits.", gpu=True,
                setting=dict(load_in_8bit=True)),
        ],
        "lab", "An NVIDIA GPU in this lab.", "bitsandbytes, already installed in this lab.",
        [("Transformers guide", BITSANDBYTES)], LAYOUT,
        ["Gemma 4 E2B and E4B: use the lab's own Compress operation for NF4 and INT8. It keeps their large lookup "
         "table in normal memory."],
        action="bitsandbytes", reader="transformers", gpu=True,
        families=dict(llama=HERE, gemma4="yes, with the lab's Compress operation"),
    ),
    entry(
        "gptq", "GPTQ", "Rounds layer by layer and corrects the rest of the layer for each rounding error.",
        [
            way("w4", "4-bit", 4, "The usual choice.", ["GPTQConfig", dict(bits=4)], True),
            way("w8", "8-bit", 8, "Very small loss.", ["GPTQConfig", dict(bits=8)], True),
            way("w3", "3-bit", 3, "Expect a clear loss.", ["GPTQConfig", dict(bits=3)], True),
            way("w2", "2-bit", 2, "Expect a serious loss.", ["GPTQConfig", dict(bits=2)], True),
            way("rtn8", "8-bit without calibration", 8, "Plain rounding (RTN). Needs no example texts.",
                ["RTNConfig", dict(bits=8)]),
            way("rtn4", "4-bit without calibration", 4, "Plain rounding (RTN). Usually worse than GPTQ.",
                ["RTNConfig", dict(bits=4)]),
        ],
        "own", "NVIDIA GPUs and CPU on Windows 11 and Linux. More on Linux: AMD, Intel.", "GPT-QModel 7.15.0",
        [("GPT-QModel", GPTQMODEL), ("Transformers guide", "https://huggingface.co/docs/transformers/quantization/gptq")],
        LAYOUT,
        ["GPT-QModel 7.15.0 saved its own layer names here (mlp.up instead of mlp.up_proj). Transformers could not open "
         "that file, so it is read back with GPT-QModel. For vLLM use compressed-tensors with the GPTQ method."],
        tool="gptqmodel", action="gptqmodel", reader="gptqmodel", families=GEMMA_GPTQ,
    ),
    entry(
        "awq", "AWQ", "Protects the few channels that matter most, then rounds to 4 bits.",
        [way("w4", "4-bit", 4, "AWQ is made for 4 bits.", ["AWQConfig", dict(bits=4)], True)],
        "own", "NVIDIA GPUs and CPU on Windows 11 and Linux.", "GPT-QModel 7.15.0",
        [("GPT-QModel", GPTQMODEL), ("Transformers guide", "https://huggingface.co/docs/transformers/quantization/awq")],
        LAYOUT,
        ["The older AutoAWQ tool had its last release in May 2025 and wants Transformers 4.47, so it is not used here.",
         "Same own layer names as GPTQ. For vLLM use compressed-tensors with the AWQ method."],
        tool="gptqmodel", action="gptqmodel", reader="gptqmodel", families=GEMMA_GPTQ,
    ),
    entry(
        "compressed-tensors", "compressed-tensors", "The format of vLLM, made with LLM Compressor. Many number types in one format.",
        [
            way("w4a16-gptq", "INT4 with GPTQ", 4, "4-bit weights.", dict(scheme="W4A16", method="gptq"), True),
            way("w4a16-awq", "INT4 with AWQ", 4, "4-bit weights. This tool needs a GPU for AWQ.",
                dict(scheme="W4A16", method="awq"), True, gpu=True),
            way("w4a16", "INT4, plain rounding", 4, "4-bit weights without calibration.", dict(scheme="W4A16")),
            way("w8a16", "INT8 weights", 8, "8-bit weights without calibration.", dict(scheme="W8A16")),
            way("w8a8", "INT8 weights and activations", 8, "The numbers inside the calculation are rounded too.",
                dict(scheme="W8A8"), True),
            way("fp8", "FP8", 8, "8-bit floating point. Fast on RTX 40 cards and newer.", dict(scheme="FP8_DYNAMIC")),
            way("nvfp4", "NVFP4", 4, "4-bit floating point for NVIDIA Blackwell.", dict(scheme="NVFP4"), True),
            way("mxfp4", "MXFP4", 4, "4-bit floating point, an open standard.", dict(scheme="MXFP4")),
        ],
        "own", "Served by vLLM, mostly on Linux with NVIDIA GPUs. Opened by Transformers for checking.",
        "llmcompressor 0.16.0",
        [("LLM Compressor", LLMC), ("Transformers guide",
                                    "https://huggingface.co/docs/transformers/quantization/compressed_tensors")],
        LAYOUT, ["AWQ stopped here without a GPU: the tool asks for GPU memory."],
        tool="llmcompressor", action="llmcompressor", reader="transformers", families=dict(llama=HERE),
    ),
    entry(
        "modelopt", "NVIDIA ModelOpt for TensorRT-LLM", "NVIDIA's own route to its fastest server software.",
        [
            way("fp8", "FP8", 8, "8-bit floating point.", "FP8_DEFAULT_CFG", True),
            way("int4-awq", "INT4 with AWQ", 4, "4-bit weights.", "INT4_AWQ_CFG", True),
            way("nvfp4", "NVFP4", 4, "4-bit floating point for Blackwell.", "NVFP4_DEFAULT_CFG", True),
            way("int8-sq", "INT8 with SmoothQuant", 8, "Weights and activations in 8 bits.", "INT8_SMOOTHQUANT_CFG", True),
        ],
        "own", "Made here. Run on Linux with TensorRT-LLM, vLLM or SGLang and an NVIDIA GPU.", "nvidia-modelopt 0.49.0",
        [("Model Optimizer", MODELOPT), ("TensorRT-LLM quantization",
          "https://github.com/NVIDIA/TensorRT-LLM/blob/main/docs/source/features/quantization.md")],
        "Read back by the lab with its scales. This checks the weights, not the rounding inside the calculation.",
        ["Do not judge this file with Transformers. It opens without an error, ignores the scales and talks nonsense. "
         "Seen here on this version.",
         "TensorRT-LLM lists FP4 and FP8 support for Hopper and Blackwell GPUs. This lab's RTX 4070 is neither."],
        tool="modelopt", action="modelopt", reader="modelopt",
        families=dict(llama=HERE, gemma3="yes, for FP8 and INT4 AWQ", gemma4="not in the list that was read"),
    ),
    entry(
        "exl3", "EXL3", "ExLlamaV3's own format. Any average size, such as 3.5 bits. For fast chat on one home GPU.",
        [way(f"b{b}".replace(".", "-"), f"{b} bits on average", b, note, b, gpu=True, whole=True, runs_on_gpu=True)
         for b, note in ((6, "Very small loss."), (5, "Small loss."), (4, "The usual choice."), (3, "Clear loss is likely."),
                         (2.5, "Expect a serious loss."))],
        "own", "NVIDIA RTX 20 or newer on Windows and Linux. AMD only on Linux.",
        "ExLlamaV3 1.7.6, the ready Windows build for PyTorch 2.10",
        [("ExLlamaV3", "https://github.com/turboderp-org/exllamav3"),
         ("Conversion guide", "https://github.com/turboderp-org/exllamav3/blob/master/doc/convert.md")],
        LAYOUT,
        ["Gemma 4 E2B and E4B are listed as unsupported by the tool. Larger Gemma 4 models are supported.",
         f"{SMOL} failed here: its row width of 576 does not fit the tool's blocks.",
         "The tool brings its own calibration texts."],
        action="exllamav3", reader="exl3", gpu=True,
        families={"llama": HERE, "gemma2": "yes", "gemma3": "yes", "gemma4": "yes, but not E2B and E4B", "gemma4_unified": "yes",
                  "gemma4:table": "no: the tool lists Gemma 4 E2B and E4B as unsupported"},
    ),
    entry(
        "exl2", "EXL2", "The older ExLlamaV2 format. The project is closed and points to EXL3.",
        [way("b4", "4 bits on average", 4, "Use EXL3 for new files.", calibration=True)],
        "elsewhere", "NVIDIA GPUs.", "exllamav2 0.3.2, last release July 2025",
        [("ExLlamaV2", "https://github.com/turboderp-org/exllamav2")], "Compare its answers in the program that runs it.",
        ["Archived by its author. Choose EXL3."], families=dict(gemma4="not checked"),
    ),
    entry(
        "torchao", "torchao", "PyTorch's own rounding. Stays a normal PyTorch model.",
        [
            way("int8", "INT8 weights", 8, "8-bit weights.", ["Int8WeightOnlyConfig", {}]),
            way("int8-dynamic", "INT8 weights and activations", 8, "Rounds the numbers inside the calculation too.",
                ["Int8DynamicActivationInt8WeightConfig", {}]),
            way("int4", "INT4 weights", 4, "4-bit weights. Needs a GPU, also to run.", ["Int4WeightOnlyConfig", {}],
                gpu=True, runs_on_gpu=True),
            way("fp8", "FP8 weights", 8, "8-bit floating point weights.", ["Float8WeightOnlyConfig", {}]),
        ],
        "own", "NVIDIA GPUs and CPU.", "torchao 0.18.0",
        [("torchao", "https://github.com/pytorch/ao"),
         ("Transformers guide", "https://huggingface.co/docs/transformers/quantization/torchao")], LAYOUT,
        ["INT4 fills every row up to a multiple of 1,024, so narrow models get larger files than expected."],
        action="torchao", reader="transformers", families=dict(llama=HERE),
    ),
    entry(
        "hqq", "HQQ", "Rounds in minutes without example texts, down to 1 bit.",
        [way(f"w{b}", f"{b}-bit", b, note, dict(nbits=b, group_size=64))
         for b, note in ((8, "Very small loss."), (4, "The usual choice."), (3, "Clear loss is likely."),
                         (2, "Expect a serious loss."), (1, "For research."))],
        "own", "NVIDIA GPUs. The CPU also worked here.", "hqq 0.2.8.post2",
        [("HQQ", "https://github.com/mobiusml/hqq/"),
         ("Transformers guide", "https://huggingface.co/docs/transformers/quantization/hqq")],
        "Read back with HQQ. Then the same-next-word test.",
        ["Transformers 5.27.1 describes HqqConfig but stopped here with 'not available yet'. HQQ is used directly.",
         "Saved as a PyTorch file (qmodel.pt), which can contain code. Only open files that you made yourself."],
        action="hqq", reader="hqq", families=dict(llama=HERE),
    ),
    entry(
        "autoround", "AutoRound", "Intel's method. Tunes every rounding step with a short training run.",
        [
            way("w4", "4-bit", 4, "The usual choice.", "W4A16", True),
            way("w8", "8-bit", 8, "Very small loss.", "W8A16", True),
            way("w3", "3-bit", 3, "Clear loss is likely.", "W3A16", True),
            way("w2", "2-bit", 2, "Expect a serious loss.", "W2A16", True),
        ],
        "own", "CPU, NVIDIA and Intel GPUs.", "auto-round 0.17.0", [("AutoRound", AUTOROUND)], LAYOUT,
        ["Slow without a GPU. It runs 200 tuning steps per layer unless you ask for fewer."],
        action="autoround", reader="transformers", families=dict(llama=HERE),
    ),
    entry(
        "aqlm", "AQLM", "Very small files at about 2 bits, built from shared code books.",
        [way("b2", "2-bit, 1x16", 2, "The setting from the project's own example.", calibration=True)],
        "elsewhere", "Made on Linux with large NVIDIA GPUs. Can run on smaller ones.", "The AQLM code from GitHub",
        [("AQLM", "https://github.com/Vahe1994/AQLM")], "Compare its answers with the scored tests.",
        ["The authors tested on A100 cards with 80 GB. A 7B model took about 1 day on one of them.",
         "Only Gemma 2B files are published. Newer Gemma models: not checked."],
        families=dict(gemma="yes", gemma4="not checked"),
    ),
    entry(
        "spqr", "SpQR", "Keeps the few most sensitive weights exact and rounds the rest.",
        [way("b4", "4-bit plus exact outliers", 4, "The project calls this near-lossless.", calibration=True)],
        "elsewhere", "Made on Linux with a large NVIDIA GPU.", "The SpQR code from GitHub",
        [("SpQR", "https://github.com/Vahe1994/SpQR")], "Compare its answers with the scored tests.",
        ["The authors tested on one A100 with 80 GB.", "Gemma 4: not checked."], families=dict(gemma4="not checked"),
    ),
    entry(
        "onnx", "ONNX for ONNX Runtime", "One graph file that ONNX Runtime runs from Windows, phones and web pages.",
        [
            way("int4-cpu", "INT4 for the CPU", 4, "4-bit weights.", ["int4", "cpu"], whole=True),
            way("int8-cpu", "INT8 for the CPU", 8, "8-bit weights.", ["int8", "cpu"], whole=True),
            way("int4-cuda", "INT4 for NVIDIA", 4, "4-bit weights for an NVIDIA GPU.", ["int4", "cuda"], whole=True,
                runs_here=False),
            way("int4-dml", "INT4 for DirectML", 4, "4-bit weights for any Windows GPU.", ["int4", "dml"], whole=True,
                runs_here=False),
            way("int4-webgpu", "INT4 for WebGPU", 4, "4-bit weights for the browser.", ["int4", "webgpu"], whole=True,
                runs_here=False),
        ],
        "own", "Any CPU, NVIDIA, Windows graphics, browsers.", "onnxruntime-genai 0.20.0",
        [("Model builder", "https://github.com/microsoft/onnxruntime-genai/tree/main/src/python/py/models")],
        "Size, words, template. Then the same-next-word test in ONNX Runtime.",
        ["The builder lists 'Gemma' without versions. Gemma 4: not checked.",
         "Files for a GPU or the browser are made here but only the CPU file can be measured here."],
        action="onnx_genai", reader="onnx", families=dict(llama=HERE, gemma4="not checked"),
    ),
    entry(
        "openvino", "OpenVINO", "Intel's format for its processors, graphics and NPUs.",
        [
            way("int4", "INT4", 4, "4-bit weights.", ["--weight-format", "int4"], whole=True),
            way("int8", "INT8", 8, "8-bit weights.", ["--weight-format", "int8"], whole=True),
            way("nf4", "NF4", 4, "4 bits, spaced for bell-shaped weights.", ["--weight-format", "nf4"], whole=True),
        ],
        "own", "Intel CPUs, graphics and NPUs. Other CPUs may work.", "optimum-intel 2.4.1 with OpenVINO",
        [("Export guide", "https://huggingface.co/docs/optimum-intel/openvino/export"),
         ("OpenVINO GenAI models", "https://github.com/openvinotoolkit/openvino.genai")],
        "Size, words, template. Then the same-next-word test in OpenVINO.",
        ["With a group size that does not fit the model, the tool leaves layers unrounded and only prints a warning. "
         "Seen here: 59% stayed unrounded. The lab now picks a size that fits.",
         "Gemma 4 is supported by OpenVINO GenAI. Its 12B page asks for Transformers 5.10.0 during export."],
        action="openvino", reader="openvino", families=dict(llama=HERE, gemma4="yes, exact versions not checked"),
    ),
    entry(
        "mlx", "MLX", "Apple's format for Macs with Apple chips.",
        [way("q4", "4-bit", 4, "The tool's default.", ["-q", "--q-bits", "4"], whole=True),
         way("q8", "8-bit", 8, "Very small loss.", ["-q", "--q-bits", "8"], whole=True)],
        "elsewhere", "Macs with Apple chips.", "A Mac and mlx-lm 0.32.2",
        [("mlx-lm", "https://github.com/ml-explore/mlx-lm"),
         ("Learned methods", "https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/LEARNED_QUANTS.md")],
        "The file can be read here: count, bits and broken numbers. Its answers only on the Mac.",
        ["AWQ, GPTQ and DWQ with calibration are separate commands of the same tool."], families=dict(gemma4="not checked"),
    ),
    entry(
        "coreml", "Core ML", "Apple's format for iPhone, iPad and Mac apps.",
        [way("int4", "INT4 in blocks of 32", 4, "4-bit weights, for the graphics chip of a Mac.", "int4", whole=True),
         way("int8", "INT8", 8, "8-bit weights.", "int8", whole=True)],
        "elsewhere", "Apple devices with macOS 15 or iOS 18 for INT4 blocks.", "A Mac (or Linux to convert) and coremltools 9.0",
        [("Quantization", "https://apple.github.io/coremltools/docs-guides/source/opt-quantization-api.html"),
         ("Apple's Llama example", "https://machinelearning.apple.com/research/core-ml-on-device-llama")],
        "Compare its answers on the Mac.",
        ["Apple's published example covers Llama. Every other family needs its own wrapper.",
         "The script follows Apple's first, simple version, which is slow because it has no cache."],
        families=dict(llama="yes", gemma4="no: Apple's example only covers Llama"),
    ),
    entry(
        "litert", "LiteRT", "Google's format for Android, iPhone, Raspberry Pi and the browser. Formerly TensorFlow Lite.",
        [way("wi8", "INT8 weights", 8, "The tool's default.", "dynamic_wi8_afp32", whole=True),
         way("wi4", "INT4 weights", 4, "4-bit weights.", "dynamic_wi4_afp32", whole=True)],
        "elsewhere", "Phones, small boards and computers with LiteRT-LM.", "Linux (WSL also is Linux) and litert-torch 0.12.0",
        [("Conversion guide", LITERT), ("LiteRT-LM", "https://github.com/google-ai-edge/LiteRT-LM")],
        "Run it with LiteRT-LM, which also has a Windows version, and compare its answers.",
        ["Converting needs Linux: one required package has no Windows version."],
        families=dict(llama="yes", gemma3="yes", gemma3n="yes", gemma4="yes"),
    ),
    entry(
        "qnn", "Qualcomm QNN", "For the NPU in Snapdragon phones and laptops.",
        [way("float", "No rounding", 16, "The guide says that weight-only rounding is not supported on this NPU.", "")],
        "elsewhere", "Snapdragon chips, for example SM8750.", "Linux, litert-torch 0.12.0 and Qualcomm's SDK",
        [("LiteRT for Qualcomm", LITERT), ("Qualcomm AI Hub models", "https://github.com/qualcomm/ai-hub-models")],
        "Run it on the device and compare its answers.",
        ["Qualcomm AI Hub lists ready versions of Gemma 4 E2B, E4B and 26B. Its service needs an account.",
         "Rounding for this chip needs 'static' ranges for weights and activations. A recipe for your own model: not checked."],
        families=dict(gemma4="yes, ready versions on AI Hub"),
    ),
    entry(
        "rkllm", "RKLLM", "For the NPU in Rockchip boards such as the RK3588.",
        [way("w8a8", "W8A8", 8, "The setting in Rockchip's own example.", "w8a8", True, whole=True),
         way("w4a16", "W4A16", 4, "4-bit weights. On the RK3588 since version 2.0.0.", "w4a16", True, whole=True)],
        "elsewhere", "RK3588, RK3576, RK3562 and RV1126B boards.",
        "Linux on a PC, Python 3.10 to 3.12 and RKLLM-Toolkit 2.0.0 from Rockchip's page",
        [("RKLLM", RKLLM)], "Run it on the board and compare its answers.",
        ["A file made with toolkit 1.x does not load in runtime 2.0.0."],
        families=dict(llama="yes", gemma2="yes", gemma3="yes", gemma3n="yes", gemma4="yes"),
    ),
    entry(
        "hailo", "Hailo HAR and HEF", "For Hailo NPUs. HAR is the working file on the PC, HEF is the file for the chip.",
        [way("official", "Ready model plus your LoRA", 4, "The only route for language models that Hailo supports."),
         way("community", "Community compiler", 4, "An experiment by one developer for the Hailo-10H.")],
        "elsewhere", "Language models: Hailo-10H. Nothing found that documents them for the Hailo-15H.",
        "Hailo account, Ubuntu 22.04 or 24.04, 16 GB memory (32 advised), Dataflow Compiler 5.x",
        [("Hailo staff answer, 25 June 2026",
          "https://community.hailo.ai/t/is-there-a-documented-flow-for-compiling-a-custom-fine-tuned-llm-to-the-hailo-10h-llm-pipeline/19497"),
         ("Hailo GenAI models", "https://github.com/hailo-ai/hailo_model_zoo_genai"),
         ("Compiler changes", "https://hailo.ai/docs/28933-hailo_dataflow_compiler_v5.2.0_sphinx-2/doc/changelog/changelog.html"),
         ("Community compiler", "https://github.com/l-nmch/hailo-10h-llm-compiler")],
        "Run it on the chip and compare its answers.",
        ["Hailo wrote in June 2026 that you cannot compile your own language model. You can add a LoRA to a supported one.",
         "Hailo publishes a ready Gemma 4 E2B for the Hailo-10H. A LoRA for that model: not checked. The only HAR for LoRA "
         "that was found is Qwen2 1.5B.",
         "hailo-ollama does not run LoRA adapters. Use Hailo's C++ or Python interface.",
         "Compiling a LoRA can need 64 GB of memory. The compiler version must match the HAR.",
         "The community compiler was tried by its author on a model of 25 million parameters. Longer answers still get worse."],
        families=dict(gemma4="ready E2B from Hailo only, not your own version"),
    ),
]  # fmt: skip
BY_ID = {f["id"]: f for f in FORMATS}

# Where the finished model will run, and what fits there. The first one is the usual choice.
TARGETS = [
    ("any", "Almost any computer", ["gguf"]),
    ("home", "One NVIDIA card at home", ["exl3", "gguf", "bitsandbytes", "gptq", "awq", "torchao", "hqq"]),
    ("server", "NVIDIA servers", ["compressed-tensors", "modelopt", "autoround"]),
    ("intel", "Intel processors, graphics, NPUs", ["openvino", "autoround", "gguf"]),
    ("windows", "Windows apps", ["onnx", "gguf"]),
    ("apple", "Mac, iPhone, iPad", ["mlx", "coreml", "gguf", "litert"]),
    ("phone", "Android and Snapdragon", ["litert", "qnn"]),
    ("board", "Small boards and NPUs", ["litert", "rkllm", "hailo"]),
    ("browser", "Web browser", ["onnx", "litert"]),
    ("study", "Only to compare methods", ["hqq", "torchao", "autoround", "gptq", "awq", "aqlm", "spqr", "exl2"]),
]  # fmt: skip

# What was made and measured here: the same next word as the original at 169 places in percent, the added
# loss, and where it was made. A model this small suffers more from 4 bits than a large one.
RESULTS = {
    ("gguf", "Q4_K_M"): (89.3, None, "CPU"),
    ("bitsandbytes", "nf4"): (71.0, 0.161, "GPU"),
    ("bitsandbytes", "fp4"): (64.5, 0.338, "GPU"),
    ("bitsandbytes", "int8"): (87.6, -0.008, "GPU"),
    ("gptq", "w4"): (73.4, 0.312, "GPU"),
    ("gptq", "w8"): (95.3, -0.001, "GPU"),
    ("gptq", "w3"): (40.2, 1.334, "GPU"),
    ("gptq", "rtn8"): (94.7, -0.010, "GPU"),
    ("gptq", "rtn4"): (63.3, 0.299, "GPU"),
    ("awq", "w4"): (69.2, 0.157, "GPU"),
    ("compressed-tensors", "w4a16-gptq"): (76.3, 0.144, "GPU"),
    ("compressed-tensors", "w4a16-awq"): (72.2, 0.233, "GPU"),
    ("compressed-tensors", "w4a16"): (68.0, 0.339, "GPU"),
    ("compressed-tensors", "w8a16"): (95.9, -0.011, "GPU"),
    ("compressed-tensors", "w8a8"): (81.1, 0.020, "GPU"),
    ("compressed-tensors", "fp8"): (90.5, -0.001, "GPU"),
    ("compressed-tensors", "nvfp4"): (68.6, 0.109, "GPU"),
    ("compressed-tensors", "mxfp4"): (45.6, 1.237, "GPU"),
    ("modelopt", "fp8"): (93.5, -0.010, "GPU"),
    ("modelopt", "int4-awq"): (65.7, 0.266, "GPU"),
    ("modelopt", "nvfp4"): (71.0, 0.113, "GPU"),
    ("modelopt", "int8-sq"): (87.0, 0.069, "GPU"),
    ("exl3", "b4"): (75.1, 0.015, "GPU"),
    ("torchao", "int8"): (91.7, -0.005, "GPU"),
    ("torchao", "int8-dynamic"): (83.4, -0.027, "GPU"),
    ("torchao", "int4"): (71.6, 0.157, "GPU"),
    ("torchao", "fp8"): (91.1, -0.001, "GPU"),
    ("hqq", "w8"): (95.3, -0.012, "GPU"),
    ("hqq", "w4"): (69.2, 0.383, "GPU"),
    ("hqq", "w3"): (27.8, 2.508, "GPU"),
    ("hqq", "w2"): (0.0, 8.526, "GPU"),
    ("hqq", "w1"): (0.0, 17.170, "GPU"),
    ("autoround", "w4"): (72.8, 0.066, "GPU"),
    ("autoround", "w8"): (94.1, -0.010, "GPU"),
    ("onnx", "int4-cpu"): (70.4, 0.454, "CPU"),
    ("onnx", "int8-cpu"): (94.1, -0.004, "CPU"),
    ("openvino", "int4"): (71.0, 0.350, "CPU"),
    ("openvino", "int8"): (92.9, -0.004, "CPU"),
    ("openvino", "nf4"): (69.2, 0.155, "CPU"),
}
MADE_ONLY = [("onnx", "int4-cuda"), ("onnx", "int4-dml"), ("onnx", "int4-webgpu")]  # Made here, never run.


def note_results():
    """Fill `tested` of every variation and format from the numbers above."""
    for one in FORMATS:
        model, done = "a tiny random model" if one["id"] == "exl3" else SMOL, []
        for v in one["variations"]:
            if result := RESULTS.get((one["id"], v["id"])):
                same, loss, device = result
                v["tested"] = f"Made on the {device} and measured here with {model}: {same:.0f}% the same next word"
                v["tested"] += "." if loss is None else f", {loss:+.2f} loss."
                done.append(v["name"])
            elif (one["id"], v["id"]) in MADE_ONLY:
                v["tested"] = f"Made here with {model}, but not run."
        one["tested"] = f"Made and measured here: {', '.join(done)}." if done else ""


note_results()
