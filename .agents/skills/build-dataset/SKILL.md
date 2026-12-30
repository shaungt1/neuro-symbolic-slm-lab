---
name: build-dataset
description: Prepare questions, training examples, rules, graphs or other data files for an experiment. Use when data must be written or turned into the right format.
---

# Build data for an experiment

1. Run `./start.sh experiment brief EXP-NNN`. It has the goal, the needed files, exact formats and rules.
2. Ask the person the questions in "Before you start". Collect their sources.
3. Look for something that exists already, before you write anything:
   - A table from the person: `./start.sh import look FILE`, then `./start.sh import add EXP-NNN FILE --set prompt=COLUMN --set answer=COLUMN --source "..." --made-by "..."`.
   - A public question set: `./start.sh library tools` lists the known ones. `./start.sh import look OWNER/NAME` shows any other. Ask the person before you add one, and tell them that models may have seen it in training.
   - A document: read it, and put the page or section behind every question into its `source` field. Use [the template](template.md).
4. Write facts and rules first, then questions. Use only facts from the sources. List gaps instead of guessing.
5. Cover every outcome, cases around each limit, and pairs that differ in one fact. Keep training and test questions about different names and facts.
6. Check each file with `./start.sh formats check FILE`.
7. Add it. Say honestly where it came from and that you wrote it:

   ```bash
   ./start.sh experiment add EXP-NNN FILE --split development --source "..." --made-by "AI draft by ..."
   ```

8. Follow the `check-data` skill.

`--split` is only for question sets. Formats: `docs/DATA-FORMATS.md`.
