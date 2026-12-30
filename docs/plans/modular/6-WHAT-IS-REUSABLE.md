# What became reusable, and what could not

This records one piece of work: separating what belongs to **one experiment** from what the **lab** shares, and saying plainly what could not be separated and why. Every line here was checked against the code on the day it was written. Nothing is predicted.

---

## 1. The rule this lab now follows

> An experiment owns its data, its files, its code and its tests. The lab owns only what every experiment can use.
> The lab asks an experiment's task what it offers. It never asks which use case it is.

A test enforces the second sentence. `tests/test_isolation.py::test_the_lab_never_branches_on_which_plugin_an_experiment_uses` reads every file under `lab/` and fails if any of them compares `experiment.plugin` to a name, or imports one experiment's plug-in. That is exactly the mistake that put one customer's schema into the shared app, and it cannot come back silently.

---

## 2. What was app-owned and is now experiment-owned

| What | Was | Is now |
|---|---|---|
| The mentor use case, 629 lines | `lab/usecases/mentor.py`, loaded into the app for everyone | `experiments/exp-000-compression-and-first-checks/plugins/mentor.py`. Only EXP-000 can see it |
| Its test, 203 lines | `tests/test_mentor.py` | `experiments/exp-000-compression-and-first-checks/tests/test_mentor.py`, still run by `./start.sh check` |
| Which controls a run may use | `if experiment.plugin == "mentor": return ["rules", "keywords"]` in `lab/benchmark.py` | `task.controls()`. The base task offers `rules` when the experiment has a rules file; the plug-in adds `keywords` |
| Drawing the organisation graphs | `lab/graph.py` imported `Tables` from the mentor module and held a `COLUMNS` map for its record types | `task.graphs()` and `task.graph(id)`. The layout maths stayed in `lab/graph.py` as `columns()`, reusable by any task |
| Checking the data | `lab/data.py` was 120 lines about one use case | `task.check()`. Works on every experiment |

Nothing was deleted. Every file still exists and still runs; it lives in the folder that owns it.

---

## 3. What the lab gained, because it had to be made generic

Making something experiment-owned forced a generic version into the lab. These are new and shared:

| New, in the lab | What it does | Who benefits |
|---|---|---|
| `experiments/<id>/extensions/*.py` | A capability kind only that experiment can use. Read again whenever the file changes, so you edit and refresh. A file that will not load is reported by name on the experiment's page | Every experiment |
| `allowed` in `experiment.yaml` | The shared kinds this experiment works with. Empty means all of them. A kind already held keeps working after the list narrows; it just cannot be added again | Every experiment. It is how a new engineer sees five relevant methods instead of nineteen |
| `experiments/<id>/plugins/<name>.py` | How this experiment asks and grades. `TASK = YourClass` and the name in `experiment.yaml` is the whole wiring | Every experiment |
| `ExperimentTask.check()` | Reads every question set, counts matched pairs, flags answers nobody reviewed, and fails when one question appears in two splits | **EXP-001 had no data check at all before this. It has one now, and it found that all three of its answers are unreviewed** |
| `ExperimentTask.rows_for_training()` | Reviewed questions as prompt/answer rows with the capabilities applied, refusing test and demo sets | Every experiment. It was mentor-only |
| `ExperimentTask.controls()` / `control()` | Software that answers without a model | Every experiment with a rules file |
| `graph.columns(g, order, describe)` | Lays a graph out left to right, one column per kind of node | Any task that builds a graph from records |
| `usecases.module(key, name)` | Loads an experiment's plug-in so its own test can import it | Every experiment that writes a test |
| `conftest.py` at the root | Every test, the lab's and an experiment's, runs on a copy | Every test |

That last one was a bug I made and then caught: moving the mentor test into the experiment folder put it outside `tests/conftest.py`, so it wrote into the real experiment instead of the copy. It damaged `experiment.yaml` and left four stray files. I restored the file from git, deleted the strays, and moved `conftest.py` to the root so it covers both trees. The mistake is worth recording because the cause is general: **a conftest only covers its own folder and below.**

---

## 4. The front end

| New or changed | What it does |
|---|---|
| `web/src/Methods.tsx` (new) | The 555 described methods as a page you can browse, on two axes with counts on every tile: what kind of method it is (13 families), where it acts on the model (10 places, with the five that change the model itself marked), what shape the part is (15 templates), and how settled it is. Any method opens its full description in place |
| `Entry` in `web/src/Explain.tsx` | Was private to the dialog. Now exported, so the dialog, the browser and the new page all show one description from one source |
| Information icons on every capability and optimization | In the new-experiment wizard and on the Add a capability dialog. Before this you had to already know what "Semantic parsing" meant to tick it |
| "Browse every known method" in the wizard | The catalogue, from inside the setup, at the moment you are choosing |
| `kinds` is fetched per experiment | `GET /api/kinds?experiment=EXP-00X`. The forms offer what that experiment may use, its own private kinds included. Before, every form offered the global list |
| "This experiment's own code" on the Experiment page | Names the experiment's folder and lists `plugins/*.py` and `extensions/*.py` with what each is, plus any file that would not load |
| `.notice`, `.axis`, `.tile` in `style.css` | New classes. **No existing class changed.** I nearly gave every `.warn` in the app a boxed background; I caught it and scoped the new style to its own name instead |

---

## 5. What I could **not** make generic, and what to do instead

These are honest limits, not work left undone out of laziness. Each has a place to live.

| What | Why it cannot be shared | Where it lives, and how you know what it does |
|---|---|---|
| The eligibility rules in `mentor.py` — `reference()`, `Case.walk`, `Case.verify` | They encode one association's policy: roles, years, availability, market. There is no generic form of "who may mentor whom" | `experiments/exp-000.../plugins/mentor.py`. The Experiment page names the file and says what it is for |
| Its answer schema — `Criteria`, `Prediction`, `Key` | A fixed set of fields and allowed values for one decision | The same file. The generic path for a new experiment is a `schema` file plus the `constrained_output` capability, which needs no code |
| `COLUMNS` — which column each record type is drawn in | Depends on that use case's record types | The plug-in passes it to the shared `graph.columns()`. The maths is shared; the map is not |
| `keyword_criteria()` — guessing fields from words | Tuned to this vocabulary | The plug-in, behind `controls()` |
| The nine model-operation pipelines (prune, quantize, convert, train) | These are genuinely shared and already are. They are listed here so the list is complete, not because they are a problem | `lab/operations.py` and `lab/pipelines.py` |

**The rule for a reader:** if you open an experiment and see a file under "This experiment's own code", that file is specific to it. Everything else in the app is shared.

---

## 6. The scripts in `.admin-local`, and what is worth lifting

The owner asked me to look at `.admin-local/neurosymbolic-slm-experment-1/mentor-data/`. I read it and took **structure only**. No data, no names and no content from that folder is in any commit, and the folder is untouched.

It holds 313 files and about 1,750 lines of Python across eight scripts. It is not a one-off: `build/graphs/` holds **two** organisations built by the same code, which is the proof that the pipeline is already use-case-independent underneath.

| Script | Lines | The reusable idea | Status in the lab |
|---|---|---|---|
| `manage.py` → `validate_pack` | 184 | A **manifest that hashes the built files, their sources and the code that made them**, so a data pack cannot drift without being caught | The lab hashes each resource (`sha256` on every `Resource`) but has **no pack-level manifest over code + source + output**. Worth adding |
| `pipeline.py` | 783 | sources → seed → build → splits → keys → runner → checks → review, as named stages with content hashes | Partly present, spread over `lab/workspace.py`, `lab/data.py` and `lab/quality.py`. **Not yet one named chain** |
| `synthesize.py` | 395 | **Reproducible fiction from a seed**: made-up data that never reads anything real, and regenerates identically | Not in the lab. This fits the lab's rule against inventing results while still needing demo data, and it is the single most reusable thing in the folder |
| `contract.py` | 29 | A typed request/prediction contract | Generic form: build it from the experiment's own `schema` file instead of Python. The lab already has a `schema` resource kind |
| `check_records.py` | 89 | Validate every envelope, and **emit the JSON Schema from the same definition** | Not in the lab. Would remove the chance of the checker and the schema disagreeing |
| `audit_run.py` | 107 | Join a finished run to its source families **without rewriting predictions** | `lab/quality.py` has the family idea; the read-only join does not exist |
| `check_tokens.py` | 46 | Refuse to run unless the model kit matches **byte for byte** | `lab/originals.py` guards originals. Extending the same idea to a run's inputs is a small step |
| `test_data.py` | 114 | The pack validates itself | Matches what `./start.sh check` does |

I have **not** implemented these. They are a proposal with a measured basis, and they would be the next piece of work. The three I would do first, in order: `synthesize` (reproducible demo data), the pack manifest, and schema-from-contract.

---

## 7. The extension points, proved end to end

The separation was built and tested. It was then **used**, as a new engineer would use it: a scratch
experiment was created through `./start.sh experiment create`, given a capability the lab had never
heard of and a way of asking and grading of its own, run, checked in a browser, and deleted again.
Nothing in `lab/` was touched to make it work. What that exercise proved, and what it broke:

| Tried | Result |
|---|---|
| A capability kind written only in `experiments/<id>/extensions/` | Offered to that experiment, to no other, and to nobody when no experiment is named |
| Editing that file while the lab ran | Read again, no restart |
| Breaking that file on purpose | Named on the experiment's page; the sound kinds kept working |
| Another experiment borrowing it | Refused, in a sentence that says why |
| A way of asking and grading of its own, with records the lab cannot read as questions | Ran: its own questions, its own control to beat, its own lines in the data check |
| Its own test in `experiments/<id>/tests/` | Run by `./start.sh check` with the rest |

What it broke, all now fixed:

1. **A plug-in could not be chosen.** The guide said to write it into `experiment.yaml` by hand, which
   the project rules forbid. Neither the app nor the terminal could set it. Now: a chooser on the
   Capabilities tab and `./start.sh experiment plugin EXP-00X <name>`, which accept only a file the
   experiment actually has.
2. **The offered-methods list had no control.** `allowed` existed in the file and in the API, and
   nowhere a person could reach. Now: tiles on the same tab, and `./start.sh experiment offers`.
3. **A table was handed to a plug-in as raw text,** while every other kind of record file was parsed.
   Now it is parsed like the rest.
4. **One wrong word in a new capability broke the whole page** with "Not found". `where`, `stage`,
   `status` and the file kinds a capability needs are now checked while the file is read, so the
   mistake is reported against that file by name.
5. **A broken file in the shared `lab/extensions/` stopped the lab from starting at all.** Now it is
   reported on the experiment page and everything else still runs. That path had never held a file,
   so it had never been exercised; it was tested by putting one there.

6. **"Other data" could not be read by the code it exists for.** That kind accepts `.json`,
   `.jsonl`, `.yaml` and `.sql` and is described as data in a shape of its own, read by an
   experiment's own code — and `read()` refused every one of those extensions. They are parsed now,
   so a capability can bring its own format.

Three smaller ones: a new experiment's folder was empty, with no sign of where code went — it now
comes with `extensions/`, `plugins/`, `tests/` and a README that says what belongs in each; the
Capabilities tab read the **selected** experiment's method list instead of the one being viewed, so
a private capability vanished from the page whenever a different experiment was loaded; and the
Overview tab still named the old path `lab/usecases/<name>.py` for a plug-in that had moved.

## 8. What is still open

- **Custom scripts uploaded through the app, per experiment.** The mechanism now exists on disk — anything in `experiments/<id>/extensions/` is loaded for that experiment only. Uploading one through the browser means running code the lab did not write, so it needs a deliberate decision about what that means on a shared machine. Not built. The owner's call.
- **The generic data pipeline** from section 6. Not built.
- **In-app documentation.** The owner's other project uses **Fumadocs** (`fumadocs-core`, `fumadocs-mdx`, `fumadocs-ui` 14.7.7, MIT). One constraint found and not yet solved: Fumadocs 14's UI package is built for Next.js, and this lab's front end is Vite + React. Either `fumadocs-core` with our own shell, Fumadocs 15 which supports other frameworks, or a separate docs app. Not started; agreed as its own project.
- **The interface items** listed in [5-EXPERIENCE-GAPS.md](5-EXPERIENCE-GAPS.md): fields without explanations, reads that still fail silently on some pages, two mouse-only charts.
Nothing is left failing. Two tests that write model shards (`test_workstation.py::test_variants_of_published_files_load_again` and `test_experts.py::test_each_expert_keeps_its_own_weights_and_the_router_finds_it`) each failed once while a development server of mine was running beside the suite, and each passed alone. With those servers stopped the whole check is green: ruff clean, 617 Python tests, 31 front-end tests, the build. The cause was contention for the disk on this machine, not the code. Worth knowing when a run fails on a busy computer.
