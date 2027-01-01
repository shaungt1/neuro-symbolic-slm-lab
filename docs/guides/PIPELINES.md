# Pipelines: how they work

<!-- Written by ./start.sh manual from lab/manual.py and lab/pipelines.py. Change those, not this file. -->

A **pipeline** is one piece of work that turns a model into a new model, or measures it. You choose a model, choose what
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

## Every pipeline

### Make it smaller or faster

#### Quantize

Store every number of the model with fewer bits. The model keeps all its layers, but its file becomes much smaller and it needs less memory.

| Way | When to choose it |
|---|---|
| For this computer (GGUF file) | The usual choice. The result runs in llama.cpp, which this lab uses for chat and tests, and which is the fastest way to run a model here. |
| For PyTorch | Choose this when you want to keep working on the model with Python, for example to switch layers off while it is quantized. |
| For another program | Choose this when the model will run somewhere else, for example in vLLM, on a phone or on an Apple computer. |
| On another computer | Some formats can only be made on a Mac, on Linux or with an account of the maker. This prepares a folder with everything needed there. |

##### For this computer (GGUF file)

Store the model with fewer bits in one file for llama.cpp, the fastest way to run a model on this computer. While it works, it needs free disk space of about one and a half times the model.

**Use it when.** You want to chat with the model or test it on this computer, and it should be small and fast. It is also the right last step after training.

**Do not use it when.** You still want to train, prune or rebuild the model. Do that first, because a GGUF file cannot be changed afterwards.

**What happens inside.** A model is a long list of numbers, normally stored with 16 bits each. The pipeline first writes the model as one 16-bit GGUF file. Then it rounds small groups of numbers to fewer bits. Some parts keep more bits than others, because mistakes there do more harm. If you give it calibration prompts, it first watches which numbers those prompts use and rounds them more carefully.

**What you gain.** At 4 bits the file has about a third of the size. In an earlier test in this lab, Gemma 4 E4B went from 15.99 to 5.34 GB and from 10 to 62 tokens per second.

**What it costs.** Rounding makes every number a little wrong. At 8 or 6 bits this is hard to notice. Below 4 bits answers often get clearly worse.

**How it can go wrong.** The drive has too little space for the 16-bit file that is made on the way. The lab stops before it starts when that is the case. A family that llama.cpp does not know cannot be converted.

**Example.** You trained a model and built the add-on into it. Now you choose Q4_K_M, give it 100 typical prompts as calibration, and get a file that runs quickly in Chat.

**What to do next.** Use 'Check a quantized copy'. Then test the copy and the model it came from on the same questions, and compare the two scores.

**The steps.** Convert to a GGUF file with 16 bits, watch the calibration prompts if given, store the numbers with fewer bits, save the small file.

**What you get.** One .gguf file that runs in llama.cpp.

| Setting | What it means | Normal value |
|---|---|---|
| How many bits for each number | Fewer bits make a smaller, faster file that loses more quality. Q4_K_M is the usual start. Test it against the original. | Q4_K_M |
| Calibration prompts | Typical prompts, without answers. The tool watches which parts of the model they use and protects those. Helps most below 5 bits. | empty |
| Word table precision (more settings) | Stores the word table with more bits than the rest. Uses more space and can protect quality. Empty follows the number of bits above. | empty |
| Final layer precision (more settings) | The same for the last layer. It has no effect in models that reuse the word table there. | empty |
| Layers to protect (more settings) | These layers keep more bits than the rest, so the most important ones lose less. A scan in the Visualizer shows which ones matter. | empty |
| Precision of protected layers (more settings) | Used for the layers above only. | Q8_0 |
| Name for the result | The new model or adapter gets a folder with this name inside the experiment. Use letters, numbers, - and _. | must be filled in |
| Why are you making this? | Saved with the result, so you still know later why it exists. | empty |

##### For PyTorch

Save a copy with fewer bits per number (quantization) that still works in PyTorch.

**Use it when.** You want to save memory but keep working in Python, for example to switch layers off or to run it beside other PyTorch code.

**Do not use it when.** Speed is what you want. A GGUF file is normally faster on this computer.

**What happens inside.** The model is loaded with the bitsandbytes library, which stores the large tables with 4 bits (nf4) or 8 bits (int8). It is then saved in that form. Layers that you protect stay at 16 bits.

**What you gain.** Needs about a third of the memory at 4 bits, and a little more than half at 8 bits.

**What it costs.** A small loss of exactness. The result cannot be trained, pruned or converted again.

**How it can go wrong.** The quantized model does not fit on the graphics card, because it is loaded there to be saved.

**Example.** A model needs 9 GB in 16 bits. With nf4 it fits beside another program on a 12 GB card.

**What to do next.** Test it on the same questions as the 16-bit model.

**The steps.** Load the model compressed, save it that way.

**What you get.** A smaller model for PyTorch.

| Setting | What it means | Normal value |
|---|---|---|
| Precision | nf4: 4 bits, about a third of the size. int8: 8 bits, about half, with less loss. | nf4 |
| Layers to protect (more settings) | These layers keep more bits than the rest, so the most important ones lose less. A scan in the Visualizer shows which ones matter. | empty |
| Name for the result | The new model or adapter gets a folder with this name inside the experiment. Use letters, numbers, - and _. | must be filled in |
| Why are you making this? | Saved with the result, so you still know later why it exists. | empty |

##### For another program

Choose where the model will run, then the format, then the number of bits. Every known format is here: GPTQ, AWQ, vLLM, TensorRT-LLM, EXL3, OpenVINO, ONNX, Apple, phones, NPUs and more.

**Use it when.** You know which program or device will run the model later, and it does not read GGUF files.

**Do not use it when.** You only want to use the model here. Then GGUF is simpler.

**What happens inside.** Every format has its own tool. The lab runs that tool in a separate environment, so that it cannot disturb the lab. The tool reads the model, rounds its numbers in the way of that format and writes a new folder. The lab then compares the copy with the original.

**What you gain.** The model runs in the program you need, often with a speed that was tuned for that hardware.

**What it costs.** Each tool has to be installed once. Some need calibration texts, and some take long.

**How it can go wrong.** The tool is not installed yet, or the format does not know this family of models. Both are shown before you start.

**Example.** Your company runs vLLM on a server. You choose vLLM, then AWQ with 4 bits, and get a folder that vLLM can load.

**What to do next.** Read the result of the check. Then test the copy in the program where it will really run.

**The steps.** Run the tool in its own environment, save the copy, compare the copy with the original.

**What you get.** A compressed copy, checked against the original. You can chat with it and test it when its program runs here.

| Setting | What it means | Normal value |
|---|---|---|
| Format | Decides which program can run the result. | must be filled in |
| Variation | The number of bits and how they are chosen. Fewer bits make a smaller file that loses more. | must be filled in |
| Calibration prompts | Typical texts, without answers. The tool watches the model read them and protects what matters. Only some variations need it. Never use test questions here. | empty |
| Name for the result | The new model or adapter gets a folder with this name inside the experiment. Use letters, numbers, - and _. | must be filled in |
| Why are you making this? | Saved with the result, so you still know later why it exists. | empty |
| Tuning steps per layer (more settings) | AutoRound only. Fewer is faster and less exact. From 1 to 2000. | 200 |
| Calibration rows (more settings) | EXL3 only. It brings its own texts. From 1 to 1000. | 100 |

##### On another computer

For formats that need a Mac, Linux or an account with the maker. Writes the script, your calibration texts and the steps. Nothing is converted here.

**Use it when.** The format you need can only be made on a Mac, on Linux, or with an account of the maker.

**Do not use it when.** The format is marked 'ready' here. Then make it here directly.

**What happens inside.** Nothing is converted. The lab writes a folder with a script, your calibration texts and the steps in words. You can add a copy of the model.

**What you gain.** The person at the other computer has everything in one place, with the exact settings you chose.

**What it costs.** With a copy of the model inside, the folder is as large as the model.

**How it can go wrong.** The folder is taken to a computer that does not have the hardware the format needs.

**Example.** You want the model on an iPhone. You make the folder here, copy it to a Mac and run the script there.

**What to do next.** Bring the finished model back, add its folder on the Models page, and test it.

**The steps.** Write the script from the tool's own pages, add your calibration texts, add the steps in words, save the folder.

**What you get.** A folder in the experiment, under handovers. The script in it follows the tool's own pages and was not tried in this lab.

| Setting | What it means | Normal value |
|---|---|---|
| Format | Decides which program can run the result. | must be filled in |
| Variation | The number of bits and how they are chosen. Fewer bits make a smaller file that loses more. | must be filled in |
| Calibration prompts | Typical prompts, without answers. The tool watches which parts of the model they use and protects those. | empty |
| Put a copy of the model in the folder | Makes the folder as large as the model. | off |
| Name for the result | The new model or adapter gets a folder with this name inside the experiment. Use letters, numbers, - and _. | must be filled in |

#### Prune channels

Remove the weakest channels from every layer. A channel is the closest thing a model has to a neuron. The model becomes narrower, smaller and faster.

**Use it when.** The model is too large or too slow, and your task needs only a part of what it knows.

**Do not use it when.** You have no questions to test with. A cut can remove knowledge you need, and only a test shows that.

**What happens inside.** Each layer has a feed-forward part with thousands of channels. The pipeline gives every channel a score. By activation, the score says how strongly the channel reacts while the model reads your prompts. By weight, it only says how large its numbers are. The channels with the lowest scores are taken out of all three tables they belong to, in every layer. A rehearsal sets them to zero and keeps the size, so you can first see what the cut does.

**What you gain.** A smaller file, less memory and less work for every word.

**What it costs.** Some knowledge or skill is lost. Training a little afterwards often repairs a part of it.

**How it can go wrong.** Ranking by weight alone removed channels that were needed: it broke a 12B model at 5% in an earlier check here. Use prompts that look like your real work.

**Example.** You rehearse a cut of 5% with 200 typical prompts, test it, and see the same score. Then you make the real cut.

**What to do next.** Test the rehearsal first. Make the real cut only when the score holds, and test again.

**The steps.** Measure every channel, rank them, cut the lowest in every layer, save a new copy and a list of the cuts.

**What you get.** A smaller model and a list of every channel that was removed.

| Setting | What it means | Normal value |
|---|---|---|
| Share to remove | 0.05 removes 5%. Higher is smaller and faster but loses more skill. Start at 0.05, test, then decide. From 0.01 to 0.9. | 0.05 |
| How to rank channels | activation: measured while the model reads your calibration prompts. weight: by the size of the numbers alone. Ranking by weight broke the 12B model at 5% in an earlier check here. | activation |
| Calibration prompts | Typical prompts, without answers. The tool watches which parts of the model they use and protects those. Needed when ranking by activation. | empty |
| Rehearsal only | Silences the same channels but keeps the size. Shows what the cut would do before you make it. | off |
| Longest prompt, in tokens (more settings) | Longer calibration prompts are cut here. From 64 to 8192. | 1024 |
| Only these layers (more settings) | Leave empty to work on every layer. The Visualizer fills this in from the layers you select. Counted from 0. Needs the rehearsal, because a saved model has one width for all its layers. | empty |
| Name for the result | The new model or adapter gets a folder with this name inside the experiment. Use letters, numbers, - and _. | must be filled in |
| Why are you making this? | Saved with the result, so you still know later why it exists. | must be filled in |

#### Remove layers

Take complete layers out of the model. Every word then passes through fewer steps, so the model is smaller and faster.

**Use it when.** A measurement in the Visualizer showed that some layers hardly change the answers.

**Do not use it when.** The model shares information between its layers, as Gemma 4 E2B and E4B do. The lab then refuses and says so. Switch the layers off or prune channels instead.

**What happens inside.** The layers you name are deleted and the others are numbered again from zero. The lab compares the result with an empty model of the same settings, to be sure it can be loaded again.

**What you gain.** Less memory, and every word is faster, because it passes through fewer layers.

**What it costs.** Each layer does something. Scores often hold for the first few layers and then fall suddenly.

**How it can go wrong.** The first layers or the last one are removed. Published tests found that this breaks a model.

**Example.** In a 48-layer model, the measurement shows that layers 30 and 31 change almost nothing. You remove both.

**What to do next.** Test the new model against the old one on the same questions.

**The steps.** Load the model, take the layers out, renumber the rest, save a new copy.

**What you get.** A smaller, faster model.

| Setting | What it means | Normal value |
|---|---|---|
| Layer numbers | Counted from 0, separated by commas. Middle layers often matter less than the first and last ones, but measure it. | must be filled in |
| Name for the result | The new model or adapter gets a folder with this name inside the experiment. Use letters, numbers, - and _. | must be filled in |
| Why are you making this? | Saved with the result, so you still know later why it exists. | must be filled in |

#### Remove unused experts

Only for models that are built from experts, which are parts that take turns. It keeps the experts your texts use and removes the others.

**Use it when.** The model is built from experts, and your texts cover only some subjects.

**Do not use it when.** The model has no experts. The lab then refuses. It also makes no sense when you need the model for everything.

**What happens inside.** The model reads your texts, and the lab counts how often each expert is chosen in each layer. The ones used most stay. The others are deleted, and the router is made smaller to fit.

**What you gain.** A much smaller file and less memory.

**What it costs.** The speed stays about the same, because a word still uses the same number of experts. Subjects that were not in your texts get worse.

**How it can go wrong.** The texts do not cover everything you later ask.

**Example.** A model has 60 experts in each layer. Your support texts use 20 of them. You keep 24, to be safe.

**What to do next.** Test it on your questions, and on a few about other subjects, to see what was lost.

**The steps.** Watch which experts your texts use, keep the most used ones, save a new copy.

**What you get.** A smaller model and a list of every expert that was removed.

| Setting | What it means | Normal value |
|---|---|---|
| Calibration prompts | Typical prompts, without answers. The tool watches which parts of the model they use and protects those. | must be filled in |
| Experts to keep in every layer | Fewer is smaller. The speed stays about the same, because a word uses the same number of experts as before. Measure the experts first, on the model's page. From 1 to 512. | 4 |
| Longest prompt, in tokens (more settings) | Longer prompts are cut here. From 64 to 8192. | 1024 |
| Name for the result | The new model or adapter gets a folder with this name inside the experiment. Use letters, numbers, - and _. | must be filled in |
| Why are you making this? | Saved with the result, so you still know later why it exists. | must be filled in |

### Teach it something

#### Fine-tune with examples

Show the model questions with their right answers until it gives such answers itself. Use it to teach a task, a format or a way of answering.

| Way | When to choose it |
|---|---|
| QLoRA: needs the least memory | The model is loaded in 4 bits and stays unchanged. Only a small add-on learns. Start with this one. |
| LoRA: a little more exact | The same add-on, trained beside the model in full precision. It needs about three times the memory of QLoRA. |
| DoRA: learns a little more | LoRA that also learns how strong each group of numbers should be. It is slower than LoRA. |
| Full: every number may change | No add-on. The whole model is trained. This needs several times the size of the model in graphics memory, so only very small models fit. |

##### QLoRA: needs the least memory

Train a small add-on (adapter) while the model itself stays compressed to 4 bits. Lowest memory use.

**Use it when.** You want to teach the model a task and the memory of one normal graphics card has to be enough. This is the best first choice.

**Do not use it when.** You only want the model to know new facts that change often. A knowledge graph or document lookup is better for that.

**What happens inside.** The model is loaded with 4 bits for each number and frozen, so it cannot change. Beside chosen tables in its layers, two small new tables are added. Together they are called an adapter. The model reads your examples, the lab measures how far its answer is from the right one, and only the adapter is corrected. This repeats for every example and every pass.

**What you gain.** The model learns your format and your way of deciding. The add-on is small, often well below 1% of the size of the model, and can be switched off at any time.

**What it costs.** Training takes time. It is a little less exact than LoRA, because the model beside it is rounded.

**How it can go wrong.** Too few examples, or too many passes: the model then repeats the examples by heart and does not learn the pattern. You see this when the validation loss rises again.

**Example.** You have 500 questions with right answers as JSON. You train with rank 16 and 3 passes, and keep one example in ten back to check for memorizing.

**What to do next.** Test the model with and without the add-on on questions that were never in the training data.

**The steps.** Load the model in 4 bits, freeze it, train the adapter on your examples, save the adapter.

**What you get.** An adapter. The model does not change. Test the model with and without it.

| Setting | What it means | Normal value |
|---|---|---|
| Training examples | Questions with the exact answers you want the model to learn. Never use test questions here, or the score will mean nothing. | must be filled in |
| Name for the result | The new model or adapter gets a folder with this name inside the experiment. Use letters, numbers, - and _. | must be filled in |
| Use DoRA (more settings) | Also learns how strong each weight group should be, not only its direction. Sometimes more accurate. Always slower and uses more memory. | off |
| Rank | The size of the adapter. Higher can learn more but uses more memory and may memorize a small set. Lower is safer with little data. 8 to 16 is a common start. From 1 to 256. | 8 |
| Layers to adapt | Which parts of each layer may change. attention: two attention parts, the smallest. all_attention: all four. all_linear: also the feed-forward part, which learns most and costs most. | attention |
| Passes over the data | How often the model sees every example (epochs). More passes learn the examples better. Too many make it repeat them instead of learning the pattern. Stop raising it when the validation loss goes up. From 1 to 100. | 1 |
| Learning rate | How far each step moves the weights. Too high makes answers unstable or broken. Too low learns nothing. 0.0001 to 0.0002 is a common start for adapters. Use about 0.00001 for full fine-tuning. From 1e-07 to 0.1. | 0.0001 |
| Examples per step | How many examples are averaged before the weights move. Higher is smoother and does not use more memory, but gives fewer steps. 1 to 8 suits small sets. From 1 to 256. | 1 |
| Validation share | The part of your examples kept back to check for memorizing. 0.1 keeps one in ten. 0 uses everything for training and gives no warning. From 0 to 0.9. | 0.1 |
| Keep the best epoch | Saves the epoch with the lowest validation loss instead of the last one. More epochs then cannot make the result worse by memorizing. Needs a validation share. | off |
| Longest example, in tokens | A token is about three quarters of a word. Longer examples need more memory. The run stops if an example does not fit, so nothing is cut silently. From 64 to 8192. | 1024 |
| Only these layers (more settings) | Leave empty to work on every layer. The Visualizer fills this in from the layers you select. Counted from 0. | empty |
| Adapter strength (alpha) (more settings) | How strongly the adapter acts. 0 means twice the rank, which is a common setting. Higher acts like a higher learning rate. From 0 to 1024. | 0 |
| Dropout (more settings) | Randomly ignores part of the adapter while training, which reduces memorizing. 0.05 to 0.1 can help with small sets. 0 turns it off. From 0 to 0.5. | 0 |
| Weight decay (more settings) | Gently pulls weights back towards zero. Higher reduces memorizing but can hold back learning. From 0 to 1. | 0.01 |
| Warm-up steps (more settings) | Starts with small steps and grows to the full learning rate. Helps when training is unstable at the start. From 0 to 10000. | 0 |
| Slow down towards the end (more settings) | Lowers the learning rate during training, so the last steps are fine corrections. | off |
| Seed (more settings) | Fixes every random choice. The same seed and data repeat the run closely. Change it to see how much of a result is luck. From 0 to 2147483647. | 42 |
| Why are you making this? | Saved with the result, so you still know later why it exists. | empty |

##### LoRA: a little more exact

Train an adapter on the full-precision model. Slightly more exact than QLoRA, needs far more memory.

**Use it when.** The model is small enough to be trained in full precision, or QLoRA gave a good result and you want a slightly better one.

**Do not use it when.** The model fills most of your graphics memory already. Then use QLoRA.

**What happens inside.** The same as QLoRA, but the frozen model stays at 16 bits for each number. The adapter is corrected against exact values.

**What you gain.** A little more exact than QLoRA, and often faster for each step.

**What it costs.** Needs about three times the memory of QLoRA for the model itself.

**How it can go wrong.** The graphics card runs out of memory. Use QLoRA, shorter examples or a lower rank.

**Example.** You train a model of 600 million numbers, which easily fits in 16 bits.

**What to do next.** Test the model with and without the add-on on new questions.

**The steps.** Load the model, freeze it, train the adapter on your examples, save the adapter.

**What you get.** An adapter.

| Setting | What it means | Normal value |
|---|---|---|
| Training examples | Questions with the exact answers you want the model to learn. Never use test questions here, or the score will mean nothing. | must be filled in |
| Name for the result | The new model or adapter gets a folder with this name inside the experiment. Use letters, numbers, - and _. | must be filled in |
| Rank-stabilized scaling (more settings) | Keeps high ranks (32 and up) from becoming unstable. No use at low ranks. | off |
| Rank | The size of the adapter. Higher can learn more but uses more memory and may memorize a small set. Lower is safer with little data. 8 to 16 is a common start. From 1 to 256. | 8 |
| Layers to adapt | Which parts of each layer may change. attention: two attention parts, the smallest. all_attention: all four. all_linear: also the feed-forward part, which learns most and costs most. | attention |
| Passes over the data | How often the model sees every example (epochs). More passes learn the examples better. Too many make it repeat them instead of learning the pattern. Stop raising it when the validation loss goes up. From 1 to 100. | 1 |
| Learning rate | How far each step moves the weights. Too high makes answers unstable or broken. Too low learns nothing. 0.0001 to 0.0002 is a common start for adapters. Use about 0.00001 for full fine-tuning. From 1e-07 to 0.1. | 0.0001 |
| Examples per step | How many examples are averaged before the weights move. Higher is smoother and does not use more memory, but gives fewer steps. 1 to 8 suits small sets. From 1 to 256. | 1 |
| Validation share | The part of your examples kept back to check for memorizing. 0.1 keeps one in ten. 0 uses everything for training and gives no warning. From 0 to 0.9. | 0.1 |
| Keep the best epoch | Saves the epoch with the lowest validation loss instead of the last one. More epochs then cannot make the result worse by memorizing. Needs a validation share. | off |
| Longest example, in tokens | A token is about three quarters of a word. Longer examples need more memory. The run stops if an example does not fit, so nothing is cut silently. From 64 to 8192. | 1024 |
| Only these layers (more settings) | Leave empty to work on every layer. The Visualizer fills this in from the layers you select. Counted from 0. | empty |
| Adapter strength (alpha) (more settings) | How strongly the adapter acts. 0 means twice the rank, which is a common setting. Higher acts like a higher learning rate. From 0 to 1024. | 0 |
| Dropout (more settings) | Randomly ignores part of the adapter while training, which reduces memorizing. 0.05 to 0.1 can help with small sets. 0 turns it off. From 0 to 0.5. | 0 |
| Weight decay (more settings) | Gently pulls weights back towards zero. Higher reduces memorizing but can hold back learning. From 0 to 1. | 0.01 |
| Warm-up steps (more settings) | Starts with small steps and grows to the full learning rate. Helps when training is unstable at the start. From 0 to 10000. | 0 |
| Slow down towards the end (more settings) | Lowers the learning rate during training, so the last steps are fine corrections. | off |
| Seed (more settings) | Fixes every random choice. The same seed and data repeat the run closely. Change it to see how much of a result is luck. From 0 to 2147483647. | 42 |
| Why are you making this? | Saved with the result, so you still know later why it exists. | empty |

##### DoRA: learns a little more

LoRA that also learns the strength of each weight group. Slower than LoRA.

**Use it when.** LoRA worked, but it did not learn enough, and you have time for a slower run.

**Do not use it when.** You have not tried LoRA or QLoRA yet. Start there.

**What happens inside.** Like LoRA, with one more learned number for every row of the tables it changes. That number sets how strong the row is, while the adapter sets its direction.

**What you gain.** Sometimes a better score with the same rank.

**What it costs.** Every step is slower and needs more memory.

**How it can go wrong.** For the same reasons as LoRA.

**Example.** LoRA with rank 16 reached 88%. You repeat the same run with DoRA and compare the two tests.

**What to do next.** Compare it with the LoRA result on the same questions. Keep the simpler one when they are equal.

**The steps.** Load the model, freeze it, train the adapter and one strength for each row of weights, save the adapter.

**What you get.** An adapter.

| Setting | What it means | Normal value |
|---|---|---|
| Training examples | Questions with the exact answers you want the model to learn. Never use test questions here, or the score will mean nothing. | must be filled in |
| Name for the result | The new model or adapter gets a folder with this name inside the experiment. Use letters, numbers, - and _. | must be filled in |
| Rank | The size of the adapter. Higher can learn more but uses more memory and may memorize a small set. Lower is safer with little data. 8 to 16 is a common start. From 1 to 256. | 8 |
| Layers to adapt | Which parts of each layer may change. attention: two attention parts, the smallest. all_attention: all four. all_linear: also the feed-forward part, which learns most and costs most. | attention |
| Passes over the data | How often the model sees every example (epochs). More passes learn the examples better. Too many make it repeat them instead of learning the pattern. Stop raising it when the validation loss goes up. From 1 to 100. | 1 |
| Learning rate | How far each step moves the weights. Too high makes answers unstable or broken. Too low learns nothing. 0.0001 to 0.0002 is a common start for adapters. Use about 0.00001 for full fine-tuning. From 1e-07 to 0.1. | 0.0001 |
| Examples per step | How many examples are averaged before the weights move. Higher is smoother and does not use more memory, but gives fewer steps. 1 to 8 suits small sets. From 1 to 256. | 1 |
| Validation share | The part of your examples kept back to check for memorizing. 0.1 keeps one in ten. 0 uses everything for training and gives no warning. From 0 to 0.9. | 0.1 |
| Keep the best epoch | Saves the epoch with the lowest validation loss instead of the last one. More epochs then cannot make the result worse by memorizing. Needs a validation share. | off |
| Longest example, in tokens | A token is about three quarters of a word. Longer examples need more memory. The run stops if an example does not fit, so nothing is cut silently. From 64 to 8192. | 1024 |
| Only these layers (more settings) | Leave empty to work on every layer. The Visualizer fills this in from the layers you select. Counted from 0. | empty |
| Adapter strength (alpha) (more settings) | How strongly the adapter acts. 0 means twice the rank, which is a common setting. Higher acts like a higher learning rate. From 0 to 1024. | 0 |
| Dropout (more settings) | Randomly ignores part of the adapter while training, which reduces memorizing. 0.05 to 0.1 can help with small sets. 0 turns it off. From 0 to 0.5. | 0 |
| Weight decay (more settings) | Gently pulls weights back towards zero. Higher reduces memorizing but can hold back learning. From 0 to 1. | 0.01 |
| Warm-up steps (more settings) | Starts with small steps and grows to the full learning rate. Helps when training is unstable at the start. From 0 to 10000. | 0 |
| Slow down towards the end (more settings) | Lowers the learning rate during training, so the last steps are fine corrections. | off |
| Seed (more settings) | Fixes every random choice. The same seed and data repeat the run closely. Change it to see how much of a result is luck. From 0 to 2147483647. | 42 |
| Why are you making this? | Saved with the result, so you still know later why it exists. | empty |

##### Full: every number may change

Change every weight. Needs several times the model's size in GPU memory, so only very small models fit here.

**Use it when.** The model is very small and has to change a lot.

**Do not use it when.** Almost always with larger models. Use QLoRA instead.

**What happens inside.** Nothing is frozen. Every number of the model is corrected a little at every step. The result is a complete new model.

**What you gain.** The model can change more than with an adapter.

**What it costs.** Needs several times the size of the model in graphics memory. The result is as large as the original.

**How it can go wrong.** The model forgets other skills, because every number may change. The learning rate must be low.

**Example.** A model with 600 million numbers learns one narrow task from 5,000 examples.

**What to do next.** Test your task, and also some general questions, to see what it forgot.

**The steps.** Load the model, train all weights, save a new copy.

**What you get.** A new full-size model.

| Setting | What it means | Normal value |
|---|---|---|
| Training examples | Questions with the exact answers you want the model to learn. Never use test questions here, or the score will mean nothing. | must be filled in |
| Name for the result | The new model or adapter gets a folder with this name inside the experiment. Use letters, numbers, - and _. | must be filled in |
| Passes over the data | How often the model sees every example (epochs). More passes learn the examples better. Too many make it repeat them instead of learning the pattern. Stop raising it when the validation loss goes up. From 1 to 100. | 1 |
| Learning rate | How far each step moves the weights. Too high makes answers unstable or broken. Too low learns nothing. 0.0001 to 0.0002 is a common start for adapters. Use about 0.00001 for full fine-tuning. From 1e-07 to 0.1. | 1e-05 |
| Examples per step | How many examples are averaged before the weights move. Higher is smoother and does not use more memory, but gives fewer steps. 1 to 8 suits small sets. From 1 to 256. | 1 |
| Validation share | The part of your examples kept back to check for memorizing. 0.1 keeps one in ten. 0 uses everything for training and gives no warning. From 0 to 0.9. | 0.1 |
| Keep the best epoch | Saves the epoch with the lowest validation loss instead of the last one. More epochs then cannot make the result worse by memorizing. Needs a validation share. | off |
| Longest example, in tokens | A token is about three quarters of a word. Longer examples need more memory. The run stops if an example does not fit, so nothing is cut silently. From 64 to 8192. | 1024 |
| Weight decay (more settings) | Gently pulls weights back towards zero. Higher reduces memorizing but can hold back learning. From 0 to 1. | 0.01 |
| Warm-up steps (more settings) | Starts with small steps and grows to the full learning rate. Helps when training is unstable at the start. From 0 to 10000. | 0 |
| Slow down towards the end (more settings) | Lowers the learning rate during training, so the last steps are fine corrections. | off |
| Seed (more settings) | Fixes every random choice. The same seed and data repeat the run closely. Change it to see how much of a result is luck. From 0 to 2147483647. | 42 |
| Why are you making this? | Saved with the result, so you still know later why it exists. | empty |

#### Learn from a larger model

A larger model, the teacher, answers your questions. The smaller model, the student, learns from those answers. This is called distillation.

**Use it when.** A large model already does your task well, but it is too large or too slow for daily use.

**Do not use it when.** The teacher makes the same mistakes as the student. It can only pass on what it knows. Also check that the licence of the teacher allows it.

**What happens inside.** The teacher is loaded and answers your examples. Answers that differ from your right answer are thrown away. Then the teacher is unloaded, and the student is trained on what is left, with an adapter as in QLoRA. With the choice 'decisions', the student also learns how sure the teacher was of each outcome.

**What you gain.** A small model that behaves much more like the large one on your task.

**What it costs.** Two models run one after the other, so it takes longer than normal training.

**How it can go wrong.** The teacher gives no answer that matches yours. The run then stops and says so.

**Example.** Gemma 4 12B answers 800 of your questions. Gemma 4 E2B learns from the answers that were right.

**What to do next.** Test teacher and student on the same new questions. The gap between them is what was lost.

**The steps.** Load the teacher, collect its answers or preferences, unload it, then train the student.

**What you get.** An adapter for the student.

| Setting | What it means | Normal value |
|---|---|---|
| Teacher: the model that knows more | The larger model. It only answers. Nothing in it changes. Pick one that already does well on your questions. | must be filled in |
| What the student learns from the teacher | answers: the teacher writes full answers, wrong ones are thrown away, and the student copies the rest. decisions: the student learns from your answers plus how sure the teacher was of each outcome. That needs JSON answers with one decision field. | answers |
| Decision field (more settings) | Only for decisions: the name of the answer field that holds the outcome. | decision |
| Weight of the teacher's opinion (more settings) | Only for decisions. Higher follows the teacher more. Lower follows your answers more. From 0 to 5. | 0.25 |
| Teacher precision (more settings) | nf4 fits larger teachers in memory. bf16 is exact. | nf4 |
| Student precision | nf4 trains on a compressed copy and needs the least memory. bf16 is exact. | nf4 |
| Training examples | Questions with the exact answers you want the model to learn. Never use test questions here, or the score will mean nothing. | must be filled in |
| Name for the result | The new model or adapter gets a folder with this name inside the experiment. Use letters, numbers, - and _. | must be filled in |
| Use DoRA (more settings) | Also learns how strong each weight group should be, not only its direction. Sometimes more accurate. Always slower and uses more memory. | off |
| Rank | The size of the adapter. Higher can learn more but uses more memory and may memorize a small set. Lower is safer with little data. 8 to 16 is a common start. From 1 to 256. | 8 |
| Layers to adapt | Which parts of each layer may change. attention: two attention parts, the smallest. all_attention: all four. all_linear: also the feed-forward part, which learns most and costs most. | attention |
| Passes over the data | How often the model sees every example (epochs). More passes learn the examples better. Too many make it repeat them instead of learning the pattern. Stop raising it when the validation loss goes up. From 1 to 100. | 1 |
| Learning rate | How far each step moves the weights. Too high makes answers unstable or broken. Too low learns nothing. 0.0001 to 0.0002 is a common start for adapters. Use about 0.00001 for full fine-tuning. From 1e-07 to 0.1. | 0.0001 |
| Examples per step | How many examples are averaged before the weights move. Higher is smoother and does not use more memory, but gives fewer steps. 1 to 8 suits small sets. From 1 to 256. | 1 |
| Validation share | The part of your examples kept back to check for memorizing. 0.1 keeps one in ten. 0 uses everything for training and gives no warning. From 0 to 0.9. | 0.1 |
| Keep the best epoch | Saves the epoch with the lowest validation loss instead of the last one. More epochs then cannot make the result worse by memorizing. Needs a validation share. | off |
| Longest example, in tokens | A token is about three quarters of a word. Longer examples need more memory. The run stops if an example does not fit, so nothing is cut silently. From 64 to 8192. | 1024 |
| Only these layers (more settings) | Leave empty to work on every layer. The Visualizer fills this in from the layers you select. Counted from 0. | empty |
| Adapter strength (alpha) (more settings) | How strongly the adapter acts. 0 means twice the rank, which is a common setting. Higher acts like a higher learning rate. From 0 to 1024. | 0 |
| Dropout (more settings) | Randomly ignores part of the adapter while training, which reduces memorizing. 0.05 to 0.1 can help with small sets. 0 turns it off. From 0 to 0.5. | 0 |
| Weight decay (more settings) | Gently pulls weights back towards zero. Higher reduces memorizing but can hold back learning. From 0 to 1. | 0.01 |
| Warm-up steps (more settings) | Starts with small steps and grows to the full learning rate. Helps when training is unstable at the start. From 0 to 10000. | 0 |
| Slow down towards the end (more settings) | Lowers the learning rate during training, so the last steps are fine corrections. | off |
| Seed (more settings) | Fixes every random choice. The same seed and data repeat the run closely. Change it to see how much of a result is luck. From 0 to 2147483647. | 42 |
| Why are you making this? | Saved with the result, so you still know later why it exists. | empty |

#### Learn which answer is better

Show the model two answers to the same question, a better and a worse one. It moves towards the better one. This is called preference training, or DPO.

**Use it when.** The model already knows the task, but its answers have a typical fault: too long, too careless, or the wrong tone.

**Do not use it when.** The model does not know the task yet. Teach that first with fine-tuning.

**What happens inside.** For each pair, the lab first notes how likely the model finds both answers. Then it trains an adapter so that the better answer becomes more likely than the worse one, without moving too far from how the model answered before. The loss starts near 0.69, which means no preference. Lower is better.

**What you gain.** Corrects habits that are hard to describe with a single right answer.

**What it costs.** You need pairs of answers, and someone has to decide which one is better.

**How it can go wrong.** The two answers of a pair differ in length more than in quality. The model then learns to write longer or shorter.

**Example.** The model approves cases although a fact is missing. You give it 300 pairs, where the better answer asks for the missing fact.

**What to do next.** Test the fault you wanted to correct, and the normal task, which must not get worse.

**The steps.** Read both answers of every pair, note how likely the model finds them now, then train the adapter.

**What you get.** An adapter. Use it after ordinary training, to correct tone, caution or typical mistakes.

| Setting | What it means | Normal value |
|---|---|---|
| Better and worse answers | Rows with a question, a chosen and a rejected answer. Never use test questions here, or the score will mean nothing. | must be filled in |
| Name for the result | The new model or adapter gets a folder with this name inside the experiment. Use letters, numbers, - and _. | must be filled in |
| Precision while training | nf4 trains on a compressed copy and needs the least memory. bf16 is exact. | nf4 |
| How firmly to stay close | Higher keeps the model nearer to how it answered before. Lower lets it move further towards the better answers, and it may forget other things. 0.1 is the common choice. From 0.01 to 2. | 0.1 |
| Rank | The size of the adapter. Higher can learn more but uses more memory and may memorize a small set. Lower is safer with little data. 8 to 16 is a common start. From 1 to 256. | 8 |
| Layers to adapt | Which parts of each layer may change. attention: two attention parts, the smallest. all_attention: all four. all_linear: also the feed-forward part, which learns most and costs most. | attention |
| Passes over the data | How often the model sees every example (epochs). More passes learn the examples better. Too many make it repeat them instead of learning the pattern. Stop raising it when the validation loss goes up. From 1 to 100. | 1 |
| Learning rate | How far each step moves the weights. Too high makes answers unstable or broken. Too low learns nothing. 0.0001 to 0.0002 is a common start for adapters. Use about 0.00001 for full fine-tuning. From 1e-07 to 0.1. | 5e-05 |
| Examples per step | How many examples are averaged before the weights move. Higher is smoother and does not use more memory, but gives fewer steps. 1 to 8 suits small sets. From 1 to 256. | 1 |
| Validation share | The part of your examples kept back to check for memorizing. 0.1 keeps one in ten. 0 uses everything for training and gives no warning. From 0 to 0.9. | 0.1 |
| Keep the best epoch | Saves the epoch with the lowest validation loss instead of the last one. More epochs then cannot make the result worse by memorizing. Needs a validation share. | off |
| Longest example, in tokens | A token is about three quarters of a word. Longer examples need more memory. The run stops if an example does not fit, so nothing is cut silently. From 64 to 8192. | 1024 |
| Only these layers (more settings) | Leave empty to work on every layer. The Visualizer fills this in from the layers you select. Counted from 0. | empty |
| Adapter strength (alpha) (more settings) | How strongly the adapter acts. 0 means twice the rank, which is a common setting. Higher acts like a higher learning rate. From 0 to 1024. | 0 |
| Dropout (more settings) | Randomly ignores part of the adapter while training, which reduces memorizing. 0.05 to 0.1 can help with small sets. 0 turns it off. From 0 to 0.5. | 0 |
| Weight decay (more settings) | Gently pulls weights back towards zero. Higher reduces memorizing but can hold back learning. From 0 to 1. | 0.01 |
| Warm-up steps (more settings) | Starts with small steps and grows to the full learning rate. Helps when training is unstable at the start. From 0 to 10000. | 0 |
| Slow down towards the end (more settings) | Lowers the learning rate during training, so the last steps are fine corrections. | off |
| Seed (more settings) | Fixes every random choice. The same seed and data repeat the run closely. Change it to see how much of a result is luck. From 0 to 2147483647. | 42 |
| Why are you making this? | Saved with the result, so you still know later why it exists. | empty |

### Combine

#### Build an add-on into the model

Training makes a small add-on, called an adapter. This writes it into the model for good, so that the result is one complete model which can then be quantized.

**Use it when.** A trained add-on passed its test, and you want to quantize the model, give it away, or prune it.

**Do not use it when.** You still compare several add-ons. Keep them apart, because you can then switch between them.

**What happens inside.** The two small tables of the adapter are multiplied with each other. The result has the same shape as the table in the model and is added to it. Nothing new is learned.

**What you gain.** One complete model that needs no add-on, runs at normal speed and can be converted.

**What it costs.** A full copy of the model on the drive.

**How it can go wrong.** The add-on was made for another model. The lab only offers the ones that fit.

**Example.** The add-on reached your target. You build it in, and then quantize the result to 4 bits.

**What to do next.** Test the merged model once. Its score should be the same as with the add-on.

**The steps.** Load the model and adapter, add them together, save a new copy.

**What you get.** A new full-size model that needs no adapter. It can then be converted.

| Setting | What it means | Normal value |
|---|---|---|
| Adapter | The adapter to build in. | must be filled in |
| Name for the result | The new model or adapter gets a folder with this name inside the experiment. Use letters, numbers, - and _. | must be filled in |
| Why are you making this? | Saved with the result, so you still know later why it exists. | empty |

#### Average several models

Take the mean of two to four models that were trained from the same original. The result is as small and as fast as one of them.

**Use it when.** You trained the same original several times, for different subjects, and want one model that can do a little of everything.

**Do not use it when.** The models do not come from the same original. Their numbers then mean different things, and the mean is nonsense.

**What happens inside.** All numbers of the models are added up, place by place, and divided by the number of models.

**What you gain.** One model instead of several, with the size and speed of one.

**What it costs.** It is often weaker in each subject than the model that was trained for it.

**How it can go wrong.** The models were trained too far apart. The lab checks that the structure is the same, but cannot see this.

**Example.** One copy learned contracts and another learned invoices. You average both.

**What to do next.** Test it on the questions of every subject.

**The steps.** Load one model after another, add up their weights, divide by the number of models, save a new copy.

**What you get.** One new model. Test it on what each of them could do.

| Setting | What it means | Normal value |
|---|---|---|
| Second model | Trained from the same original as the first one. Averaging unrelated models gives nonsense. | must be filled in |
| Third model | Optional. | empty |
| Fourth model | Optional. | empty |
| Name for the result | The new model or adapter gets a folder with this name inside the experiment. Use letters, numbers, - and _. | must be filled in |
| Why are you making this? | Saved with the result, so you still know later why it exists. | empty |

#### Put several models side by side

Build one model that holds the feed-forward parts of two to four models as experts. For every word, a small router chooses which expert works on it.

**Use it when.** You have models trained for clearly different subjects, and the size of the result does not matter much.

**Do not use it when.** You need a small model. The result is as large as the feed-forward parts of all models together.

**What happens inside.** The feed-forward parts of all models are placed side by side in every layer. The lab reads your example texts and trains a small router for each layer, which learns from the words which expert should work. Attention and everything else exist only once.

**What you gain.** Each subject keeps its own expert, and every word still uses only one or two of them.

**What it costs.** A large file. Works for Llama, Mistral and Qwen 3 models.

**How it can go wrong.** The example texts of two subjects look alike, so the router cannot tell them apart. The result shows how often it chose the right one.

**Example.** A model for English contracts and one for medical notes become one model.

**What to do next.** Test it against each single model on that model's own subject.

**The steps.** Read the example texts, train a small router for every layer, put the blocks of all models side by side, save a new copy.

**What you get.** A new model as large as all its experts together, and how often its router found the right one. Test it against each expert alone.

| Setting | What it means | Normal value |
|---|---|---|
| Expert 1: its texts | Example texts for this expert, at least 5. The router learns from them which words belong to it. | must be filled in |
| Expert 2: model | Its feed-forward blocks become one expert in every layer. It needs the same structure as the first model, such as another fine-tuned version of it. | must be filled in |
| Expert 2: its texts | Example texts for this expert, at least 5. The router learns from them which words belong to it. | must be filled in |
| Expert 3: model | Its feed-forward blocks become one expert in every layer. It needs the same structure as the first model, such as another fine-tuned version of it. | empty |
| Expert 3: its texts | Example texts for this expert, at least 5. The router learns from them which words belong to it. | empty |
| Expert 4: model | Its feed-forward blocks become one expert in every layer. It needs the same structure as the first model, such as another fine-tuned version of it. | empty |
| Expert 4: its texts | Example texts for this expert, at least 5. The router learns from them which words belong to it. | empty |
| Experts used for every word | 1 is the fastest and keeps the experts apart. 2 mixes their answers, which is smoother. From 1 to 4. | 1 |
| Attention and the rest | Only the feed-forward part has experts. Everything else exists once. average: the mean of all models. first: taken from expert 1, which favors its subject. | average |
| Longest text, in tokens (more settings) | Longer example texts are cut here. From 64 to 8192. | 1024 |
| Name for the result | The new model or adapter gets a folder with this name inside the experiment. Use letters, numbers, - and _. | must be filled in |
| Why are you making this? | Saved with the result, so you still know later why it exists. | empty |

### Build what you drew in the Visualizer

#### Build a changed layer plan

Make a real model from a plan you drew in the Visualizer: layers left out, moved, used twice, or taken from another model of the same shape.

**Use it when.** You changed the layers in the Visualizer, and the measurement there looked good.

**Do not use it when.** The model shares information between its layers. The Visualizer then does not offer it.

**What happens inside.** The model is rebuilt from your list. A layer that is used twice is saved twice. Layers of another model are copied in. Then the shapes are checked against an empty model with the same settings.

**What you gain.** A real model that you can test, train and quantize, made from a drawing.

**What it costs.** A new full-size copy. Moving layers does not make a model smaller. Leaving them out does.

**How it can go wrong.** Layers of another model do not fit in shape. The lab refuses before it starts.

**Example.** The plan 0-11,13,12,20-47 swaps layers 12 and 13 and leaves out layers 14 to 19.

**What to do next.** Measure it in the Visualizer, then test it on your questions.

**The steps.** Load the model, rebuild the list of layers, check that the shapes fit, save a new copy.

**What you get.** A new model with exactly these layers.

| Setting | What it means | Normal value |
|---|---|---|
| Layers in order | Numbers from the original, counted from 0. 0-11,13,12 keeps the first twelve and swaps the next two. other@5 takes layer 5 of the model other. The Visualizer writes this for you. | must be filled in |
| Parts to switch off (more settings) | Numbered in the new order, such as mlp:3. | empty |
| Name for the result | The new model or adapter gets a folder with this name inside the experiment. Use letters, numbers, - and _. | must be filled in |
| Why are you making this? | Saved with the result, so you still know later why it exists. | must be filled in |

#### Save switched-off parts

Make parts that you switched off in the Visualizer stay off. The model keeps its size, and the parts do nothing any more.

**Use it when.** You want to try for longer how the model works without certain parts, or its layers cannot be deleted.

**Do not use it when.** You want a smaller or faster model. This changes neither.

**What happens inside.** The last table of each part is filled with zeros. The part still runs, but it adds nothing to the text.

**What you gain.** You can test and share exactly the model that you previewed.

**What it costs.** None in speed or size, and a full copy on the drive.

**How it can go wrong.** A part that mattered is off. Test before you trust it.

**Example.** You switch off the feed-forward part of layer 12 and save that as a model of its own.

**What to do next.** Test it against the original. If the score holds, try a real cut.

**The steps.** Load the model, set the output of each part to zero, save a new copy.

**What you get.** A model of the same size that behaves like your preview.

| Setting | What it means | Normal value |
|---|---|---|
| Parts to switch off | Such as layer:12,attention:3,mlp:3. Works for models whose layers cannot be deleted. The size and speed stay the same. | must be filled in |
| Name for the result | The new model or adapter gets a folder with this name inside the experiment. Use letters, numbers, - and _. | must be filled in |
| Why are you making this? | Saved with the result, so you still know later why it exists. | must be filled in |

### Check and look

#### Check a quantized copy

Compare a quantized copy with the model it was made from: files, layers, bits, and the next word at many places in a text.

**Use it when.** Always after quantizing, before you spend time on a long test.

**Do not use it when.** Never harmful. It does not replace a test on your questions.

**What happens inside.** The lab compares the files, the number of layers and the bits of each tensor. Then both models read the same texts, and the lab counts how often they choose the same next word.

**What you gain.** Finds a broken conversion within a short time.

**What it costs.** Both models are loaded, one after the other.

**How it can go wrong.** The model it was made from is not on this computer any more.

**Example.** The copy picks the same next word in 97% of the places. That is a good sign, so you start the test.

**What to do next.** Look at the points marked for your eyes. Then run a test with both models.

**The steps.** Read the files, run both models on the same texts, compare the next word at every place.

**What you get.** A list of checks on the page of the model.

| Setting | What it means | Normal value |
|---|---|---|
| Your own texts | Used for the comparison instead of the lab's six short texts. More texts give a better picture. | empty |
| Only read the files | Takes seconds. Nothing is loaded and no answer is compared. | off |

#### Measure the experts

Only for models that are built from experts. It counts how often each expert is chosen while the model reads your texts.

**Use it when.** Before you remove experts, to see which ones your texts use.

**Do not use it when.** The model has no experts.

**What happens inside.** The model reads your texts. The lab counts the choices of the router in every layer. Nothing is changed.

**What you gain.** Shows whether a few experts do most of the work, or all of them share it.

**What it costs.** The time to read your texts once.

**How it can go wrong.** The texts are not typical, so the count is not either.

**Example.** You give it 100 support questions and see that 20 of 60 experts do nine tenths of the work.

**What to do next.** Open the model's page to see the count. Then decide how many experts to keep.

**The steps.** Read the texts, count the choices of every router.

**What you get.** A picture of every expert, on the model's page.

| Setting | What it means | Normal value |
|---|---|---|
| Calibration prompts | Typical prompts, without answers. The tool watches which parts of the model they use and protects those. | must be filled in |
| Longest text, in tokens (more settings) | Longer texts are cut here. From 64 to 8192. | 1024 |

#### Draw the full calculation

Export the calculation of the model as an ONNX file, which the graph viewer can open. It is for looking, not for chatting.

**Use it when.** You want to see every single step of the calculation, for example to explain the model or to look for a fault in an export.

**Do not use it when.** You want to see layers, heads and channels. The Visualizer shows those directly.

**What happens inside.** The first layers are written as a graph of basic operations such as multiply and add. The model is not changed.

**What you gain.** Shows the exact order of all operations, also for people who use other tools.

**What it costs.** The whole model as a graph is very large. A few layers are enough to see the structure.

**How it can go wrong.** A very new family uses an operation that the exporter does not know.

**Example.** You export the first two layers and open them in the graph viewer.

**What to do next.** Open the result from its page under Models.

**The steps.** Trace the model once and write its operations.

**What you get.** An ONNX graph.

| Setting | What it means | Normal value |
|---|---|---|
| First layers to export | A few layers show the structure and open quickly. 0 exports the whole model with its real weights, which is very large. From 0 to 128. | 6 |
| Name for the result | The new model or adapter gets a folder with this name inside the experiment. Use letters, numbers, - and _. | must be filled in |
| Why are you making this? | Saved with the result, so you still know later why it exists. | empty |

## Words

| Word | Meaning |
|---|---|
| Model | A file with many numbers, in layers. It reads text and works out the next word. |
| Original | A model that was downloaded. The lab never changes it. Every pipeline writes a new copy. |
| Layer | One step of a model. A word passes through all layers, one after another. |
| Attention | The part of a layer that decides which earlier words matter for this one. |
| Feed-forward | The part of a layer that works on what attention found. It is made of channels. |
| Channel | One row of numbers in the feed-forward part. The closest thing a model has to a neuron. |
| Bits | How exactly each number is stored. 16 bits is the normal form. 4 bits needs a quarter of the space and is less exact. |
| Quantize | Store the numbers with fewer bits. Also called compressing. |
| Adapter | A small add-on made by training. It changes the model while it is attached, and can be taken off again. |
| Calibration prompts | Typical texts without answers. A tool watches which parts of the model they use, and protects those. |
| Token | A piece of text, about three quarters of a word. Models read and write tokens. |
| Validation loss | How far the model is from the right answers on examples it does not learn from. Lower is better. When it rises again, the model has started to learn by heart. |
| Queue | The list of waiting work. One model job runs at a time, because each needs the graphics card. |
