"""The written explanation of every pipeline, for the page, for the documentation file and for agents.

    ./start.sh manual            write docs/guides/PIPELINES.md again after a change here or in pipelines.py
    ./start.sh manual --check    fail when that file is out of date

Settings, their limits and their help come from `pipelines.py`. What is written here is the part a form
cannot say: what a pipeline is for, what happens inside the model, and how it can go wrong.
"""

import argparse

from . import pipelines
from .paths import ROOT

FILE = ROOT / "docs" / "guides" / "PIPELINES.md"

# What a person wants to do, in the order of the page. `ways` are the pipelines that can do it.
TASKS = [
    dict(id="quantize", group="Make it smaller or faster", name="Quantize", picture="quantize",
         what="Store every number of the model with fewer bits. The model keeps all its layers, but its file becomes much smaller and it needs less memory.",
         ways=[("gguf", "For this computer (GGUF file)", "The usual choice. The result runs in llama.cpp, which this lab uses for chat and tests, and which is the fastest way to run a model here."),
               ("quantize", "For PyTorch", "Choose this when you want to keep working on the model with Python, for example to switch layers off while it is quantized."),
               ("format", "For another program", "Choose this when the model will run somewhere else, for example in vLLM, on a phone or on an Apple computer."),
               ("handover", "On another computer", "Some formats can only be made on a Mac, on Linux or with an account of the maker. This prepares a folder with everything needed there.")]),
    dict(id="prune", group="Make it smaller or faster", name="Prune channels", picture="prune",
         what="Remove the weakest channels from every layer. A channel is the closest thing a model has to a neuron. The model becomes narrower, smaller and faster.",
         ways=[("prune", "Prune channels", "")]),
    dict(id="drop-layers", group="Make it smaller or faster", name="Remove layers", picture="layers",
         what="Take complete layers out of the model. Every word then passes through fewer steps, so the model is smaller and faster.",
         ways=[("drop-layers", "Remove layers", "")]),
    dict(id="trim-experts", group="Make it smaller or faster", name="Remove unused experts", picture="experts",
         what="Only for models that are built from experts, which are parts that take turns. It keeps the experts your texts use and removes the others.",
         ways=[("trim-experts", "Remove unused experts", "")]),
    dict(id="finetune", group="Teach it something", name="Fine-tune with examples", picture="adapter",
         what="Show the model questions with their right answers until it gives such answers itself. Use it to teach a task, a format or a way of answering.",
         ways=[("qlora", "QLoRA: needs the least memory", "The model is loaded in 4 bits and stays unchanged. Only a small add-on learns. Start with this one."),
               ("lora", "LoRA: a little more exact", "The same add-on, trained beside the model in full precision. It needs about three times the memory of QLoRA."),
               ("dora", "DoRA: learns a little more", "LoRA that also learns how strong each group of numbers should be. It is slower than LoRA."),
               ("full", "Full: every number may change", "No add-on. The whole model is trained. This needs several times the size of the model in graphics memory, so only very small models fit.")]),
    dict(id="distill", group="Teach it something", name="Learn from a larger model", picture="distill",
         what="A larger model, the teacher, answers your questions. The smaller model, the student, learns from those answers. This is called distillation.",
         ways=[("distill", "Learn from a larger model", "")]),
    dict(id="dpo", group="Teach it something", name="Learn which answer is better", picture="prefer",
         what="Show the model two answers to the same question, a better and a worse one. It moves towards the better one. This is called preference training, or DPO.",
         ways=[("dpo", "Learn which answer is better", "")]),
    dict(id="merge", group="Combine", name="Build an add-on into the model", picture="merge",
         what="Training makes a small add-on, called an adapter. This writes it into the model for good, so that the result is one complete model which can then be quantized.",
         ways=[("merge", "Build an add-on into the model", "")]),
    dict(id="average", group="Combine", name="Average several models", picture="average",
         what="Take the mean of two to four models that were trained from the same original. The result is as small and as fast as one of them.",
         ways=[("average", "Average several models", "")]),
    dict(id="combine", group="Combine", name="Put several models side by side", picture="combine",
         what="Build one model that holds the feed-forward parts of two to four models as experts. For every word, a small router chooses which expert works on it.",
         ways=[("combine", "Put several models side by side", "")]),
    dict(id="arrange", group="Build what you drew in the Visualizer", name="Build a changed layer plan", picture="arrange",
         what="Make a real model from a plan you drew in the Visualizer: layers left out, moved, used twice, or taken from another model of the same shape.",
         ways=[("arrange", "Build a changed layer plan", "")]),
    dict(id="silence", group="Build what you drew in the Visualizer", name="Save switched-off parts", picture="silence",
         what="Make parts that you switched off in the Visualizer stay off. The model keeps its size, and the parts do nothing any more.",
         ways=[("silence", "Save switched-off parts", "")]),
    dict(id="check", group="Check and look", name="Check a quantized copy", picture="check",
         what="Compare a quantized copy with the model it was made from: files, layers, bits, and the next word at many places in a text.",
         ways=[("check", "Check a quantized copy", "")]),
    dict(id="look", group="Check and look", name="Measure the experts", picture="experts",
         what="Only for models that are built from experts. It counts how often each expert is chosen while the model reads your texts.",
         ways=[("look", "Measure the experts", "")]),
    dict(id="onnx", group="Check and look", name="Draw the full calculation", picture="graph",
         what="Export the calculation of the model as an ONNX file, which the graph viewer can open. It is for looking, not for chatting.",
         ways=[("onnx", "Draw the full calculation", "")]),
]  # fmt: skip

# use: when it is right. avoid: when it is not. inside: what changes in the model. helps, costs, fails: the result.
# example: one real use in words. after: what to do next.
ABOUT = dict(
    gguf=dict(
        use="You want to chat with the model or test it on this computer, and it should be small and fast. It is also the right last step after training.",
        avoid="You still want to train, prune or rebuild the model. Do that first, because a GGUF file cannot be changed afterwards.",
        inside="A model is a long list of numbers, normally stored with 16 bits each. The pipeline first writes the model as one 16-bit GGUF file. Then it rounds small groups of numbers to fewer bits. Some parts keep more bits than others, because mistakes there do more harm. If you give it calibration prompts, it first watches which numbers those prompts use and rounds them more carefully.",
        helps="At 4 bits the file has about a third of the size. In an earlier test in this lab, Gemma 4 E4B went from 15.99 to 5.34 GB and from 10 to 62 tokens per second.",
        costs="Rounding makes every number a little wrong. At 8 or 6 bits this is hard to notice. Below 4 bits answers often get clearly worse.",
        fails="The drive has too little space for the 16-bit file that is made on the way. The lab stops before it starts when that is the case. A family that llama.cpp does not know cannot be converted.",
        example="You trained a model and built the add-on into it. Now you choose Q4_K_M, give it 100 typical prompts as calibration, and get a file that runs quickly in Chat.",
        after="Use 'Check a quantized copy'. Then test the copy and the model it came from on the same questions, and compare the two scores."),
    quantize=dict(
        use="You want to save memory but keep working in Python, for example to switch layers off or to run it beside other PyTorch code.",
        avoid="Speed is what you want. A GGUF file is normally faster on this computer.",
        inside="The model is loaded with the bitsandbytes library, which stores the large tables with 4 bits (nf4) or 8 bits (int8). It is then saved in that form. Layers that you protect stay at 16 bits.",
        helps="Needs about a third of the memory at 4 bits, and a little more than half at 8 bits.",
        costs="A small loss of exactness. The result cannot be trained, pruned or converted again.",
        fails="The quantized model does not fit on the graphics card, because it is loaded there to be saved.",
        example="A model needs 9 GB in 16 bits. With nf4 it fits beside another program on a 12 GB card.",
        after="Test it on the same questions as the 16-bit model."),
    format=dict(
        use="You know which program or device will run the model later, and it does not read GGUF files.",
        avoid="You only want to use the model here. Then GGUF is simpler.",
        inside="Every format has its own tool. The lab runs that tool in a separate environment, so that it cannot disturb the lab. The tool reads the model, rounds its numbers in the way of that format and writes a new folder. The lab then compares the copy with the original.",
        helps="The model runs in the program you need, often with a speed that was tuned for that hardware.",
        costs="Each tool has to be installed once. Some need calibration texts, and some take long.",
        fails="The tool is not installed yet, or the format does not know this family of models. Both are shown before you start.",
        example="Your company runs vLLM on a server. You choose vLLM, then AWQ with 4 bits, and get a folder that vLLM can load.",
        after="Read the result of the check. Then test the copy in the program where it will really run."),
    handover=dict(
        use="The format you need can only be made on a Mac, on Linux, or with an account of the maker.",
        avoid="The format is marked 'ready' here. Then make it here directly.",
        inside="Nothing is converted. The lab writes a folder with a script, your calibration texts and the steps in words. You can add a copy of the model.",
        helps="The person at the other computer has everything in one place, with the exact settings you chose.",
        costs="With a copy of the model inside, the folder is as large as the model.",
        fails="The folder is taken to a computer that does not have the hardware the format needs.",
        example="You want the model on an iPhone. You make the folder here, copy it to a Mac and run the script there.",
        after="Bring the finished model back, add its folder on the Models page, and test it."),
    prune=dict(
        use="The model is too large or too slow, and your task needs only a part of what it knows.",
        avoid="You have no questions to test with. A cut can remove knowledge you need, and only a test shows that.",
        inside="Each layer has a feed-forward part with thousands of channels. The pipeline gives every channel a score. By activation, the score says how strongly the channel reacts while the model reads your prompts. By weight, it only says how large its numbers are. The channels with the lowest scores are taken out of all three tables they belong to, in every layer. A rehearsal sets them to zero and keeps the size, so you can first see what the cut does.",
        helps="A smaller file, less memory and less work for every word.",
        costs="Some knowledge or skill is lost. Training a little afterwards often repairs a part of it.",
        fails="Ranking by weight alone removed channels that were needed: it broke a 12B model at 5% in an earlier check here. Use prompts that look like your real work.",
        example="You rehearse a cut of 5% with 200 typical prompts, test it, and see the same score. Then you make the real cut.",
        after="Test the rehearsal first. Make the real cut only when the score holds, and test again."),
    **{"drop-layers": dict(
        use="A measurement in the Visualizer showed that some layers hardly change the answers.",
        avoid="The model shares information between its layers, as Gemma 4 E2B and E4B do. The lab then refuses and says so. Switch the layers off or prune channels instead.",
        inside="The layers you name are deleted and the others are numbered again from zero. The lab compares the result with an empty model of the same settings, to be sure it can be loaded again.",
        helps="Less memory, and every word is faster, because it passes through fewer layers.",
        costs="Each layer does something. Scores often hold for the first few layers and then fall suddenly.",
        fails="The first layers or the last one are removed. Published tests found that this breaks a model.",
        example="In a 48-layer model, the measurement shows that layers 30 and 31 change almost nothing. You remove both.",
        after="Test the new model against the old one on the same questions."),
       "trim-experts": dict(
        use="The model is built from experts, and your texts cover only some subjects.",
        avoid="The model has no experts. The lab then refuses. It also makes no sense when you need the model for everything.",
        inside="The model reads your texts, and the lab counts how often each expert is chosen in each layer. The ones used most stay. The others are deleted, and the router is made smaller to fit.",
        helps="A much smaller file and less memory.",
        costs="The speed stays about the same, because a word still uses the same number of experts. Subjects that were not in your texts get worse.",
        fails="The texts do not cover everything you later ask.",
        example="A model has 60 experts in each layer. Your support texts use 20 of them. You keep 24, to be safe.",
        after="Test it on your questions, and on a few about other subjects, to see what was lost.")},
    qlora=dict(
        use="You want to teach the model a task and the memory of one normal graphics card has to be enough. This is the best first choice.",
        avoid="You only want the model to know new facts that change often. A knowledge graph or document lookup is better for that.",
        inside="The model is loaded with 4 bits for each number and frozen, so it cannot change. Beside chosen tables in its layers, two small new tables are added. Together they are called an adapter. The model reads your examples, the lab measures how far its answer is from the right one, and only the adapter is corrected. This repeats for every example and every pass.",
        helps="The model learns your format and your way of deciding. The add-on is small, often well below 1% of the size of the model, and can be switched off at any time.",
        costs="Training takes time. It is a little less exact than LoRA, because the model beside it is rounded.",
        fails="Too few examples, or too many passes: the model then repeats the examples by heart and does not learn the pattern. You see this when the validation loss rises again.",
        example="You have 500 questions with right answers as JSON. You train with rank 16 and 3 passes, and keep one example in ten back to check for memorizing.",
        after="Test the model with and without the add-on on questions that were never in the training data."),
    lora=dict(
        use="The model is small enough to be trained in full precision, or QLoRA gave a good result and you want a slightly better one.",
        avoid="The model fills most of your graphics memory already. Then use QLoRA.",
        inside="The same as QLoRA, but the frozen model stays at 16 bits for each number. The adapter is corrected against exact values.",
        helps="A little more exact than QLoRA, and often faster for each step.",
        costs="Needs about three times the memory of QLoRA for the model itself.",
        fails="The graphics card runs out of memory. Use QLoRA, shorter examples or a lower rank.",
        example="You train a model of 600 million numbers, which easily fits in 16 bits.",
        after="Test the model with and without the add-on on new questions."),
    dora=dict(
        use="LoRA worked, but it did not learn enough, and you have time for a slower run.",
        avoid="You have not tried LoRA or QLoRA yet. Start there.",
        inside="Like LoRA, with one more learned number for every row of the tables it changes. That number sets how strong the row is, while the adapter sets its direction.",
        helps="Sometimes a better score with the same rank.",
        costs="Every step is slower and needs more memory.",
        fails="For the same reasons as LoRA.",
        example="LoRA with rank 16 reached 88%. You repeat the same run with DoRA and compare the two tests.",
        after="Compare it with the LoRA result on the same questions. Keep the simpler one when they are equal."),
    full=dict(
        use="The model is very small and has to change a lot.",
        avoid="Almost always with larger models. Use QLoRA instead.",
        inside="Nothing is frozen. Every number of the model is corrected a little at every step. The result is a complete new model.",
        helps="The model can change more than with an adapter.",
        costs="Needs several times the size of the model in graphics memory. The result is as large as the original.",
        fails="The model forgets other skills, because every number may change. The learning rate must be low.",
        example="A model with 600 million numbers learns one narrow task from 5,000 examples.",
        after="Test your task, and also some general questions, to see what it forgot."),
    distill=dict(
        use="A large model already does your task well, but it is too large or too slow for daily use.",
        avoid="The teacher makes the same mistakes as the student. It can only pass on what it knows. Also check that the licence of the teacher allows it.",
        inside="The teacher is loaded and answers your examples. Answers that differ from your right answer are thrown away. Then the teacher is unloaded, and the student is trained on what is left, with an adapter as in QLoRA. With the choice 'decisions', the student also learns how sure the teacher was of each outcome.",
        helps="A small model that behaves much more like the large one on your task.",
        costs="Two models run one after the other, so it takes longer than normal training.",
        fails="The teacher gives no answer that matches yours. The run then stops and says so.",
        example="Gemma 4 12B answers 800 of your questions. Gemma 4 E2B learns from the answers that were right.",
        after="Test teacher and student on the same new questions. The gap between them is what was lost."),
    dpo=dict(
        use="The model already knows the task, but its answers have a typical fault: too long, too careless, or the wrong tone.",
        avoid="The model does not know the task yet. Teach that first with fine-tuning.",
        inside="For each pair, the lab first notes how likely the model finds both answers. Then it trains an adapter so that the better answer becomes more likely than the worse one, without moving too far from how the model answered before. The loss starts near 0.69, which means no preference. Lower is better.",
        helps="Corrects habits that are hard to describe with a single right answer.",
        costs="You need pairs of answers, and someone has to decide which one is better.",
        fails="The two answers of a pair differ in length more than in quality. The model then learns to write longer or shorter.",
        example="The model approves cases although a fact is missing. You give it 300 pairs, where the better answer asks for the missing fact.",
        after="Test the fault you wanted to correct, and the normal task, which must not get worse."),
    merge=dict(
        use="A trained add-on passed its test, and you want to quantize the model, give it away, or prune it.",
        avoid="You still compare several add-ons. Keep them apart, because you can then switch between them.",
        inside="The two small tables of the adapter are multiplied with each other. The result has the same shape as the table in the model and is added to it. Nothing new is learned.",
        helps="One complete model that needs no add-on, runs at normal speed and can be converted.",
        costs="A full copy of the model on the drive.",
        fails="The add-on was made for another model. The lab only offers the ones that fit.",
        example="The add-on reached your target. You build it in, and then quantize the result to 4 bits.",
        after="Test the merged model once. Its score should be the same as with the add-on."),
    average=dict(
        use="You trained the same original several times, for different subjects, and want one model that can do a little of everything.",
        avoid="The models do not come from the same original. Their numbers then mean different things, and the mean is nonsense.",
        inside="All numbers of the models are added up, place by place, and divided by the number of models.",
        helps="One model instead of several, with the size and speed of one.",
        costs="It is often weaker in each subject than the model that was trained for it.",
        fails="The models were trained too far apart. The lab checks that the structure is the same, but cannot see this.",
        example="One copy learned contracts and another learned invoices. You average both.",
        after="Test it on the questions of every subject."),
    combine=dict(
        use="You have models trained for clearly different subjects, and the size of the result does not matter much.",
        avoid="You need a small model. The result is as large as the feed-forward parts of all models together.",
        inside="The feed-forward parts of all models are placed side by side in every layer. The lab reads your example texts and trains a small router for each layer, which learns from the words which expert should work. Attention and everything else exist only once.",
        helps="Each subject keeps its own expert, and every word still uses only one or two of them.",
        costs="A large file. Works for Llama, Mistral and Qwen 3 models.",
        fails="The example texts of two subjects look alike, so the router cannot tell them apart. The result shows how often it chose the right one.",
        example="A model for English contracts and one for medical notes become one model.",
        after="Test it against each single model on that model's own subject."),
    arrange=dict(
        use="You changed the layers in the Visualizer, and the measurement there looked good.",
        avoid="The model shares information between its layers. The Visualizer then does not offer it.",
        inside="The model is rebuilt from your list. A layer that is used twice is saved twice. Layers of another model are copied in. Then the shapes are checked against an empty model with the same settings.",
        helps="A real model that you can test, train and quantize, made from a drawing.",
        costs="A new full-size copy. Moving layers does not make a model smaller. Leaving them out does.",
        fails="Layers of another model do not fit in shape. The lab refuses before it starts.",
        example="The plan 0-11,13,12,20-47 swaps layers 12 and 13 and leaves out layers 14 to 19.",
        after="Measure it in the Visualizer, then test it on your questions."),
    silence=dict(
        use="You want to try for longer how the model works without certain parts, or its layers cannot be deleted.",
        avoid="You want a smaller or faster model. This changes neither.",
        inside="The last table of each part is filled with zeros. The part still runs, but it adds nothing to the text.",
        helps="You can test and share exactly the model that you previewed.",
        costs="None in speed or size, and a full copy on the drive.",
        fails="A part that mattered is off. Test before you trust it.",
        example="You switch off the feed-forward part of layer 12 and save that as a model of its own.",
        after="Test it against the original. If the score holds, try a real cut."),
    check=dict(
        use="Always after quantizing, before you spend time on a long test.",
        avoid="Never harmful. It does not replace a test on your questions.",
        inside="The lab compares the files, the number of layers and the bits of each tensor. Then both models read the same texts, and the lab counts how often they choose the same next word.",
        helps="Finds a broken conversion within a short time.",
        costs="Both models are loaded, one after the other.",
        fails="The model it was made from is not on this computer any more.",
        example="The copy picks the same next word in 97% of the places. That is a good sign, so you start the test.",
        after="Look at the points marked for your eyes. Then run a test with both models."),
    look=dict(
        use="Before you remove experts, to see which ones your texts use.",
        avoid="The model has no experts.",
        inside="The model reads your texts. The lab counts the choices of the router in every layer. Nothing is changed.",
        helps="Shows whether a few experts do most of the work, or all of them share it.",
        costs="The time to read your texts once.",
        fails="The texts are not typical, so the count is not either.",
        example="You give it 100 support questions and see that 20 of 60 experts do nine tenths of the work.",
        after="Open the model's page to see the count. Then decide how many experts to keep."),
    onnx=dict(
        use="You want to see every single step of the calculation, for example to explain the model or to look for a fault in an export.",
        avoid="You want to see layers, heads and channels. The Visualizer shows those directly.",
        inside="The first layers are written as a graph of basic operations such as multiply and add. The model is not changed.",
        helps="Shows the exact order of all operations, also for people who use other tools.",
        costs="The whole model as a graph is very large. A few layers are enough to see the structure.",
        fails="A very new family uses an operation that the exporter does not know.",
        example="You export the first two layers and open them in the graph viewer.",
        after="Open the result from its page under Models."),
)  # fmt: skip

PARTS = [("use", "Use it when"), ("avoid", "Do not use it when"), ("inside", "What happens inside"), ("helps", "What you gain"),
         ("costs", "What it costs"), ("fails", "How it can go wrong"), ("example", "Example"), ("after", "What to do next")]  # fmt: skip

WORDS = [
    ("Model", "A file with many numbers, in layers. It reads text and works out the next word."),
    ("Original", "A model that was downloaded. The lab never changes it. Every pipeline writes a new copy."),
    ("Layer", "One step of a model. A word passes through all layers, one after another."),
    ("Attention", "The part of a layer that decides which earlier words matter for this one."),
    ("Feed-forward", "The part of a layer that works on what attention found. It is made of channels."),
    ("Channel", "One row of numbers in the feed-forward part. The closest thing a model has to a neuron."),
    ("Bits", "How exactly each number is stored. 16 bits is the normal form. 4 bits needs a quarter of the space and is less exact."),
    ("Quantize", "Store the numbers with fewer bits. Also called compressing."),
    ("Adapter", "A small add-on made by training. It changes the model while it is attached, and can be taken off again."),
    ("Calibration prompts", "Typical texts without answers. A tool watches which parts of the model they use, and protects those."),
    ("Token", "A piece of text, about three quarters of a word. Models read and write tokens."),
    ("Validation loss", "How far the model is from the right answers on examples it does not learn from. Lower is better. When it rises again, the model has started to learn by heart."),
    ("Queue", "The list of waiting work. One model job runs at a time, because each needs the graphics card."),
]  # fmt: skip

INTRO = """A **pipeline** is one piece of work that turns a model into a new model, or measures it. You choose a model, choose what
to do with it, and press Start. The lab does the work in the background and puts the result into your experiment.
The model you started from is only read, and never changed.

## How the page works

The page has four parts, so that each one shows only what you need at that moment.

| Part | What you do there |
|---|---|
| **Set up** | Choose the work, fill in its settings, give the result a name, and start it. Four steps, one after another. |
| **Running work** | See what is waiting, running, finished or failed. Stop it, read its log, start it again, or open the result. |
| **Model versions** | See every version of your models as a family tree: what was made from what, how, and how it scored. Rename a version, or continue from it. |
| **How it works** | This documentation. |

### One model for everything

The model at the top of the page is the one you work on. Every pipeline uses it, and there is no second place to choose it.
When a new version is ready, press **Work on this** in Model versions. It then becomes the model at the top, and you can apply the next
pipeline to it. This is how you build a chain, for example: fine-tune, build the add-on in, quantize, test.

### The four steps of Set up

1. **Choose the work.** Every card says what it does. Work that this model cannot do stays visible and says why.
2. **Settings.** The normal settings are filled in. Each one is explained in words below it. Settings that few people need are under *More settings*.
3. **Name and reason.** The lab proposes a name that says what was done, such as `e4b-quantized-4bit`. You can change it. The reason is saved with the result, so that you still know later why it exists.
4. **Check and start.** The lab checks the settings, the space on the drive and the memory, shows how long the same work took before, and lists every step. Nothing runs before you press Start.

### What happens after Start

1. The work goes into the queue. You can leave the page, and even close the browser. It continues as long as the lab runs.
2. When its turn comes, it starts as a program of its own. If it fails, the rest of the lab keeps running.
3. It writes into a hidden folder first. Only a finished result gets its real name, so you never see half a model.
4. The result appears in the experiment that started it. Other experiments do not see it.
5. Everything is written down with it: the model it came from, all settings, the data with its checksum, the versions of the software, the time, and your reason.

### When something goes wrong

| What you see | What it means | What to do |
|---|---|---|
| The card says the work is not possible | The model cannot do this, for example because it is quantized already | Read the reason on the card. Usually you start from the model it was made from |
| The check finds a problem | A setting is missing, or there is not enough space | Follow the sentence. It names the setting |
| **failed** | The program stopped with an error. Nothing was changed, and no half result is kept | Open the log. The last lines say why. Correct it and press *Start again* |
| **stopped** | You stopped it | Press *Start again* to run it with the same settings |
| **interrupted** | The lab was closed while it ran | Press *Start again* |
| **skipped** | It needed the result of an earlier step, and that step failed | Repair the earlier step first |
| The graphics card runs out of memory | The model and the settings do not fit | Use QLoRA instead of LoRA, shorter examples, or a lower rank. Stop other programs that use the card |

### Without the page

Everything here can also be started in a terminal or by an agent. Step 4 shows the exact command.
`./start.sh pipeline --help` lists the settings. The settings of every pipeline can be read and pasted as JSON in step 2.
"""


def task_of(ident):
    return next((t for t in TASKS if any(w[0] == ident for w in t["ways"])), None)


def chapter(ident):
    """One pipeline as Markdown: what it is, every setting, and what to expect."""
    p, about, task = pipelines.BY_ID[ident], ABOUT[ident], task_of(ident)
    out = [f"{task['what'] if len(task['ways']) == 1 else p['summary']}", ""]
    for key, title in PARTS:
        out += [f"**{title}.** {about[key]}", ""]
    out += ["**The steps.** " + p["steps"], "", "**What you get.** " + p["makes"], ""]
    rows = [f for f in p["fields"] if f["name"] != "model"]
    out += ["| Setting | What it means | Normal value |", "|---|---|---|"]
    for f in rows:
        normal = f.get("default")
        text = "must be filled in" if f.get("required") and normal in (None, "") else "off" if f["kind"] == "flag" else "empty" if normal in (None, "") else str(normal)
        limits = f" From {f['min']} to {f['max']}." if f["kind"] == "number" else ""
        out.append(f"| {f['label']}{' (more settings)' if f.get('advanced') else ''} | {f['help'].replace('|', '/')}{limits} | {text} |")
    return "\n".join(out)


def explained():
    """Everything the page needs: the tasks with their pipelines, and the written parts of each."""
    tasks = [dict(t, ways=[dict(id=w, name=name, note=note) for w, name, note in t["ways"]]) for t in TASKS]
    return dict(tasks=tasks, about=ABOUT, parts=[dict(id=k, name=n) for k, n in PARTS], intro=INTRO,
                words=[dict(word=w, means=m) for w, m in WORDS],
                chapters={w: chapter(w) for t in TASKS for w, _, _ in t["ways"]})  # fmt: skip


def document():
    out = ["# Pipelines: how they work", "", "<!-- Written by ./start.sh manual from lab/manual.py and lab/pipelines.py. Change those, not this file. -->", "",
           INTRO, "## Every pipeline", ""]  # fmt: skip
    group = None
    for t in TASKS:
        if t["group"] != group:
            group = t["group"]
            out += [f"### {group}", ""]
        out += [f"#### {t['name']}", ""]
        if len(t["ways"]) > 1:
            out += [t["what"], "", "| Way | When to choose it |", "|---|---|", *(f"| {name} | {note} |" for _, name, note in t["ways"]), ""]
        for ident, name, _ in t["ways"]:
            if len(t["ways"]) > 1:
                out += [f"##### {name}", ""]
            out += [chapter(ident), ""]
    out += ["## Words", "", "| Word | Meaning |", "|---|---|", *(f"| {w} | {m} |" for w, m in WORDS), ""]
    return "\n".join(out)


def main():
    from . import apiguide, pageguide, scriptguide, testguide

    p = argparse.ArgumentParser(description="Write the documentation of the pages, the pipelines, the tests, the addresses for agents and the guide to writing a script.")
    p.add_argument("--check", action="store_true", help="only say whether the files are up to date")
    a = p.parse_args()
    for file, text in ((FILE, document()), (testguide.FILE, testguide.document()), (pageguide.FILE, pageguide.document()),
                       (apiguide.FILE, apiguide.document()), (scriptguide.FILE, scriptguide.document())):
        name = file.relative_to(ROOT).as_posix()
        if not a.check:
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(text, encoding="utf8", newline="\n")
            print("Written:", name)
        elif not file.exists() or file.read_text("utf8") != text:
            raise SystemExit(f"{name} is out of date. Run ./start.sh manual")
    if a.check:
        print("Up to date")


if __name__ == "__main__":
    main()
