---
name: add-operation
description: Add a new pipeline that trains, shrinks or converts a model. Use when the lab lacks an operation on model weights.
---

# Add an operation

1. Read section 5 of `docs/ARCHITECTURE.md`, and one similar operation in `lab/operations.py`.
2. Write it in `lab/operations.py`. It works on a loaded copy and returns what it changed. The shared code saves the copy, the reason and the settings.
3. Add the form in `lab/pipelines.py`. Each field says what it does and what happens when it goes up or down.
4. Say which models support it in `lab/families.py`. Refuse the others with a clear message.
5. Test it with a tiny random model, as in `tests/test_training.py`. Check the result reloads and the parent is unchanged.
6. Add a card to the library with `run: pipeline:NAME` (`add-to-library` skill). It says what the operation should improve and what it must not damage.
7. Run `./start.sh check`. Do not try it on a real model without permission.
