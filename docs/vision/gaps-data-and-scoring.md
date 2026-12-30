# Gap analysis: data, scoring and the library

State of 29 December 2026. It compares what was asked for and planned with what the lab can do. Everything under "Built" was tested by code, and the pages were also tried in a browser unless a line says otherwise.

**In short:** you can bring in data in five ways, score it with and without an AI, and get an honest verdict on whether a change worked. The largest gap is not software. **No method has been proven here yet**, because that needs real tests on your own questions.

## 1. Getting data in

| Asked for | State |
|---|---|
| By hand, with AI in the app, with AI outside it, with an agent in the code editor | **Built.** All four end at the same checks. See [DATA.md](../DATA.md) |
| Tables with any column names | **Built.** The lab guesses the columns, you correct them |
| Public test sets | **Built.** 15 sets are ready to use, any other on Hugging Face by name. Licence, version and date are written down |
| Turn documents into structured data | **Partly.** The assistant reads text and PDF and drafts files. There is a template that names the source page of every answer. Scanned pages and complicated tables are not read |
| Know what is in the data | **Built.** Topics, answers, near copies, leaks into the training data, private text, and how small a gain the set can show |
| Recognize completely reworded questions | **Missing.** Needs a small meaning model |

## 2. Scoring

| Asked for | State |
|---|---|
| Accuracy, precision, recall, F1, false positives and negatives, intent | **Built**, each with its likely range |
| Meaning | **Built.** An AI judge that must pass an exam first, or your own marks |
| Golden sets | **Built.** Checked by a person, with a fingerprint, and a final test that is opened once |
| Did a change work? | **Built.** Supported, rejected or not enough evidence, against targets written down before the test |
| Same answer when asked again | **Built.** Comes with Majority vote |
| Is the model's confidence honest? | **Built.** Uses how many of its own answers agree. It needs about 100 questions to mean something |
| General skills after a change | **Built.** Any test on a public set |
| By topic, score against size or speed, tables for Excel | **Built** |
| Why were answers wrong? | **Built** as a skill for agents: `diagnose-failures` |
| Following instructions, such as "use three sentences" (IFEval) | **Missing.** Needs about 25 small checks |
| Named test suites, such as quick, standard, full | **Missing.** Today you choose sets and capabilities each time |
| Warning when a saved result is out of date | **Partly.** A comparison refuses changed questions. The list of tests does not show it |

## 3. Methods

| Asked for | State |
|---|---|
| Add capabilities and optimizations without changing the app | **Built.** Cards, templates, and four ways to add them |
| Ask several times and vote | **Built** |
| Check an answer with rules or a graph, and let the model try again | **Built.** Tested with made-up answers, not yet with a real model |
| Library that grows every day | **Built.** `./start.sh library work` drafts cards from the inbox, and the skill `curate-library` does whole rounds. You accept each card |
| Calculator, solver or search as a tool | **Missing.** The next neuro-symbolic step. Z3 is the first choice for logic |
| Route easy questions to a small model | **Missing** |
| Push a model's behavior without training (steering) | **Missing.** Research, only for original models |
| Mixture of experts from your own models | **Built, not yet tried on a real task.** Combine two to four models of the same shape, see which experts your texts use, remove the others |
| Learn from pairs of a better and a worse answer (DPO) | **Built, not yet tried on a real task.** |

## 4. Packages: what we use, and what to add when

Each of these has a card in the library with version, licence and reason. The rule: a package is added when something needs it, because each one is more to update and more that can break.

| Area | Used now | Add when |
|---|---|---|
| Scores and statistics | Our own formulas, checked against SciPy and scikit-learn | statsmodels: when several influences must be separated in one test |
| Benchmarks | Public sets, marked by the lab | LM Evaluation Harness: when a score must be comparable with published ones. In its own environment |
| Agents and tools | None | Inspect AI: with the first tool-use experiment |
| Data analysis | Our own profile, and CSV for any program | DuckDB: from some hundred thousand rows |
| Finding doubles | Comparing words | datasketch: for very large sets. sentence-transformers: for reworded questions |
| Documents | pypdfium2 | Docling: for tables, scans and complicated PDFs. It downloads its own models |
| Private data | Patterns for e-mail, phone, keys, bank numbers | Presidio: before real customer data is used |
| Many people marking | Review sheets | Label Studio: from hundreds of answers |
| Logic | Our own rule engine, networkx | Z3, then clingo for rules with exceptions |

**Tried or looked at and not taken:** BERTScore, because a comparable small model missed wrong numbers and the word "not". ROUGE, because it only counts words. MLflow, because every run is already kept as files. HumanEval, because it runs code that a model wrote.

## 5. What to do next, in this order

1. **Run one real experiment to a verdict.** The plain E2B against its 4-bit version, on 100 or more of your own questions. This shows more than any new feature.
2. **Have your right answers checked.** You alone are enough to begin with.
3. **Test Majority vote and Check and try again** on the same questions. Both are ready.
4. **Build the logic solver as a tool.** It fits the idea of the lab best.
5. **Test suites and the out-of-date warning.** Useful once there are many tests.
6. **A small meaning model** for reworded questions and as a cheap first judge. It has to be downloaded, so that is your decision.

## 6. Limits to keep in mind

- Public questions may have been seen in training. They are good for before and after, not as proof of skill.
- A judge that passed its exam still makes mistakes. The lab shows how many.
- "Near copy" compares words, not meaning.
- The checks for private text find common patterns. They are not a guarantee.
