"""The running record of an experiment: entries written while the work is going on.

One block of text in one box cannot be added to. Whatever you write second replaces what you wrote
first unless you remember to keep both, and nothing says when either was written. So a note here is
an entry: it has a time, it has the person who wrote it, and it can say which stage, capability or
measure it is about, so that it can be read beside that thing and not only on the Notes tab.

The lab never changes an entry and never removes one. The person who wrote it decides, which is
what makes the record worth reading a month later.
"""

from datetime import UTC, datetime

from . import store


def now():
    return datetime.now(UTC).isoformat(timespec="seconds")


def free(taken):
    """A short id that no entry of this experiment already has."""
    n = 1
    while f"note-{n}" in taken:
        n += 1
    return f"note-{n}"


def listing(key):
    """Every entry, newest first, and the older single block of notes if there is one.

    The block is not an entry and is not editable: it is what the experiment held before notes
    became a record, kept so that nothing written then is lost.
    """
    e = store.load(key)
    # Newest first, and two written in the same second keep the order they were written in. The
    # time is kept to the second because that is what a person reads; ties are common when several
    # notes are pasted at once or written by an agent, and without the second key they came back
    # oldest first, which is the opposite of what the page says it shows.
    rows = [n.model_dump() for n in e.entries]
    order = sorted(range(len(rows)), key=lambda i: (rows[i]["at"], i), reverse=True)
    return dict(entries=[rows[i] for i in order], before=e.notes, conclusion=e.conclusion)


def write(key, text, by="", about=()):
    """Add an entry. Nothing already written is touched."""
    with store.guard:
        e = store.load(key)
        if len(e.entries) >= 500:
            raise ValueError("This experiment already holds 500 notes. Remove one before writing another")
        entry = store.Note(id=free({n.id for n in e.entries}), at=now(), text=text, by=by, about=list(about))
        e.entries.append(entry)
        store.save(e)
        return entry.model_dump()


def change(key, ident, **parts):
    """Change what one entry says, who wrote it, or what it is about. Its time does not move:
    it records when the thing happened, not when somebody last corrected a spelling."""
    with store.guard:
        e = store.load(key)
        one = next((n for n in e.entries if n.id == ident), None)
        if not one:
            raise KeyError(f"{key} has no note called {ident}")
        changed = {k: v for k, v in parts.items() if v is not None}
        if extra := set(changed) - {"text", "by", "about"}:
            raise ValueError("Cannot be edited: " + ", ".join(sorted(extra)))
        e.entries = [store.Note.model_validate(n.model_dump() | changed) if n.id == ident else n for n in e.entries]
        store.save(e)
        return listing(key)


def forget(key, ident):
    """Remove one entry. The rest are untouched."""
    with store.guard:
        e = store.load(key)
        if not any(n.id == ident for n in e.entries):
            raise KeyError(f"{key} has no note called {ident}")
        e.entries = [n for n in e.entries if n.id != ident]
        store.save(e)
        return listing(key)


def about(key, kind, ident=""):
    """Every entry written about one thing, newest first, so a stage can show its own notes."""
    want = f"{kind}:{ident}" if ident else kind
    rows = [n.model_dump() for n in store.load(key).entries if want in n.about]
    order = sorted(range(len(rows)), key=lambda i: (rows[i]["at"], i), reverse=True)
    return [rows[i] for i in order]
