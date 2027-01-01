"""Saved conversations. Every answer is a file of its own in `runs/`. A conversation is the answers that name it.

Nothing is stored twice: the list and the conversation are put together from those files each time.
"""

from . import index, live, runs, store

LONGEST = 2000  # Answers looked at for the list. Older ones stay on the History tab.


def group_of(run):
    """The answers to one question share the first part of their ID, one for each model."""
    return run.rsplit("-", 1)[0]


def listing(experiment=None):
    """One line for each conversation, newest first."""
    if experiment:
        store.folder(experiment)
    found = {}
    for r in index.headlines(experiment, LONGEST):  # Newest first.
        key = r["conversation"] or group_of(r["id"])
        c = found.setdefault(key, dict(id=key, updated=r["created"], models=[], questions=set()))
        c.update(title=r["prompt"], created=r["created"])  # The oldest one is read last, and gives the title.
        c["questions"].add(group_of(r["id"]))
        if r["model"] not in c["models"]:
            c["models"].append(r["model"])
    return [dict(c, questions=len(c["questions"])) for c in found.values()]


def read(ident, experiment=None):
    """The questions of a conversation in order, each with its answers.

    A question that was edited or asked again takes the place of the old one, and what came after the old one is left
    out, as it was on the screen. The files of those answers stay.
    """
    if experiment:
        store.folder(experiment)
    groups = {}
    for run in index.conversation(ident, experiment):  # Oldest first.
        groups.setdefault(group_of(run["id"]), []).append(run)
    turns = []
    for results in groups.values():
        req = results[0]["request"]
        del turns[max(0, req.get("turn") or 0):]
        turns.append(dict(prompt=req["prompt"], expected=req.get("expected"), results=sorted(results, key=lambda r: r["index"])))
    now = live.writing(experiment)
    mine = now if now and now["request"]["conversation"] == ident else None
    if mine:  # The question that is being answered is followed live, not read from its half-finished files.
        del turns[max(0, mine["request"]["turn"] or 0):]
    if not turns and not mine:
        raise KeyError(ident)
    return dict(id=ident, turns=turns, writing=mine)


def remove(ident, experiment=None):
    """Put every answer of a conversation into the trash folder. Nothing is deleted for good."""
    found = index.conversation(ident, experiment)
    if not found:
        raise KeyError(ident)
    if (now := live.writing(experiment)) and now["request"]["conversation"] == ident:
        raise ValueError("A model is still answering in this chat. Stop it first")
    home = runs.home(experiment)
    trash = (store.folder(experiment) if experiment else runs.RUNS) / "trash"
    trash.mkdir(exist_ok=True)
    for run in found:
        (home / f"{run['id']}.json").replace(trash / f"{run['id']}.json")
    return len(found)
