---
name: create-experiment
description: Create a new experiment in this lab and fill in its plan. Use when someone wants to start, set up or plan an experiment.
---

# Create an experiment

1. Ask what is missing, a few questions at a time: a name, the question to answer, what the person expects, and which models to use. Do not fill gaps yourself.
2. Choose the goal: `measure`, `compare`, `capability`, `optimize`, `train` or `open`.
3. See which models are here with `./start.sh status` and which capabilities exist with `./start.sh experiment kinds`.
4. Create it:

   ```bash
   ./start.sh experiment create "NAME" --goal GOAL --question "..." --expect "..." --models MODEL --capabilities KIND
   ```

5. Run `./start.sh experiment show EXP-NNN` and tell the person which steps are still open.

Do not run a test or pipeline as part of creating an experiment.
