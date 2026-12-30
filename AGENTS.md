# Instructions for coding agents

This project is a local lab for experiments on small language models. Read [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) first. It maps every file.

## Rules

1. **An experiment is a folder in `experiments/`.** Work on one at a time. Change `experiment.yaml` through the app or `./start.sh experiment`, not by hand.
2. **Never change an original in `models/`.** Operations write new copies into the experiment.
3. **Ask before you train, prune, compress, convert or download.** They take time, space and GPU, and the owner decides the order.
4. **Never invent.** No made-up facts, answers, scores, sources or reviewers. Every file states where it came from and who made it. Your own drafts are drafts.
5. **Never use test or demo questions for training**, and never open a final test to tune something.
6. **The plain model is tested first**, then one change at a time.
7. **Do not write keys or personal information** into files, logs or commits. An experiment marked local only stays on this computer.
8. **Do not touch `.admin-local/`.**

## Commands

Use Git Bash on Windows.

```bash
./start.sh check                     # every test, before you say that you are done
./start.sh experiment list           # also: create, show, add, capability, kinds, brief
./start.sh quality EXP-001           # check an experiment's data
./start.sh formats check FILE        # check one file, changes nothing
./start.sh library                   # every method, tool and measure. Also: audit, note, brief, add, import, plan
./start.sh benchmark run --help      # a scored test
./start.sh verdict TEST1 TEST2       # did the change between two tests work?
./start.sh judge --help              # marks by an AI judge, and its exam
./start.sh pipeline --help           # operations that make a new model
```

## Code

- Python in `lab/`, pages in `web/src/`. Routes only check and pass on. Services do the work.
- Add abilities as plug-ins. See [docs/EXTENDING.md](docs/EXTENDING.md).
- Prefer small, plain code over new layers. Text in the app uses everyday words and explains technical ones.
- Keep the look of the app, above all the Chat page.
- Update `docs/ARCHITECTURE.md` when parts connect differently.

## Skills

Step-by-step instructions for common work are in [.agents/skills](.agents/skills/). Each folder has one `SKILL.md`.
