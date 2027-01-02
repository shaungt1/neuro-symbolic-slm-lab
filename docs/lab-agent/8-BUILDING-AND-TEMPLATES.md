# 8. Building things, and turning them into templates

## 8.1 What the agent can build

Each row uses addresses that exist today, unless it says otherwise.

| You want | What the agent does | Addresses it uses | Needs your yes |
|---|---|---|---|
| A new experiment | Asks what you want to find out, proposes name, question, success and stages, makes it | `POST experiments`, `PATCH experiments/{key}`, `POST …/stages` | Yes |
| An experiment like an earlier one | Shows which parts can travel, and copies those you choose | `GET reuse`, `POST experiments/from` | Yes |
| Your data in the right form | Looks at the file, proposes which column is which, shows the result before it is kept | `POST imports/look`, `POST imports/try`, `POST …/imports`, `POST …/uploads` | Yes, to keep it |
| A capability | Finds methods that fit, says what each needs, fills in the form, tries it without a model | `GET framework/recommend`, `POST …/capabilities/new`, `GET …/trial/{rid}` | Yes |
| A capability nobody has described | Describes it as a design: its kind of work, its properties, its files. Writes the first program when one is needed | `GET shapes`, `POST …/designs`, `POST …/designs/{ident}/starter` | Yes, and it shows the program |
| A knowledge graph | Proposes things and links from your records or a text. You see it drawn first | `GET …/graph-map`, `POST …/graphs/generate`, `PUT …/graphs` | Yes |
| A changed model | Chooses the pipeline with you, checks it, shows size, time and what gets worse, then starts it | `POST pipelines/review`, `POST jobs/check`, `POST jobs` | Yes, always |
| A changed layer plan | Works out what the changed model would be like, and opens it in the Visualizer | `POST models/{model}/design`, the screen line | Not for the drawing. Yes for building it |
| A fair test | Chooses questions and models, says how sure the score will be, starts it, and compares | `POST tests/review`, `POST jobs`, `GET tests/verdict` | Yes, to start |
| A report | Puts together what the experiment holds. Adds no number of its own | `GET …/report`, `POST …/notes` | Yes, to keep a note |
| A library card | Writes a card from a paper or a link. The lab checks every name and number in it | `POST library/check`, `POST library/cards` | Yes |
| A way to ask or to mark | Writes a draft of the program | Needs a new address, see [4.4](4-WHAT-IS-MISSING.md) | Yes, and it shows the program |

## 8.2 How it builds

Always the same five steps, so that you know where you are:

1. **Ask.** At most three questions at a time, only about what it cannot find in the lab.
2. **Show.** The plan in plain words: what will be made, from what, and what it costs.
3. **Check.** The lab checks the plan before anything is saved. The checking addresses exist already.
4. **Do.** After your yes, one action after another. Each is shown as it happens.
5. **Open.** It opens the result and says what is still missing.

If a step fails, it stops, says what was done and what was not, and offers to take it back.

## 8.3 Templates that exist today

| Template | Where | Who can make one |
|---|---|---|
| The design of an experiment: what it measures, its limits, how it marks, the shape of its stages | Any experiment can be the start of the next one | Everybody |
| A capability for every experiment | The switch on its card, kept in `templates/capabilities/` | Only the owner |
| Settings of one pipeline | Saved under a name in the experiment | Everybody |
| Empty library cards | `library/templates/` | Part of the lab |

**What is missing:** a template for a whole piece of work, such as "make a model smaller and prove that it is still good". Today each part has a template, and the order has none.

## 8.4 The new template: a recipe

A recipe is a list of steps with blanks. The agent, you or a script can follow it. It holds no result, no data, no model and no program.

```yaml
id: smaller-and-still-good
name: Make a model smaller and check that it is still good
what: Measures a model, makes a smaller copy, and asks both the same questions.
needs:                     # the blanks, asked before the first step
- {name: model, kind: model, ask: "Which model do you want to make smaller?"}
- {name: questions, kind: question set, ask: "Which questions should both answer?"}
- {name: method, kind: choice, from: GET formats, ask: "Which way of making it smaller?"}
steps:
- {name: Look first, do: POST tests/review, with: {model: "{model}", set: "{questions}"}}
- {name: Measure the model as it is, do: POST jobs, with: {pipeline: benchmark, model: "{model}", set: "{questions}"}, keep: before}
- {name: Make the smaller copy, do: POST jobs, with: {pipeline: "{method}", model: "{model}"}, keep: small}
- {name: Measure the copy, do: POST jobs, with: {pipeline: benchmark, model: "{small}", set: "{questions}"}, keep: after}
- {name: Say whether it is still good, do: GET tests/verdict, with: {before: "{before}", after: "{after}"}}
done: The verdict of the last step, in plain words, with a link to both tests.
source: {made_by: "", from: "", at: ""}
```

The names of the values are an example of the form. They are made exact when the first recipe is built, and the lab checks them against the addresses.

**How a recipe is made**

- From work you just did: "Make a recipe of this." The record of actions has every step in order. The agent takes out names, files and results, and asks what should become a blank.
- By hand, as a form with one line for each step.
- By the agent from your description. It is then a draft until you have followed it once.

**The rules of a recipe**

1. It is private to its experiment first. Only you share it, with the same kind of switch that capabilities have.
2. It is checked when it is saved: every address exists, every blank is asked for, every value fits.
3. Each step keeps its own level. A recipe never gives permission in advance.
4. It names no use case. When the lab finds the name of a file, a person or an experiment in it, it asks before saving.
5. It has a version. An experiment notes which version it followed.

**What has to be built:** a folder `library/recipes/` for shared ones and `recipes/` in an experiment for private ones, one check, four addresses (list, read, save, follow), and a shelf in the Library.

## 8.5 Gap check of this part

| Question | Answer |
|---|---|
| Does it work for any use case? | Yes. A recipe has blanks instead of names, and the builder uses the same forms as you |
| Can everything in 8.1 be done by hand as well? | Yes, except the program for asking and marking, which today needs a file in a folder |
| Does a new method need a change of the application? | No. It is a design in the experiment (requirement 3.2) |
| Can a template carry private data out? | The check looks for names and files. It can miss something written in free text. You read it before you share it |
| Model work while the interface is not finished | The agent follows the same stop. Recipes that train or shrink can be written now and followed later |
