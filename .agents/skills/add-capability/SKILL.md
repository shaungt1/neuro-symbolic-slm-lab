---
name: add-capability
description: Add a capability such as a knowledge graph, rules, document lookup or answer checking to an experiment, or write a new kind. Use when a model should do something it cannot do reliably.
---

# Add a capability

1. Make sure the plain model has been tested. Without that, nobody can see whether the capability helped.
2. Find a kind that fits with `./start.sh experiment kinds`. Prefer an existing one.
3. Add the files it needs (`build-dataset` skill), then connect them:

   ```bash
   ./start.sh experiment capability EXP-NNN KIND --name "..." --use ROLE=FILE_ID
   ```

4. Test it alone, then with others (`run-experiment` skill).

Only if no kind fits, write one in `lab/extensions/`. Follow `docs/EXTENDING.md` and add a test.
