"""Pipelines the UI can start. Each one is a form plus a fixed command, never free text.

Every setting explains itself: what it is, and what happens when it goes up or down.
"""

import json
import re
import sys

from . import folders, optimizations, resources, scope, store, techniques
from .download import CATALOG
from .export import PARTS, QUANTS
from .formats import catalog as formats
from .models import NAME, registry
from .operations import ONE_WIDTH, TARGETS
from .surgery import SWITCH, numbers


def field(name, label, kind="text", help="", **extra):
    return dict(name=name, label=label, kind=kind, help=help, **extra)


MODEL = field("model", "Model", "model", "The model to start from. It is only read. The result is always a new copy.",
              required=True)  # fmt: skip
OUT = field("out", "Name for the result", "text", "The new model or adapter gets a folder with this name inside the "
            "experiment. Use letters, numbers, - and _.", required=True, hint="For example e2b-lora-1")  # fmt: skip
REASON = field("reason", "Why are you making this?", "text",
               "Saved with the result, so you still know later why it exists.")  # fmt: skip
MUST = {**REASON, "required": True}
DATA = field("data", "Training examples", "data", "Questions with the exact answers you want the model to learn. "
             "Never use test questions here, or the score will mean nothing.", accepts=["training"], required=True)  # fmt: skip
CALIBRATION = field("data", "Calibration prompts", "data", "Typical prompts, without answers. The tool watches which "
                    "parts of the model they use and protects those.", accepts=["calibration", "training"])  # fmt: skip
TEXTS = "Example texts for this expert, at least 5. The router learns from them which words belong to it."


def expert(name, number, **extra):
    return [field(name, f"Expert {number}: model", "model", "Its feed-forward blocks become one expert in every layer. It "
                  "needs the same structure as the first model, such as another fine-tuned version of it.", **extra),
            field(f"{name}-data", f"Expert {number}: its texts", "data", TEXTS, accepts=["calibration", "training"], **extra)]  # fmt: skip


ONLY = field("only", "Only these layers", "text", "Leave empty to work on every layer. The Visualizer fills this in from "
             "the layers you select. Counted from 0.", hint="For example 3,7-9", advanced=True)  # fmt: skip
KEEP = field("keep", "Layers to protect", "text", "These layers keep more bits than the rest, so the most important ones "
             "lose less. A scan in the Visualizer shows which ones matter.", hint="For example 0,1,47", advanced=True)  # fmt: skip
DORA = field("dora", "Use DoRA", "flag", "Also learns how strong each weight group should be, not only its direction. "
             "Sometimes more accurate. Always slower and uses more memory.", advanced=True)  # fmt: skip
FORMAT = field("format", "Format", "choice", "Decides which program can run the result.", options=list(formats.BY_ID),
               notes={f["id"]: f["plain"] for f in formats.FORMATS}, required=True)  # fmt: skip
WAY = [FORMAT, field("variation", "Variation", "choice", "The number of bits and how they are chosen. Fewer bits make a "
                     "smaller file that loses more.", required=True,
                     options=sorted({v["id"] for f in formats.FORMATS for v in f["variations"]}))]  # fmt: skip
TUNING = [
    field("rank", "Rank", "number", "The size of the adapter. Higher can learn more but uses more memory and may "
          "memorize a small set. Lower is safer with little data. 8 to 16 is a common start.",
          default=8, min=1, max=256, step=1),
    field("targets", "Layers to adapt", "choice", "Which parts of each layer may change. attention: two attention "
          "parts, the smallest. all_attention: all four. all_linear: also the feed-forward part, which learns most and "
          "costs most.", options=list(TARGETS), default="attention"),
    field("epochs", "Passes over the data", "number", "How often the model sees every example (epochs). More passes learn "
          "the examples better. Too many make it repeat them instead of learning the pattern. Stop raising it when "
          "the validation loss goes up.", default=1, min=1, max=100, step=1),
    field("lr", "Learning rate", "number", "How far each step moves the weights. Too high makes answers unstable or "
          "broken. Too low learns nothing. 0.0001 to 0.0002 is a common start for adapters. Use about 0.00001 for full "
          "fine-tuning.", default=0.0001, min=1e-7, max=0.1, step="any"),
    field("accumulate", "Examples per step", "number", "How many examples are averaged before the weights move. "
          "Higher is smoother and does not use more memory, but gives fewer steps. 1 to 8 suits small sets.",
          default=1, min=1, max=256, step=1),
    field("validation", "Validation share", "number", "The part of your examples kept back to check for memorizing. "
          "0.1 keeps one in ten. 0 uses everything for training and gives no warning.",
          default=0.1, min=0, max=0.9, step="any"),
    field("keep-best", "Keep the best epoch", "flag", "Saves the epoch with the lowest validation loss instead of the "
          "last one. More epochs then cannot make the result worse by memorizing. Needs a validation share.",
          default=False),
    field("window", "Longest example, in tokens", "number", "A token is about three quarters of a word. Longer "
          "examples need more memory. The run stops if an example does not fit, so nothing is cut silently.",
          default=1024, min=64, max=8192, step=1),
    ONLY,
    field("alpha", "Adapter strength (alpha)", "number", "How strongly the adapter acts. 0 means twice the rank, "
          "which is a common setting. Higher acts like a higher learning rate.",
          default=0, min=0, max=1024, step=1, advanced=True),
    field("dropout", "Dropout", "number", "Randomly ignores part of the adapter while training, which reduces "
          "memorizing. 0.05 to 0.1 can help with small sets. 0 turns it off.",
          default=0, min=0, max=0.5, step="any", advanced=True),
    field("weight-decay", "Weight decay", "number", "Gently pulls weights back towards zero. Higher reduces "
          "memorizing but can hold back learning.", default=0.01, min=0, max=1, step="any", advanced=True),
    field("warmup", "Warm-up steps", "number", "Starts with small steps and grows to the full learning rate. Helps when "
          "training is unstable at the start.", default=0, min=0, max=10000, step=1, advanced=True),
    field("decay", "Slow down towards the end", "flag", "Lowers the learning rate during training, so the last steps "
          "are fine corrections.", advanced=True),
    field("seed", "Seed", "number", "Fixes every random choice. The same seed and data repeat the run closely. "
          "Change it to see how much of a result is luck.", default=42, min=0, max=2147483647, step=1, advanced=True),
]  # fmt: skip
ADAPTER_ONLY = {"rank", "targets", "alpha", "dropout", "only"}


def pipeline(id, name, group, summary, fields, fixed=(), gpu=True, module="operations", needs="", makes="", steps="",
             presets=()):  # fmt: skip
    """`needs` is the ability a model must have. `makes` says what appears afterwards."""
    return dict(id=id, name=name, group=group, summary=summary, fields=fields, fixed=list(fixed), gpu=gpu,
                module=module, needs=needs, makes=makes, steps=steps, presets=list(presets))  # fmt: skip


def preset(name, note, **values):
    return dict(name=name, note=note, values={k.replace("_", "-"): v for k, v in values.items()})


STARTS = [
    preset("Quick try", "Small and fast, to see if everything works.", rank=8, targets="attention", epochs=1),
    preset("Standard", "A reasonable first real run for 100 or more examples.", rank=16, targets="all_attention",
           epochs=3, lr=0.0001, accumulate=4, validation=0.1, dropout=0.05),
    preset("Learn more", "More capacity for a harder skill. Needs more memory and data.", rank=32,
           targets="all_linear", epochs=3, lr=0.0001, accumulate=4, validation=0.1, dropout=0.05),
]  # fmt: skip

PIPELINES = [
    pipeline(
        "benchmark", "Test a model", "Measure",
        "Ask a model every question in a set and score the answers.",
        [
            MODEL,
            field("precision", "Precision", "choice", "How many bits store each number of the model. bf16 is the "
                  "original. int8 and nf4 shrink it while loading, so it needs less memory but may answer a little "
                  "worse. gguf is for models that were already converted.",
                  options=["bf16", "int8", "nf4", "gguf"], default="bf16"),
            field("adapter", "Adapter", "adapter", "A trained add-on for this model. Leave it empty to test the plain "
                  "model."),
            field("set", "Question set", "set", "The questions and right answers to score with. They belong to this "
                  "experiment.", required=True),
            field("techniques", "Capabilities", "techniques", "What to add around the model for this test. Run once with "
                  "none to get the plain score, then with one, then with all."),
            field("allow-draft", "Allow answers no one has checked", "flag", "The score is marked as unreviewed "
                  "everywhere. Use it to try things out, not to prove them."),
            field("limit", "Longest answer, in tokens", "number", "Answers stop here. Too low cuts them off, which "
                  "counts as wrong. Too high only wastes time.", default=384, min=1, max=8000, step=1),
            field("temperature", "Temperature", "number", "0 always picks the most likely word, so a test can be "
                  "repeated. Higher adds chance. Keep 0 for comparisons.", default=0, min=0, max=2, step="any",
                  advanced=True),
            field("seed", "Seed", "number", "Only matters when the temperature is above 0.", default=42, min=0,
                  max=2147483647, step=1, advanced=True),
            field("off", "Parts switched off", "text", "Layers to skip during the test, such as layer:12,mlp:3. "
                  "PyTorch models only. The Visualizer fills this in for you.", advanced=True),
            field("optimizations", "Speed options", "optimizations", "Changes how the model runs, not what it knows.",
                  advanced=True),
            field("label", "Label", "text", "A short name to recognize this test by."),
            field("stage", "Stage", "text", "The stage this test belongs to. Filled in when you start it from a stage.",
                  advanced=True),
        ],
        ["run"], module="benchmark", makes="A test with every answer, under Tests.",
        steps="Load the model, ask each question, mark each answer, add up the scores.",
    ),
    pipeline("qlora", "Fine-tune (QLoRA)", "Train",
             "Train a small add-on (adapter) while the model itself stays compressed to 4 bits. Lowest memory use.",
             [MODEL, DATA, OUT, DORA, *TUNING, REASON], ["--precision", "nf4"], needs="train", presets=STARTS,
             makes="An adapter. The model does not change. Test the model with and without it.",
             steps="Load the model in 4 bits, freeze it, train the adapter on your examples, save the adapter."),
    pipeline("lora", "Fine-tune (LoRA)", "Train",
             "Train an adapter on the full-precision model. Slightly more exact than QLoRA, needs far more memory.",
             [MODEL, DATA, OUT, field("rslora", "Rank-stabilized scaling", "flag", "Keeps high ranks (32 and up) from "
              "becoming unstable. No use at low ranks.", advanced=True), *TUNING, REASON], needs="train",
             presets=STARTS, makes="An adapter.",
             steps="Load the model, freeze it, train the adapter on your examples, save the adapter."),
    pipeline("dora", "Fine-tune (DoRA)", "Train", "LoRA that also learns the strength of each weight group. Slower than LoRA.",
             [MODEL, DATA, OUT, *TUNING, REASON], needs="train", presets=STARTS, makes="An adapter.",
             steps="Load the model, freeze it, train the adapter and one strength for each row of weights, save the adapter."),
    pipeline("full", "Fine-tune every weight", "Train",
             "Change every weight. Needs several times the model's size in GPU memory, so only very small models fit here.",
             [MODEL, DATA, OUT, *(({**f, "default": 0.00001} if f["name"] == "lr" else f)
                                  for f in TUNING if f["name"] not in ADAPTER_ONLY), REASON],
             needs="train", makes="A new full-size model.", steps="Load the model, train all weights, save a new copy."),
    pipeline("distill", "Learn from a larger model (distillation)", "Train",
             "A larger model (the teacher) helps train a smaller one (the student).",
             [{**MODEL, "label": "Student: the model that learns", "help": "The smaller model. It is trained on your "
               "examples plus what the teacher adds. The original stays unchanged."},
              field("teacher", "Teacher: the model that knows more", "model", "The larger model. It only answers. "
                    "Nothing in it changes. Pick one that already does well on your questions.", required=True),
              field("transfer", "What the student learns from the teacher", "choice", "answers: the teacher writes "
                    "full answers, wrong ones are thrown away, and the student copies the rest. decisions: the student "
                    "learns from your answers plus how sure the teacher was of each outcome. That needs JSON answers "
                    "with one decision field.", options=["answers", "decisions"], default="answers"),
              field("field", "Decision field", "text", "Only for decisions: the name of the answer field that holds "
                    "the outcome.", default="decision", advanced=True),
              field("soft-weight", "Weight of the teacher's opinion", "number", "Only for decisions. Higher follows the "
                    "teacher more. Lower follows your answers more.", default=0.25, min=0, max=5, step="any",
                    advanced=True),
              field("teacher-precision", "Teacher precision", "choice", "nf4 fits larger teachers in memory. bf16 is "
                    "exact.", options=["nf4", "int8", "bf16"], default="nf4", advanced=True),
              field("precision", "Student precision", "choice", "nf4 trains on a compressed copy and needs the least "
                    "memory. bf16 is exact.", options=["nf4", "bf16"], default="nf4"),
              DATA, OUT, DORA, *TUNING, REASON],
             needs="train", presets=STARTS, makes="An adapter for the student.",
             steps="Load the teacher, collect its answers or preferences, unload it, then train the student."),
    pipeline("dpo", "Learn from preferences (DPO)", "Train",
             "Show the model a better and a worse answer to the same question, and it moves towards the better one.",
             [MODEL, {**DATA, "label": "Better and worse answers", "accepts": ["preferences"], "help": "Rows with a question, "
                      "a chosen and a rejected answer. Never use test questions here, or the score will mean nothing."},
              OUT, field("precision", "Precision while training", "choice", "nf4 trains on a compressed copy and needs the "
                         "least memory. bf16 is exact.", options=["nf4", "bf16"], default="nf4"),
              field("beta", "How firmly to stay close", "number", "Higher keeps the model nearer to how it answered before. "
                    "Lower lets it move further towards the better answers, and it may forget other things. 0.1 is "
                    "the common choice.", default=0.1, min=0.01, max=2, step="any"),
              *(({**f, "default": 0.00005} if f["name"] == "lr" else f) for f in TUNING), REASON],
             needs="train", makes="An adapter. Use it after ordinary training, to correct tone, caution or typical mistakes.",
             steps="Read both answers of every pair, note how likely the model finds them now, then train the adapter."),
    pipeline("combine", "Combine models into experts", "Train",
             "Build one model whose layers hold the feed-forward blocks of two to four models (mixture of experts). A router "
             "picks the experts for every word.",
             [{**MODEL, "label": "Expert 1: model", "help": "Works for Llama, Mistral and Qwen 3 models. "
               "Models that you trained from the same original fit best. Train them with Layers to adapt on all_linear."},
              field("data", "Expert 1: its texts", "data", TEXTS, accepts=["calibration", "training"], required=True),
              *expert("second", 2, required=True), *expert("third", 3), *expert("fourth", 4),
              field("per-word", "Experts used for every word", "number", "1 is the fastest and keeps the experts apart. 2 mixes "
                    "their answers, which is smoother.", default=1, min=1, max=4, step=1),
              field("shared", "Attention and the rest", "choice", "Only the feed-forward part has experts. Everything else "
                    "exists once. average: the mean of all models. first: taken from expert 1, which favors its subject.",
                    options=["average", "first"], default="average"),
              field("window", "Longest text, in tokens", "number", "Longer example texts are cut here.", default=1024, min=64,
                    max=8192, step=1, advanced=True),
              OUT, REASON],
             gpu=False, needs="quantize", makes="A new model as large as all its experts together, and how often its router "
             "found the right one. Test it against each expert alone.",
             steps="Read the example texts, train a small router for every layer, put the blocks of all models side by side, save a new copy."),
    pipeline("average", "Average models", "Train",
             "Take the mean of two to four models that were trained from the same original. The result is as small and fast "
             "as one of them.",
             [MODEL, field("second", "Second model", "model", "Trained from the same original as the first one. Averaging "
                           "unrelated models gives nonsense.", required=True),
              field("third", "Third model", "model", "Optional."), field("fourth", "Fourth model", "model", "Optional."),
              OUT, REASON],
             gpu=False, needs="quantize", makes="One new model. Test it on what each of them could do.",
             steps="Load one model after another, add up their weights, divide by the number of models, save a new copy."),
    pipeline("merge", "Merge an adapter", "Train", "Write a trained adapter into the model for good.",
             [MODEL, field("adapter", "Adapter", "adapter", "The adapter to build in.", required=True), OUT, REASON],
             gpu=False, needs="train", makes="A new full-size model that needs no adapter. It can then be converted.",
             steps="Load the model and adapter, add them together, save a new copy."),
    pipeline("prune", "Prune channels", "Shrink",
             "Remove the least used channels from the feed-forward part of every layer.",
             [MODEL, field("fraction", "Share to remove", "number", "0.05 removes 5%. Higher is smaller and faster but "
                           "loses more skill. Start at 0.05, test, then decide.", default=0.05, min=0.01, max=0.9,
                           step="any"),
              field("importance", "How to rank channels", "choice", "activation: measured while the model reads your "
                    "calibration prompts. weight: by the size of the numbers alone. Ranking by weight broke the 12B "
                    "model at 5% in an earlier check here.", options=["activation", "weight"], default="activation"),
              {**CALIBRATION, "help": CALIBRATION["help"] + " Needed when ranking by activation."},
              field("mask", "Rehearsal only", "flag", "Silences the same channels but keeps the size. Shows what the cut "
                    "would do before you make it."),
              field("window", "Longest prompt, in tokens", "number", "Longer calibration prompts are cut here.",
                    default=1024, min=64, max=8192, step=1, advanced=True),
              {**ONLY, "help": ONLY["help"] + " Needs the rehearsal, because a saved model has one width "
               "for all its layers."},
              OUT, MUST],
             needs="prune", makes="A smaller model and a list of every channel that was removed.",
             steps="Measure every channel, rank them, cut the lowest in every layer, save a new copy and a list of the cuts.",
             presets=[preset("Rehearse 5%", "No size change. Test this first.", fraction=0.05, mask=True),
                      preset("Cut 5%", "A careful first cut.", fraction=0.05, mask=False),
                      preset("Cut 15%", "Expect damage that needs training to repair.", fraction=0.15, mask=False)]),
    pipeline("drop-layers", "Remove layers", "Shrink",
             "Delete complete layers. Try them in the Visualizer first, where you can switch layers off and chat.",
             [MODEL, field("layers", "Layer numbers", "text", "Counted from 0, separated by commas. Middle layers often "
                           "matter less than the first and last ones, but measure it.", required=True,
                           hint="For example 20,21"), OUT, MUST],
             gpu=False, needs="remove_layers", makes="A smaller, faster model.",
             steps="Load the model, take the layers out, renumber the rest, save a new copy."),
    pipeline("trim-experts", "Remove unused experts", "Shrink",
             "For models with experts: keep the ones your texts use most in every layer, and remove the others.",
             [MODEL, {**CALIBRATION, "required": True},
              field("experts", "Experts to keep in every layer", "number", "Fewer is smaller. The speed stays about the same, because "
                    "a word uses the same number of experts as before. Measure the experts first, on the model's page.",
                    default=4, min=1, max=512, step=1, required=True),
              field("window", "Longest prompt, in tokens", "number", "Longer prompts are cut here.",
                    default=1024, min=64, max=8192, step=1, advanced=True),
              OUT, MUST],
             needs="trim_experts", makes="A smaller model and a list of every expert that was removed.",
             steps="Watch which experts your texts use, keep the most used ones, save a new copy."),
    pipeline("arrange", "Build a changed layer plan", "Shrink",
             "Make a model from the design you drew in the Visualizer: layers left out, moved, repeated, or taken from "
             "another model of the same shape.",
             [MODEL, field("design", "Layers in order", "text", "Numbers from the original, counted from 0. 0-11,13,12 "
                           "keeps the first twelve and swaps the next two. other@5 takes layer 5 of the model other. "
                           "The Visualizer writes this for you.", required=True, hint="For example 0-11,13,12,20-47"),
              field("off", "Parts to switch off", "text", "Numbered in the new order, such as mlp:3.", advanced=True),
              OUT, MUST],
             gpu=False, needs="remove_layers", makes="A new model with exactly these layers.",
             steps="Load the model, rebuild the list of layers, check that the shapes fit, save a new copy."),
    pipeline("silence", "Save switched-off parts", "Shrink",
             "Make the switches from the Visualizer permanent. The parts stay in the file but do nothing.",
             [MODEL, field("off", "Parts to switch off", "text", "Such as layer:12,attention:3,mlp:3. Works for models "
                           "whose layers cannot be deleted. The size and speed stay the same.", required=True,
                           hint="For example layer:12,mlp:3"), OUT, MUST],
             gpu=False, needs="silence", makes="A model of the same size that behaves like your preview.",
             steps="Load the model, set the output of each part to zero, save a new copy."),
    pipeline("quantize", "Quantize for PyTorch", "Shrink",
             "Save a copy with fewer bits per number (quantization) that still works in PyTorch.",
             [MODEL, field("precision", "Precision", "choice", "nf4: 4 bits, about a third of the size. int8: 8 bits, "
                           "about half, with less loss.", options=["nf4", "int8"], default="nf4"), KEEP, OUT, REASON],
             needs="quantize", makes="A smaller model for PyTorch.",
             steps="Load the model compressed, save it that way."),
    pipeline("gguf", "Quantize (GGUF)", "Shrink",
             "Store the model with fewer bits in one file for llama.cpp, the fastest way to run a model on this computer. "
             "While it works, it needs free disk space of about one and a half times the model.",
             [MODEL, field("quant", "How many bits for each number", "choice", "Fewer bits make a smaller, faster file that loses more "
                           "quality. Q4_K_M is the usual start. Test it against the original.",
                           options=list(QUANTS), notes=QUANTS, default="Q4_K_M"),
              {**CALIBRATION, "help": CALIBRATION["help"] + " Helps most below 5 bits."},
              field("embedding-type", "Word table precision", "choice", "Stores the word table with more bits than the "
                    "rest. Uses more space and can protect quality. Empty follows the number of bits above.",
                    options=["", *PARTS], default="", advanced=True),
              field("output-type", "Final layer precision", "choice", "The same for the last layer. It has no effect in "
                    "models that reuse the word table there.", options=["", *PARTS], default="", advanced=True),
              KEEP, field("keep-type", "Precision of protected layers", "choice", "Used for the layers above only.",
                          options=list(PARTS), default="Q8_0", advanced=True),
              OUT, REASON],
             needs="convert", makes="One .gguf file that runs in llama.cpp.",
             steps="Convert to a GGUF file with 16 bits, watch the calibration prompts if given, store the numbers with fewer bits, save the small file.",
             presets=[preset("Balanced", "About a third of the size.", quant="Q4_K_M"),
                      preset("Careful", "Larger, with very small loss.", quant="Q6_K"),
                      preset("Smallest worth trying", "Use calibration prompts and test carefully.", quant="IQ3_M")]),
    pipeline("format", "Quantize for another program", "Shrink",
             "Choose where the model will run, then the format, then the number of bits. Every known format is here: "
             "GPTQ, AWQ, vLLM, TensorRT-LLM, EXL3, OpenVINO, ONNX, Apple, phones, NPUs and more.",
             [MODEL, *WAY, {**CALIBRATION, "help": "Typical texts, without answers. The tool watches the model read them and "
                            "protects what matters. Only some variations need it. Never use test questions here."},
              OUT, REASON,
              field("iters", "Tuning steps per layer", "number", "AutoRound only. Fewer is faster and less exact.",
                    default=200, min=1, max=2000, step=1, advanced=True),
              field("rows", "Calibration rows", "number", "EXL3 only. It brings its own texts.", default=100, min=1,
                    max=1000, step=1, advanced=True)],
             ["make"], needs="convert", module="formats",
             makes="A compressed copy, checked against the original. You can chat with it and test it when its program runs here.",
             steps="Run the tool in its own environment, save the copy, compare the copy with the original."),
    pipeline("handover", "Folder for another computer", "Shrink",
             "For formats that need a Mac, Linux or an account with the maker. Writes the script, your calibration texts "
             "and the steps. Nothing is converted here.",
             [MODEL, *WAY, CALIBRATION, field("with-model", "Put a copy of the model in the folder", "flag",
                                              "Makes the folder as large as the model."), OUT],
             ["handover"], gpu=False, needs="convert", module="formats", makes="A folder in the experiment, under handovers. The script in it follows the tool's own pages and was not tried in this lab.",
             steps="Write the script from the tool's own pages, add your calibration texts, add the steps in words, save the folder."),
    pipeline("check", "Check a quantized copy", "Shrink",
             "Compares a copy with its original: files, layers, bits, words, answers. Works for every format.",
             [MODEL, field("data", "Your own texts", "data", "Used for the comparison instead of the lab's six short texts. "
                           "More texts give a better picture.", accepts=["calibration"]),
              field("quick", "Only read the files", "flag", "Takes seconds. Nothing is loaded and no answer is compared.")],
             ["verify"], needs="check", module="formats", makes="A list of checks on the page of the model.",
             steps="Read the files, run both models on the same texts, compare the next word at every place."),
    pipeline("install", "Install a format's tool", "Models", "Downloads one tool into its own folder, apart from the lab.",
             [FORMAT], ["install"], gpu=False, module="formats", makes="The tool, in runs/toolchains.",
             steps="Make a separate Python environment and install the exact versions that were tried here."),
    pipeline("look", "Measure the experts", "Look inside",
             "For models with experts: count how often each one is chosen while the model reads your texts.",
             [MODEL, {**CALIBRATION, "required": True},
              field("window", "Longest text, in tokens", "number", "Longer texts are cut here.", default=1024, min=64,
                    max=8192, step=1, advanced=True)],
             ["look"], needs="trim_experts", module="experts", makes="A picture of every expert, on the model's page.",
             steps="Read the texts, count the choices of every router."),
    pipeline("onnx", "Export a graph to look at", "Look inside",
             "Make an ONNX file that the graph viewer can open. It is for reading, not for chatting.",
             [MODEL, field("blocks", "First layers to export", "number", "A few layers show the structure and open "
                           "quickly. 0 exports the whole model with its real weights, which is very large.",
                           default=6, min=0, max=128, step=1), OUT, REASON],
             gpu=False, needs="convert", makes="An ONNX graph.", steps="Trace the model once and write its operations."),
    pipeline("download", "Download a model", "Models", "Fetch an original model from Hugging Face.",
             [field("catalog", "Known model", "choice", "One of the lab's own Gemma 4 models.",
                    options=["", *CATALOG], default=""),
              field("repo", "Model on Hugging Face", "text", "Owner and name, such as Qwen/Qwen3-0.6B."),
              field("name", "Local name", "text", "The folder name in models. Made for you when empty."),
              field("revision", "Exact version", "text", "Leave as main for the newest.", default="main", advanced=True)],
             ["download"], gpu=False, module="hub", makes="An original model, shared by every experiment.",
             steps="List the files, download each one, compare its size and checksum."),
    pipeline("move", "Move a model to another drive", "Models", "Copies the model, compares every byte, then removes the "
             "first copy.",
             [MODEL, field("to", "New place", "folder", "One of the model folders you added.", required=True)],
             ["move"], gpu=False, module="folders", makes="The same model in another folder. Experiments keep using it.",
             steps="Copy each file, compare it with the first one, remove the first one."),
    pipeline("protect", "Protect an original", "Models", "Writes down the checksum of every file and makes the files "
             "read-only. Started again later, it compares every byte.",
             [MODEL, field("unlock", "Make the files writable again", "flag", "Only needed before you delete or change "
                           "the files yourself.", default=False),
              field("accept", "These files are the new original", "flag", "Forget the old record. Use it when you "
                    "replaced the files on purpose. The publisher's checksum is still compared.", default=False)],
             ["protect"], gpu=False, module="originals", makes="A record in runs/originals. The model stays as it is.",
             steps="Read each file, compare it with the record and with the publisher's checksum, lock it."),
    pipeline("copy", "Make a full copy", "Models", "A complete second copy of an original inside this experiment. Other "
             "operations make their own copy, so this is only needed when you want to edit the files yourself.",
             [MODEL, OUT, REASON],
             ["copy"], gpu=False, module="originals", makes="A new model with the same weights.",
             steps="Copy each file and compare it with the original."),
]  # fmt: skip
BY_ID = {p["id"]: p for p in PIPELINES}


def catalog():
    return dict(pipelines=PIPELINES, optimizations=optimizations.listing(),
                splits=resources.SPLITS)  # fmt: skip


def sets_of(experiment):
    """The question sets of one experiment."""
    from .usecases import task_for

    if experiment.plugin:
        return [dict(id=s, name=f"{experiment.name}: {s}", split=s, count=None, reviewed=False)
                for s in task_for(experiment.id).splits()]  # fmt: skip
    return [dict(id=r.id, name=r.name, split=r.split, count=r.count, reviewed=bool(r.reviewed_by))
            for r in experiment.of("questions")]  # fmt: skip


def promise(name, values, models):
    """What a job will leave behind, so that a later job of the same plan can use it before it exists."""
    parent, out = models.get(values.get("model")), values.get("out")
    if not parent or not out:
        return None
    if name in ("lora", "qlora", "dora", "dpo", "distill"):
        return dict(parent, adapters=[*parent["adapters"], out])
    if name in ("arrange", "drop-layers", "silence", "prune", "merge", "full", "trim-experts"):
        return dict(parent, id=out, adapters=[], ready=True)
    if name == "quantize":
        return dict(parent, id=out, adapters=[], fixed=values.get("precision") or "nf4", can=["chat", "test", "switch", "check"])
    if name == "format":
        id = values.get("format")
        precision = values.get("variation") if values.get("variation") in ("nf4", "int8") and id == "bitsandbytes" else id
        return dict(parent, id=out, adapters=[], fixed=precision, can=["chat", "test", "check"], cannot={})
    if name == "gguf":
        return dict(parent, id=out, adapters=[], fixed="gguf", can=["chat", "test", "check"])
    return None


def command(name, values, experiment=None, promised=None):
    """Validate a submitted form and return the exact argument list to run. `promised` holds models
    that earlier jobs of the same plan will have made by then."""
    spec = BY_ID.get(name)
    if not spec:
        raise ValueError(f"Unknown pipeline: {name}")
    known = {f["name"] for f in spec["fields"]}
    if set(values) - known:
        raise ValueError("Unknown setting: " + ", ".join(sorted(set(values) - known)))
    if name in ("move", "protect", "install"):
        experiment = None
    elif name == "download":
        if bool(values.get("catalog")) == bool(values.get("repo")):
            raise ValueError("Choose one model to download")
    elif not experiment:
        raise ValueError("Choose or create an experiment first, so the result has a place to go")
    about = store.load(experiment) if experiment else None
    models = {m["id"]: m for m in registry()} | (promised or {})
    args = [sys.executable, "-u", "-m", f"lab.{spec['module']}"]
    args += [spec["id"]] if spec["module"] == "operations" else []
    args += spec["fixed"]
    if about and name != "download":
        args.append(f"--experiment={experiment}")
    if name == "prune" and values.get("only") and not values.get("mask"):
        raise ValueError(ONE_WIDTH)
    for f in spec["fields"]:
        key, kind, label = f["name"], f["kind"], f["label"]
        value = values.get(key, f.get("default"))
        if value in (None, "", False, []):
            if f.get("required"):
                raise ValueError(f"{label} is required")
            # Zero equals False, but it is a real choice for a number.
            if not (kind == "number" and value == 0 and value is not False):
                continue
        if kind == "flag":
            if value is not True:
                raise ValueError(f"{label} must be true or false")
            args.append(f"--{key}")
            continue
        if kind == "number":
            try:
                value = float(value)
            except (TypeError, ValueError):
                raise ValueError(f"{label} must be a number") from None
            if not f["min"] <= value <= f["max"]:
                raise ValueError(f"{label} must be from {f['min']} to {f['max']}")
            if f["step"] == 1 and not value.is_integer():
                raise ValueError(f"{label} must be a whole number")
            value = int(value) if value.is_integer() else value
        elif kind == "choice":
            allowed = f["options"]
        elif kind == "model":
            if about and value not in (promised or {}):
                scope.require(experiment, value)
            allowed = [m for m in models if models[m]["ready"]]
            if name == "benchmark":
                from .benchmark import controls

                allowed += controls(about)
            if value in models and models[value].get("guard") == "changed" and name != "protect":
                from . import originals

                originals.require(value)
            need = spec["needs"]
            if key == "model" and need and value in models and models[value]["ready"] and need not in models[value]["can"]:
                reason = (models[value].get("cannot") or {}).get(need) or REFUSED.get(need, "Choose an original model")
                raise ValueError(f"{value} cannot be used here. {reason}")
        elif kind == "folder":
            allowed = [p["path"] for p in folders.listing() if p["connected"]]
        elif kind == "adapter":
            scope.require(experiment, value, kind="adapters")
            allowed = models.get(values.get("model"), {}).get("adapters", [])
        elif kind == "data":
            found = about.resource(str(value))
            if found.kind not in f["accepts"]:
                raise ValueError(f"{label}: {found.name} is a {resources.KINDS[found.kind]['name'].lower()}")
            if store.digest(store.locate(about, found)) != found.sha256:
                raise ValueError(f"{found.name} was changed after it was added. Check it in, then try again")
            value = store.locate(about, found)
        elif kind == "set":
            allowed = [s["id"] for s in sets_of(about)]
        elif kind in ("techniques", "optimizations"):
            allowed = set(x["id"] for x in optimizations.listing())
            if kind == "techniques":
                from .usecases import task_for

                allowed = {x["id"] for x in techniques.listing(task_for(experiment).techniques())}
            if not isinstance(value, list) or set(value) - allowed:
                raise ValueError(f"Unknown entry in {label}")
            if kind == "techniques":
                from . import framework

                tested = models.get(values.get("model"))
                if stops := framework.conflicts(about, value, [tested] if tested else []):
                    raise ValueError(stops[0])
            args.append(f"--{key}={','.join(value)}")
            continue
        elif key in ("out", "name") and not re.fullmatch(NAME, str(value)):
            raise ValueError(f"{label}: use letters, numbers, - and _")
        elif key == "layers" and not re.fullmatch(r"\d+(,\d+)*", str(value)):
            raise ValueError(f"{label}: use numbers separated by commas")
        elif key in ("only", "keep"):
            numbers(value, (models.get(values.get("model")) or {}).get("layers") if values.get("model") not in (promised or {}) else None)
        elif key == "design":
            from . import workbench

            order = workbench.parse(value)
            scope.require(experiment, *{donor for donor, _ in order if donor not in (promised or {})})
            if values["model"] not in (promised or {}):
                workbench.check(values["model"], order)
        elif key == "off" and any(not re.fullmatch(SWITCH, x) for x in str(value).split(",")):
            raise ValueError(f"{label}: write parts such as layer:12,attention:3,mlp:3")
        if kind in ("choice", "model", "adapter", "set", "folder") and value not in allowed:
            raise ValueError(f"{label}: {value} is not available")
        # One token per option, so a value can never be read as another option.
        text = str(value)
        if len(text) > 4000:
            raise ValueError(f"{label} is too long")
        args.append(f"--{key}={text}")
    if name == "trim-experts" and values["experts"] >= models[values["model"]]["experts"]:
        raise ValueError(f"This model has {models[values['model']]['experts']} experts in every layer. Keep fewer")
    if name == "average":
        from . import experts

        chosen = [values[k] for k in ("model", "second", "third", "fourth") if values.get(k)]
        if not set(chosen) & set(promised or {}):
            experts.alike(chosen)
    if name == "combine":
        from . import experts

        chosen = [values["model"], *(values[k] for k in ("second", "third", "fourth") if values.get(k))]
        if any(values.get(k) and not values.get(f"{k}-data") for k in ("third", "fourth")):
            raise ValueError("Every expert needs its own example texts")
        if values.get("per-word", 1) > len(chosen):
            raise ValueError("A word cannot use more experts than there are")
        if not set(chosen) & set(promised or {}):
            experts.fits(chosen)
    if name in ("format", "handover"):
        from .formats import choose, find, work

        if name == "format":
            work.fits(values["format"], values["variation"], values["model"], values.get("data"))
        choose(find(values["format"]), values["variation"])
    return spec, args


REFUSED = dict(
    train="Training needs an original or merged model that is not compressed.",
    prune="Pruning needs a model that is not compressed.",
    trim_experts="It has no experts, or it is compressed.",
    silence="This needs a model that is not compressed.",
    quantize="It is already compressed.",
    check="Only a compressed copy that was made in this lab can be compared with its original.",
    convert="It is already converted or compressed.",
    remove_layers="Its layers share information with each other, so one cannot be deleted. Use the switches in the "
    "Visualizer, or prune channels.",
)


def skeleton(name):
    """The settings of a pipeline as JSON, with every default filled in."""
    return json.dumps({f["name"]: f.get("default", False if f["kind"] == "flag" else "")
                       for f in BY_ID[name]["fields"]}, indent=2)  # fmt: skip
