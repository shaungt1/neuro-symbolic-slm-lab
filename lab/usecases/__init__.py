"""Use cases. Each one owns its data, prompt, checks and scoring behind one interface."""

from .generic import Generic
from .mentor import Mentor

USECASES = {u.id: u for u in (Mentor(), Generic())}


def get(name):
    if name not in USECASES:
        raise ValueError(f"Unknown use case: {name}")
    return USECASES[name]
