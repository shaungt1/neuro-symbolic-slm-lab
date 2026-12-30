---
name: run-experiment
description: Run scored tests of an experiment in the right order and compare them. Use when someone wants to test, benchmark or compare models or capabilities.
---

# Run an experiment

Get permission first. Tests use the GPU and block chat.

1. Run `./start.sh experiment show EXP-NNN` and `./start.sh quality EXP-NNN`. Stop if there are problems.
2. Test the plain model:

   ```bash
   ./start.sh benchmark run --experiment EXP-NNN --model MODEL --set SET_ID --label "plain"
   ```

   Add `--precision gguf` for a GGUF model. Add `--allow-draft` only if the person accepts unreviewed answers, and say so in the result.
3. Run the same questions with one capability: `--techniques ID`. Then combinations: `--techniques ID1,ID2`.
4. Compare: `./start.sh benchmark compare ID1 ID2`. Then `./start.sh verdict ID1 ID2` says whether the change met the targets on its library card. Report "not enough evidence" as exactly that.
5. Leave the final test set until everything is decided. Opening it locks the plan.

While the app is open, start tests from its Benchmarks page instead, so that they wait their turn for the GPU.
