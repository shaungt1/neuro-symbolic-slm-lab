# plan/

Everything the owner has required, written down so it survives between sessions and so any
agent can be pointed at it.

**Order of work is fixed: the interface first, then the method, then the documentation, then
the owner's use case.** No model work until phase 1 is finished and the owner has seen it.

| File | What it is for |
|---|---|
| [UX-RULES.md](UX-RULES.md) | **Read before opening any file in `web/src/`.** The rules every page must meet, and the six questions to ask of every component |
| [GAP-EXPERIMENTS-UI.md](GAP-EXPERIMENTS-UI.md) | What is wrong with the experiment section today, with file and line for every finding |
| [TODO.md](TODO.md) | The ordered work list, phase by phase |
| [SCIENTIFIC-METHOD.md](SCIENTIFIC-METHOD.md) | One model per stage, the precision ladder, sample size, loss, and how a difference is judged real |
| [MEASURES-DOCUMENTATION.md](MEASURES-DOCUMENTATION.md) | Every measure must explain its own maths, with a worked example |
| [MANIFESTS.md](MANIFESTS.md) | A manifest in every folder; per-experiment model folders |

## Standing instructions

- **Do not assume.** Read the code, the file, the log. If it is still unconfirmed, say so and
  research it.
- **Gap analysis after every piece of work**, not at the end.
- **Build for a first-time viewer** who has seen none of the conversation.
- Everything in an experiment belongs to that experiment.
