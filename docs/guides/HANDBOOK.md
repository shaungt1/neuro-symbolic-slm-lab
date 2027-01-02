# Handbook: every page of the lab

<!-- Written by ./start.sh manual from lab/guides/. Change those files, not this one. -->

This is the same text that the app shows when you press the information button at the top of a page.

| Page | What it is for |
|---|---|
| [Start screen](#start-screen) | This is where every visit begins. You choose a piece of work to open, or you start with a model directly. |
| [Experiment](#experiment) | This page holds everything about one piece of work, from the question to the result. |
| [Models](#models) | This page shows every model you can use, where it came from, and what can be done with it. |
| [Knowledge graph](#knowledge-graph) | This page draws the things your experiment knows about, and how they belong together. |
| [Library](#library) | This page holds everything this lab knows about changing and testing models, on three shelves. Only the first shelf holds things that run. |
| [Visualizer](#visualizer) | This page opens a model and shows its layers, its parts and its numbers. You can plan a change here and see its effect before anything is made. |
| [Pipelines](#pipelines) | This page makes a new version of a model. You choose the work, and the lab does it in the background. |
| [Chat](#chat) | On this page you ask a model directly, and you see exactly how each answer was made. |
| [Tests](#tests) | This page finds out how good a model is, and whether a change really made it better. |

## Start screen

*The whole lab*

This is where every visit begins. You choose a piece of work to open, or you start with a model directly.

Use it when you begin, when you want to change to another experiment, or when you want to bring back a saved one.

### How it works

1. **Say what you want.** You create an experiment. An experiment is one piece of work with its own models, files, settings and results.
2. **Gather.** You choose the models and add your questions, documents and knowledge. Every file is checked before it is added.
3. **Change.** You add capabilities around the model, or make a changed copy of the model itself.
4. **Test.** The plain model and the changed one answer the same questions, and the lab counts.
5. **Keep what works.** You write down what you found, and you pack up the experiment with everything that belongs to it.

### The parts of the page

| Part | What it is | How to use it |
|---|---|---|
| The four cards | Each card starts one kind of work. | Create an experiment opens a short setup. Chat and Visualize ask for a model and open it at once, without an experiment. Load a model takes you to the downloads. |
| Your experiments | Every experiment on this computer is a tile. | Click a tile to open it. The small numbers at the bottom count its models, files, tests and chats. The one you opened last comes first. |
| Bring back a saved one | Opens a zip file that was made with Export on an experiment page. | It never replaces an experiment that is here. If the number is taken, the one you bring back gets a new number, and the page tells you so. |
| API connected | Shows whether the lab program is running behind this page. | Green means that it answers. If it says offline, start the lab with ./start.sh in the lab's folder. Nothing you saved is lost. |
| Lab settings | Settings that belong to this computer and not to one experiment. | You find the computer profile, storage, the optional AI assistant, and your keys. Keys are stored encrypted. |

### Step by step

**Start your first experiment**

1. Press Create an experiment and give it a name. Only the name is required.
2. Say what kind of work it is and write down your question.
3. Choose at least one model.
4. Add your files now or later.
5. Open the experiment and follow the list of what is still missing.

**Try a model without an experiment**

1. Press Chat with a model.
2. Choose a model from the list.
3. Ask your question. The first answer takes longer, because the model is loaded into memory.

### Good to know

- One experiment is open at a time, and no page shows anything from another one.
- Everything runs on this computer, unless you connect a service yourself.

### Words

| Word | Meaning |
|---|---|
| Experiment | One piece of work with one question. It is a folder with everything that belongs to it. |
| Model | A language model. It is a large file of numbers that turns text into the next words. |
| Original | A model as it was published. The lab never changes it. |

### Where it is kept

| What | Where |
|---|---|
| Experiments | `experiments/, one folder for each` |
| Original models | `models/, or the model folders you chose` |

### Read more

- [EXPERIMENTS.md](../EXPERIMENTS.md)
- [ARCHITECTURE.md](../ARCHITECTURE.md)

## Experiment

*Plan and set up*

This page holds everything about one piece of work, from the question to the result.

Use it to set up the work, to add files and capabilities, and to see what is still missing.

### How it works

1. **Question.** You write down what you want to find out and what you expect.
2. **Models.** You choose the models this work is about. Models that you make later appear here too.
3. **Data.** You add questions, examples, rules and graphs. Each file is checked when it arrives.
4. **Capabilities.** You define or choose what is added to the model.
5. **Result.** Tests, history and notes show what happened and why.

### The parts of the page

| Part | What it is | How to use it |
|---|---|---|
| Overview | What the experiment is for, what counts as success, its stages, and how far the work has got. | Press Edit the objective to change it. Nothing has to be ticked off. You can also export the whole experiment as a zip file here. |
| Stages | The steps of the work, one after another. | Open a stage to plan it, run it and write down what came out. Each attempt is kept, whether you use it or not. |
| Models | The models this experiment uses, and the ones it made. | Add an original here before you use it. An original is shared, and it is never changed. |
| Data | The questions, training examples, rules and graphs of this experiment. | Drop in files or a zip. The lab guesses the type, checks the content, and adds nothing until you confirm. |
| Documents | Papers, notes and pictures that explain the work. | Click one to read it. You can link a document to a model. |
| Capabilities | What this experiment adds to a model, for example a rule check or a knowledge graph. | Define one from a described method or from a shape, and give it your own files. It belongs to this experiment only, until you share it. |
| Tools | The tools that belong to this experiment. | Open one to see what it does and how to use it. |
| Code | The experiment's own scripts. | Read, change and run a script here. The files of the experiment are read again afterwards. |
| Tests | The results of every test of this experiment. | Read and compare results here. To set up a new test, use the page Tests in the menu. |
| History | What was done, and when. | Use it to find out how a result came about. |
| Notes | Your own notes, and the conclusion. | Press Edit and write down what you found. Both texts are printed in the report. |
| Report | The whole experiment as one document. | Press Build the report. It is put together from the saved records, and it also says what it cannot show. Download it, or build it again after a change. |

### Step by step

**Set up an experiment from nothing**

1. Open Overview and write down your question and what you expect.
2. Open Models and add at least one original.
3. Open Data and add a set of questions with the right answers.
4. Go to the page Tests and test the plain model first.
5. Open Capabilities and add one thing.
6. Test again and compare the two results.

**Get data from somebody else**

1. Open Data and press Download it as a file, under Ask the assistant to draft data.
2. Give that file to a person or to another AI. It explains exactly what is needed.
3. Upload the zip that comes back on the tab Data.
4. Read what the check found, and then confirm.

### Good to know

- What you make in an experiment is private to it. Only you can share it, with a switch.
- Test questions and demo questions are never used for training.
- A final test is opened once, when you have stopped changing things.

### Words

| Word | Meaning |
|---|---|
| Capability | Something that is added to a model so that it can do a task reliably, for example checking an answer against rules. |
| Development questions | Questions you may look at as often as you like while you build. |
| Final test | Questions that stay closed until the end, so that the result is honest. |

### Where it is kept

| What | Where |
|---|---|
| The experiment | `experiments/<its folder>/experiment.yaml` |
| Its data | `data/, knowledge/, documents/ and prompts/ in that folder` |
| Its own code | `extensions/ and plugins/ in that folder` |

### Read more

- [BY-HAND.md](../guides/BY-HAND.md)
- [EXPERIMENTS.md](../EXPERIMENTS.md)
- [DATA.md](../DATA.md)
- [DATA-FORMATS.md](../DATA-FORMATS.md)
- [EXTENDING.md](../EXTENDING.md)

## Models

*Plan and set up*

This page shows every model you can use, where it came from, and what can be done with it.

Use it to get a new model, to add one to your experiment, or to find out what a model is made of.

### How it works

1. **Get.** You download a model, copy one in, or point the lab at a folder where your models already are.
2. **Keep the original.** The lab treats it as an original. You can lock it so that nothing can change it by accident.
3. **Add to the experiment.** An experiment uses only the models that you add to it.
4. **Use or change.** You ask it in Chat, look inside it, or make a changed copy. The copy appears here with its parent.

### The parts of the page

| Part | What it is | How to use it |
|---|---|---|
| The tabs | In this experiment shows the models of the open experiment. Originals shows all published models on this computer. | Download gets a new one. Folders is for models that are on another drive. |
| A model card | Name, size, number of layers, and how much text the model can read at once. | Open shows everything about it. Use in Chat starts a conversation. For a model that was made here, the card also says why it was made and from which model. |
| In memory | Shows which model is loaded right now. | Press Unload to free the memory of the graphics card. The files stay where they are. |
| Download | Searches Hugging Face, a public collection of models, and downloads from it. | Look closer shows size, licence and free space before anything starts. Your search words are sent to huggingface.co. |
| Folders | Tells the lab where else your models are. | Add a folder on any drive. Models in it can be used where they are, without copying them. |

### Step by step

**Download a model**

1. Open the tab Download.
2. Type a name, for example Qwen3-0.6B, and press Search.
3. Press Look closer and read the size and the licence.
4. Press Download. You can leave the page while it works.
5. Open the tab Originals on this computer, and add the model to your experiment.

**Find out what can be done with a model**

1. Press Open on its card.
2. Read the tab Optimizations. It is worked out from the files of this model.
3. Click an entry to see what it does. Nothing starts by itself.

### Good to know

- An original is never changed. Every operation writes a new copy.
- Only models in the safe safetensors format, and GGUF files, are used. The lab never runs program code that comes with a model.
- A model that exists only behind a service on the internet can be tested, but not opened or changed.

### Words

| Word | Meaning |
|---|---|
| Parameters | The numbers a model consists of. More parameters usually mean better answers, more memory and less speed. |
| Safetensors | A file format that holds only numbers and no program code. Models in it can be changed here. |
| GGUF | A file format for compressed models that run with llama.cpp. They are small and fast, but cannot be trained. |
| Adapter | A small add-on made by training. It changes how a model answers while it is attached. |

### Where it is kept

| What | Where |
|---|---|
| Originals | `models/, or the folders you added` |
| Models made here | `models/ inside the experiment that made them, each with a model.json` |

### Read more

- [FORMATS.md](../FORMATS.md)
- [PRUNING.md](../PRUNING.md)

## Knowledge graph

*Plan and set up*

This page draws the things your experiment knows about, and how they belong together.

Use it to check whether your knowledge is complete and correct before a model gets to use it.

### How it works

1. **Your tables or files.** One table holds the things, and one holds the links between them. You can also add a ready graph file.
2. **Graph.** Every thing becomes a dot, and every link becomes a line with a name.
3. **Capability.** A capability picks the facts that belong to a question.
4. **Answer.** The model answers with those facts in front of it, and a check can compare the answer with the graph.

### The parts of the page

| Part | What it is | How to use it |
|---|---|---|
| Graph of this experiment | An experiment can have several graphs. This list chooses which one is drawn. | Beside it you see where the graph came from. |
| The drawing | Dots are things, and lines are links. The colour says what kind of thing it is. | Click a dot to see what surrounds it. Everything else becomes pale. |
| Explore and depth | Finds one thing by its name, and chooses how far to look from there. | One step shows its direct neighbours. Two steps also show the neighbours of those. |
| The links in words | Every visible link as a sentence. | Read it to check the facts. Click one to move on to the thing it points to. |

### Step by step

**Check your knowledge**

1. Choose one thing that you know well in the list Explore.
2. Read its links below the drawing.
3. Ask yourself whether a link is missing or wrong.
4. Correct the table on the tab Data of the experiment. This page only shows the graph.

### Good to know

- A graph is data. It changes no answer until a capability uses it, or until you switch on Graph context in Chat.
- This page never changes the graph.

### Words

| Word | Meaning |
|---|---|
| Knowledge graph | Facts written as things and named links, for example Order 17, belongs to, Customer 4. |
| Node | One thing in the graph. It is drawn as a dot. |
| Edge | One link between two things. It is drawn as a line. |
| Fingerprint | A short code worked out from the whole file. If one letter in the file changes, the code changes. That is how a test can prove which version it used. |

### Where it is kept

| What | Where |
|---|---|
| Graphs | `in the data of the experiment, as a JSON file` |

### Read more

- [DATA.md](../DATA.md)
- [DATA-FORMATS.md](../DATA-FORMATS.md)

## Library

*Plan and set up*

This page holds everything this lab knows about changing and testing models, on three shelves. Only the first shelf holds things that run.

Use it when you want to change a model and need a method for it, when you look for an idea, or when you want to know what a word or a number means.

### How it works

1. **Say what you want.** You choose what you want to reach, such as adding knowledge or making the model smaller.
2. **Check that it fits.** You choose your model. Every card then says whether the method can be used on it now, and what is missing.
3. **Use it.** One button adds the method to your experiment, or opens it in Pipelines with your model filled in.
4. **Prove it.** The card lists what must get better, what must not get worse, and the steps of a fair test.
5. **Write it down.** What happened is kept on the card, so that nobody has to try it blindly again.

### The parts of the page

| Part | What it is | How to use it |
|---|---|---|
| The three shelves | Ready to use holds methods that run in this lab. Look it up is a reference book to read. The third shelf explains the numbers and the tools, and takes in new cards. | Press the shelf that fits your question. The page remembers your choice. |
| What do you want to reach | The five kinds of change to a model, named after their purpose. | Press one to see only its methods. Press it again to see all of them. The i beside the heading explains how the five differ. |
| For which model | Checks every method against one model, from the files of that model. | Choose a model. Each card then says that the method can be used now, what it still needs, or why it does not work. |
| Show | Decides whether ideas that nobody has built yet are listed too. | Leave it on Everything that runs here when you want to get something done. The i beside it explains every status. |
| The cards | One card for each method, with its purpose in one sentence. | Press a card to read how it works, to use it, and to see the steps of a fair test. |
| Search in the book | Looks through every method that is explained in the reference book. | Use one or two plain words, such as rules, graph or verify. |
| What idea is behind it | Groups the entries of the book by the idea behind them, such as logic or knowledge. | The i beside it explains every group in a sentence. The number shows how many entries a group has. |
| What does it touch | Says whether a method changes the model itself or works around it. | Choose Context for methods that only add text to the prompt. Choose Weights or Layers for methods that change the model. |
| What does it do | Says which job the method does, such as checking an answer or training the model. | Two of these jobs run without any code of yours. For the others your experiment gets a file to start from. |
| How settled is it | Says how much the method is used outside research. | Choose In real use when you need something with maintained tools. |
| Only what runs here | Leaves only the entries that this lab can already run. | Open one, and a button leads you to its card on the first shelf. |
| The entries | Every method that matches, with one sentence in plain words. | Press one to read all of it. From there you can use it, or build it in your experiment. |
| Add your own | Puts something new into the library. | You can add an idea, a table with many rows, an answer from another AI, or a finished card. Every card is checked before it is saved. |
| Measures | Everything a test can count, and the question that each number answers. | Read the words after Careful before you trust a number. |
| Tools and benchmarks | Programs and public question sets that were looked at, with their licence and the reason for the decision. | Used means that it is part of the lab. Avoid means that there is a reason against it. Nothing in this list is installed by itself. |
| Model families | What is special about each kind of model, and what was tried on it. | Read the entry of your model before you remove layers, compress it or train it. |
| Inbox | Raw material, such as links, ideas and papers, that is not a card yet. | Put anything in. Turn it into a card by hand, with the assistant, or with any other AI. |
| Upkeep | What is broken, old or unfinished in the library. | The list is worked out again each time you open it. |

### Step by step

**Use a method on your model**

1. Stay on the shelf Ready to use, and press what you want to reach.
2. Choose your model in the list For which model.
3. Open a card that says Can be used on this model now.
4. Read the part Use it. It says what the button will do.
5. Press Add to your experiment, or Open in Pipelines.
6. Follow the part How you know that it helped.

**Build a method from the reference book**

1. Open an experiment.
2. Choose the shelf Look it up, and search for what you need.
3. Press an entry, and read when it should not be used.
4. Press Build it in your experiment, and confirm.
5. Choose its files and settings on the Capabilities tab of the experiment.
6. Go to Tests, and compare the model with it and without it.

**Add your own method**

1. Press Add your own and choose Write a card.
2. Fill in the template. Every line says what belongs there.
3. Press Check and save. The lab says what is missing.

### Good to know

- The first shelf says what runs here. The reference book says what exists in the world. An entry of the book is not proven here.
- The book was researched by an AI from papers and documentation. No expert has reviewed it yet, and its examples are invented.
- A method that only adds text, examples or votes is a general method, and the lab does not call it neuro-symbolic.

### Words

| Word | Meaning |
|---|---|
| Card | One file that describes one method, tool or measure in a fixed form, so that the lab can check it. |
| Target | A number that decides whether a method worked, for example at least 5 points more right answers. |
| Capability | Something your experiment adds to a model, such as facts or a check. You can switch it on and off. |
| Neuro-symbolic | A model that learned from examples, joined with something exact, such as rules, a graph or a solver. |
| Runs here | You can use it now. It has not been proven on a real set of questions in this lab yet. |
| Proven here | It passed a real test in this lab, and the result can be opened. |

### Where it is kept

| What | Where |
|---|---|
| Shared cards | `library/` |
| Inbox | `library/inbox/, only on this computer and not in Git` |
| The reference book | `docs/reference/capabilities.yaml` |

### Read more

- [LIBRARY.md](../LIBRARY.md)
- [TECHNIQUES.md](../TECHNIQUES.md)
- [README.md](../reference/README.md)

## Visualizer

*Change models*

This page opens a model and shows its layers, its parts and its numbers. You can plan a change here and see its effect before anything is made.

Use it before you remove, merge or compress anything, and afterwards to see what really changed.

### How it works

1. **Look.** You see every layer, and you can go down to single heads and channels.
2. **Measure.** You find out which layers matter for your questions, by leaving each one out.
3. **Plan.** You remove, move or switch off layers. This is only a plan, and the model stays as it is.
4. **See the effect.** Size, memory and speed are worked out at once from the files.
5. **Build.** You hand the plan to a pipeline, which makes a new model. The original is never changed.

### The parts of the page

| Part | What it is | How to use it |
|---|---|---|
| The model | Shows which model is open. Click it to open another one. | You see only models that the open experiment uses or made. |
| Colour by | Chooses what the colours of the layers mean. | Type, size and bits are read from the file. Importance needs a measurement, and Trace needs a question that you follow. |
| What changed | Compares this model with the one it was made from, layer by layer. | Use it after training or pruning to see where the model moved. |
| Model tree | The model as a list that you can open step by step. | A layer has an attention part and a feed-forward part. Attention is made of heads, and feed-forward is made of channels. |
| The drawing | One box for each layer, in the order in which text passes through them. | Click a box to choose it, and double-click to look inside. Hold Shift and drag to choose several. Buttons for the chosen layers appear at the bottom. |
| Look | Everything about what you have chosen, with its real numbers. | Choose a layer first. Inside a layer, choose a head or a channel. |
| Measure | Three measurements: which layers matter, what your design does, and how one question travels through the model. | These run the model, so they take time and need memory. You see how far it is, and you can stop it. Use your own texts, because general ones can make an important layer look useless. |
| Effect | Size, memory and speed before and after your plan. | These numbers are worked out from the file. They say nothing about how good the answers will be. |
| Build | Turns the plan into a list of work. | You see every step before it starts. The new model appears in your experiment. |
| Try in Chat | Asks the original and your plan the same question. | It works for layers that are switched off or removed. Moved or added layers can be tried after the model is built. |

### Step by step

**Make a model smaller by removing layers**

1. Open the tab Measure and measure the layers with your own questions.
2. Choose Importance as the colour. Green layers change the answers least.
3. Click a green layer and press Remove.
4. Read the tab Effect to see what you save.
5. Press Try in Chat and compare the two answers.
6. Open the tab Build and start the work.
7. Test the new model on the page Tests.

**See what training did**

1. Open the trained model.
2. Press What changed.
3. Read which layers moved most.

### Good to know

- Nothing on this page changes a model file. Only Build starts work, and it always writes a new model.
- A compressed GGUF file can be looked at, but its layers cannot be changed. Open the original for that.
- Measure with questions like your own. A layer that seems useless for one task can matter for another.

### Words

| Word | Meaning |
|---|---|
| Layer | One step of a model. Text passes through all layers, one after another. |
| Attention | The part of a layer that decides which earlier words matter for the next one. |
| Head | One of several small attention parts that work side by side. Each can look for something else. |
| Feed-forward | The part of a layer that works on what attention found. It usually holds most of the numbers. |
| Channel | One single path through the feed-forward part. Pruning removes the ones that do the least. |

### Where it is kept

| What | Where |
|---|---|
| Saved plans | `configs/ in the folder of the experiment` |

### Read more

- [PRUNING.md](../PRUNING.md)
- [PIPELINES.md](../guides/PIPELINES.md)

## Pipelines

*Change models*

This page makes a new version of a model. You choose the work, and the lab does it in the background.

Use it to train, shrink, compress, combine or check a model.

### How it works

1. **Choose a model.** Everything on this page works on the one model you choose at the top.
2. **Choose the work.** You say what you want to reach, such as smaller, or better at my task.
3. **Set it up.** Every setting is explained and has a normal value.
4. **Check and start.** The lab says whether it fits on the drive and the graphics card. Nothing runs before you press Start.
5. **New version.** A new model appears in your experiment, with its parent and every setting that made it.

### The parts of the page

| Part | What it is | How to use it |
|---|---|---|
| Set up | Four steps from the choice to the start. | Go through them from left to right. You can go back at any time. |
| Running work | What runs now, what waits and what is finished. | Open the log to see what the program writes. You can stop work, and training can go on later from its last saved point. |
| Model versions | Every version as a family tree. | It shows which model was made from which, and why. |
| How it works | The full documentation of every pipeline and every setting. | Read the chapter of a pipeline before you use it for the first time. |

### Step by step

**Make your first changed model**

1. Test the plain model on the page Tests first.
2. Come back here and choose the model at the top.
3. Choose the work and follow the four steps.
4. Read the check before you press Start.
5. Test the new model with the same questions, and compare.

### Good to know

- The model you start from is never changed.
- Change one thing at a time. With two changes at once, nobody can say which one helped.
- Training never uses test questions or demo questions.

### Words

| Word | Meaning |
|---|---|
| Pipeline | A fixed series of steps that turns one model into another one. |
| Quantize | To store each number with fewer bits. The model gets smaller and a little less exact. |
| Prune | To remove the parts of a model that do the least. |
| Fine-tune | To train a finished model a little further with your own examples. |

### Where it is kept

| What | Where |
|---|---|
| New models | `models/ in the folder of the experiment, each with a model.json` |

### Read more

- [PIPELINES.md](../guides/PIPELINES.md)
- [FORMATS.md](../FORMATS.md)
- [PRUNING.md](../PRUNING.md)

## Chat

*Run and test*

On this page you ask a model directly, and you see exactly how each answer was made.

Use it to get a feeling for a model, to compare several, to try out a capability before you test it properly, and as the place from which you start to change a model.

### How it works

1. **Your question.** You write a question. You can also say which answer you expect.
2. **Capabilities.** Everything you switched on adds its part, such as facts from a graph. With everything off, you see the plain model.
3. **The model.** One model answers, or up to six answer the same question side by side.
4. **Checks.** Rules and checks look at the answer, and the lab compares it with the one you expected.
5. **The record.** Every step, every setting and the time it took are kept with the answer.

### The parts of the page

| Part | What it is | How to use it |
|---|---|---|
| Plan | The question of your experiment and its stages. The button names the stage you are working on. | Open it when you are not sure what to try next. From there you can go to a stage, or chat with a model that a stage has made. It is only shown when an experiment is open. |
| The model | Shows which model answers. Click it to choose another one. | In the same menu you set the precision, attach an adapter, or load a new model. |
| Change | The ways to make this model better: add knowledge or checks, teach it, make it smaller, look at its layers, join it with another model, or measure it. | Each button opens the page that does the work, with your model filled in. If something cannot be done with this model, the reason is written there. |
| Chat or Question list | Chat asks one question at a time. Question list asks a whole table of questions and marks the answers. | Use the list when one answer is not enough to judge. You can upload a table or type the questions. |
| Compare | Asks several models the same question and shows the answers beside each other. | Switch it on, and then choose the models. When compared, earlier messages are not sent along, so that every model starts from the same point. |
| Your chats | Begins a new chat, opens an earlier one, or makes something from the chat you have open. | The third button turns your questions into a list that several models can answer, or into examples for training. You check every right answer yourself. The reply of a model is never taken for right by itself. |
| The questions to start with | Example questions from your experiment. | Click one to put it into the text field. They never come from a final test. |
| Graph context | Adds facts from the knowledge graph of the experiment to your question. | It can be used when the experiment has a graph. Ask once without it and once with it, and compare. |
| Parameters | How the answer is written, for example how long it may be and how much chance is allowed. | With temperature 0, the same question gives the same answer. That is best for testing. |
| Capabilities | Switches on what your experiment adds to the model. | Start with everything off. Then switch on one thing at a time. |
| The side panel | Shows how the chosen answer was made: the steps, the time of each, and the speed and memory. | Click the name of the model above an answer to choose it. Open a step to read the full text that the model received. |

### Step by step

**See whether a capability helps**

1. Ask a question with every capability off.
2. Press Capabilities and switch on one of them.
3. Press the round arrow under the last answer to ask the same again.
4. Compare the two answers, and read the steps in the side panel.
5. One question proves nothing. Use the page Tests to be sure.

**Compare two models**

1. Switch on Compare.
2. Choose the second model and press Done.
3. Ask your question.
4. Click the name above each answer to see its time and its steps.

**Turn a chat into a test**

1. Ask your questions one by one, and see which ones are difficult for the model.
2. Press the button Make test questions or training examples from this chat.
3. Choose A list of questions, and write down the right answers.
4. Rewrite questions that only make sense after the one before them, because each question is asked alone.
5. Press Make a list. The list opens, and you choose which models answer it.
6. Press Keep as a question set if you want to use the questions in Tests.

**Go from a chat to a training**

1. Press the button Make test questions or training examples from this chat.
2. Choose Examples for training, and write down the right answer for each question.
3. Press Save. The examples are on the Data tab of your experiment.
4. Press Set up the training. Pipelines opens with the model and the examples filled in, and nothing starts until you press Start there.

**Ask a whole list**

1. Press Question list.
2. Upload a table or type your questions.
3. Say which column holds the question and which one the right answer.
4. Choose who answers, and start.
5. Look through the replies that were marked wrong.

### Good to know

- You can refresh or close the page while a model answers. The lab finishes the answer, and the chat is there when you come back.
- The chosen models, capabilities and parameters are kept in this browser tab. They go back to the start when you load another experiment.
- The first question takes longer, because the model is loaded into memory first.
- A single good answer is not proof. Use Tests before you decide anything.
- When you change a setting, only the next answer changes. Every old answer keeps its own record.

### Words

| Word | Meaning |
|---|---|
| Prompt | The text that the model receives. It is your question together with everything that was added to it. |
| Token | A piece of a word. The model reads and writes in tokens, and one is about three quarters of a word. |
| Temperature | How much chance there is in the choice of each word. 0 always takes the likeliest word. |
| Precision | How many bits are used for each number of the model. Fewer bits need less memory, and can change answers. |
| Trace | The list of steps the lab took for one answer. |

### Where it is kept

| What | Where |
|---|---|
| Chats of an experiment | `runs/ in the folder of the experiment` |
| Chats without an experiment | `runs/` |
| Chats that you removed | `trash/ in the folder of the experiment, or runs/trash/` |

### Read more

- [TECHNIQUES.md](../TECHNIQUES.md)
- [SCORING.md](../SCORING.md)

## Tests

*Run and test*

This page finds out how good a model is, and whether a change really made it better.

Use it before you change anything, and again after every change.

### How it works

1. **Questions.** A list of questions whose right answers are known.
2. **Answers.** Each model answers all of them, under the same conditions.
3. **Marks.** Every answer is compared with the right one, and marked right or wrong.
4. **Score.** The lab counts, and says how sure the score is.
5. **Comparison.** Two tests side by side show which questions were gained and which were lost.

### The parts of the page

| Part | What it is | How to use it |
|---|---|---|
| Set up | Four steps that begin with what you want to find out. | The last step tells you how sure the score can be, and about how long it takes if there are earlier tests to go by. |
| Running | Shows every question as it is marked. | You can leave the page. You can also stop a test, and it keeps the answers it already has. |
| Results | Every finished test, with its score and the range in which the true score probably lies. | Open one to read every answer, step by step. |
| Compare | Two tests side by side. | The page says in words whether the difference is real or can be chance. |
| How it works | The full documentation, with every goal, every measure and every word. | Read How tests work first. |

### Step by step

**Prove that a change helped**

1. Test the plain model on your development questions.
2. Make one change.
3. Test again with the same questions.
4. Open Compare and choose the two tests.
5. Read which questions were lost, and not only the average.

### Good to know

- Two tests can be compared only when they use the same questions and the same way of marking.
- With few questions, a difference is often chance. The page says so.
- A final test is opened once, at the end.

### Words

| Word | Meaning |
|---|---|
| Score | The share of questions that were answered correctly. |
| Likely range | Where the true score probably lies. More questions make it narrower. |
| Baseline | The result of the unchanged model. Every change is compared with it. |

### Where it is kept

| What | Where |
|---|---|
| Tests | `tests/ in the folder of the experiment, one folder for each test` |

### Read more

- [TESTS.md](../guides/TESTS.md)
- [SCORING.md](../SCORING.md)
