# Changes

The newest first. Every step is also in the Git history. There are no numbered releases yet.

## 29 December 2026

### New

- **Start screen** with four tools and all experiments, and a guided setup for a new experiment.
- **Visualizer** to see, switch off, move, copy and remove layers, estimate the result and run it as a list of jobs.
- **Question lists in Chat**: load a table, ask a model, have every reply marked, and keep the list as a question set.
- **Everything about a model** on one panel, with the optimizations that fit it.
- **21 file formats**, and checks of every compressed copy.
- **Library** of methods, tools and measures, with import from tables.
- **Verdicts, AI judges with an exam, data profile, public question sets.**
- **Training:** preferences (DPO), mixture of experts, averaging, training curve, going on after an interruption, several values of one setting.
- **Speed switches for GGUF:** four answers at once, and guessing ahead from the text.
- **Training in the cloud**, off at first: one run on a rented AWS computer, with a highest price you agree to. Not yet tried in a real account.
- **Save and restore** of whole experiments.
- **Originals** are locked and fingerprinted. Models can be used from any drive.
- **The vision**, its checklist and the roadmap in `docs/vision/`.

### Changed

- Everything belongs to an experiment. The first tests moved to EXP-000, the small demo to EXP-001.
- Pages hear about changes at once instead of asking again and again.
- Saved keys are encrypted.

### Fixed

- An experiment marked local only could still be published with Git. The lab now tells Git to leave its folder out. Files that Git already knows must be removed from it by hand.

### After updating

Run `./start.sh setup`, because packages changed, and then `./start.sh all`.
