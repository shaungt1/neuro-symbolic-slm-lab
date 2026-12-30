---
name: check-data
description: Check the quality of an experiment's data before anyone trusts a score. Use after adding or changing data, or when results look strange.
---

# Check data

1. Run `./start.sh quality EXP-NNN`, then `./start.sh explore EXP-NNN`. The second one shows topics, answers, near copies, leaks into the training data, and private text.
2. Fix every problem at its source. Never change an expected answer only to make a check pass.
3. Read at least ten questions yourself. Look for hints in the wording, wrong facts and unclear requests.
4. Tell the person what remains and which sets no person has checked.

You cannot mark data as reviewed. Only a person can, under **Have the answers checked** on the Data tab.
