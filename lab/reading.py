"""Reading a request without a model: which allowed value do the words of a conversation name?

It is exact and narrow. It knows only the words in the vocabulary, so it cannot replace a model that
understands wording nobody wrote down. It is there to compare a model's reading with, and to fill in
fields when a capability is set to do so.

A later message replaces only the fields it names. Two different values for one field in the same
message leave that field open, because the person has not decided.
"""

import re


def words_for(field):
    """{value: the words that name it}. Without a list, the value itself and a short meaning count."""
    given = field.get("words") or {}
    out = {}
    for value, meaning in (field.get("values") or {}).items():
        listed = given.get(value)
        out[value] = listed if listed else [value, *([meaning] if isinstance(meaning, str) and len(meaning.split()) < 3 else [])]
    return out


def named(words, text):
    """Where these words appear as whole words, without the ones directly after "not"."""
    for w in words:
        for m in re.finditer(rf"(?<!\w){re.escape(w)}(?!\w)", text, re.I):
            if not re.search(r"\b(not|no longer|instead of|rather than)\s+(an?\s+|the\s+)?$", text[: m.start()], re.I):
                return True
    return False


def read(vocabulary, turns):
    """What the messages say, field by field: {"fields": {...}, "open": [...], "steps": [...]}."""
    fields, steps = dict.fromkeys(vocabulary["fields"]), []
    for n, turn in enumerate(turns, 1):
        for name, field in vocabulary["fields"].items():
            found = [value for value, words in words_for(field).items() if named(words, turn)]
            if not found:
                continue
            fields[name] = found[0] if len(found) == 1 else None
            steps.append(dict(message=n, field=name, value=fields[name], undecided=found if len(found) > 1 else []))
    order = [x for x in vocabulary.get("order") or vocabulary["fields"] if x in fields]
    return dict(fields=fields, open=[x for x in order if fields[x] is None], steps=steps)
