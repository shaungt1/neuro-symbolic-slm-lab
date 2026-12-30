# Working with experiments

An experiment is a folder that holds everything about one question: what you want to know, the models, the data, the documents, what you add to the model, and every result. You load one at a time. Nothing from any other experiment is shown.

## Create one

**In the app:** press **Create an experiment** on the start screen. The steps ask for a name and description, what kind of work it is, your question, the models, the capabilities, the optimizations you plan, your files, and how answers are marked. Anything the lists do not offer goes under **Something else**, and stays on the to-do list. Only the name is required. You can change the rest later.

An experiment points to its original models. It does not copy them when you create it, because every operation makes its own copy when it first changes something. To have a complete second copy from the start, open the model on the Models page and press **Make a full copy** on the tab **Place and protection**.

**From a terminal:**

```bash
./start.sh experiment create "Does it know the limits?" --goal capability --question "Can E2B apply our age rules?" --models e2b
./start.sh experiment add EXP-002 rules.json --source "Member handbook" --made-by "Your name"
./start.sh experiment capability EXP-002 rules --use rules=rules
./start.sh experiment show EXP-002     # what it holds and what is missing
```

The lab gives each experiment the next free number, such as `EXP-002`. The number never changes. The name can.

| Kind of work | Choose it when |
|---|---|
| Test a model as it is | You want to know what a model can already do |
| Compare models | You want to give the same questions to several models |
| Add a capability | You want a model to do something it cannot do reliably now |
| Optimize a model | You want it smaller or faster |
| Train or adapt a model | You want to change the model with your own examples |
| Not sure yet | You want to start and decide later |

The profile's **Overview** lists what this kind of work still needs. Steps marked optional do not block anything.

## The order that gives you answers you can trust

1. **Test the plain model first.** Every capability is off when you load an experiment. This result is what everything else is compared with.
2. **Add one capability and test it alone.** Then you know what it does by itself.
3. **Test combinations.** The Benchmarks page can queue them for you: each one alone, one more each time, all together, or all but one.
4. **Compare.** Look at the questions that were lost, not only at the average.
5. **Change the model last.** Prune, train or compress a copy, then run the same questions again.
6. **Open the final test once**, when you have stopped changing things.

[SCORING.md](SCORING.md) explains marks, judges, likely ranges and verdicts.

## Add your data

Open the **Data** tab. Drop in files or a zip, or write a file in the page. The lab guesses each type and checks the contents. It adds nothing until you confirm.

- **What must be in each file:** press the eye beside a type, or read [DATA-FORMATS.md](DATA-FORMATS.md).
- **Your table has other column names, or you want a public question set:** press **Match the columns** or open **Take questions from a public test set**. See [DATA.md](DATA.md).
- **You do not have the data yet:** go to **Overview** and press **Download the brief**. It gives you complete instructions to hand to another person or another AI. When the files come back, upload the zip.
- **Have a person check the answers.** Until then, scores are marked as unreviewed. Under **Have the answers checked** you can download a sheet that hides the expected answers, fill it in, and upload it again.

Each question set has a purpose:

| Purpose | Use |
|---|---|
| Development | Look at it as often as you like while you build |
| Final test | Open it once, at the end |
| Demo | A few examples. Never counts as proof |
| Calibration | Typical prompts that pruning and quantization watch |

## Add documents

The **Documents** tab shows PDFs, pictures and text files as thumbnails. Click one to read it. You can link a document to a model, and it then also appears on that model's page.

## Use something from another experiment

In **Capabilities**, use **Copy one from another experiment**. The capability and its files are copied. Changing the copy does not change the original.

## Chat without an experiment

Close the experiment in the header. You can still chat with any original model. Those chats are kept in `runs/`. Graphs, capabilities, pipelines and tests need an experiment.

## Add a model

| Way | How |
|---|---|
| In the app | **Models**, then **Download**. Search, look at the size and licence, and start it |
| Terminal | `./start.sh search qwen 0.6b`, then `./start.sh download Qwen/Qwen3-0.6B` |
| By hand | Make `models/my-model/` and copy in `config.json`, `tokenizer.json`, the other tokenizer files and all `.safetensors` files. Then open **Settings** and press **Refresh** |

If a model asks you to accept a licence, do that on its Hugging Face page and add a Hugging Face key in Settings, on the Keys tab.

## Pack it up

On **Overview**, **Export as zip** makes one file of the experiment with its definition, data, documents, tests and chats. Model weights are left out because they are very large. The record of how each one was made is included.

## Conclude it

Write what you found under **Notes**, and set the status to concluded. Everything stays readable.
