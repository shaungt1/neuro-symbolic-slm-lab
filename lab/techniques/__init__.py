"""Neuro-symbolic techniques as plug-ins.

Add a technique: create a module in this folder with a class decorated by @register.
It appears in the API, the UI and the benchmark without other changes. See docs/TECHNIQUES.md.
"""

import importlib
import pkgutil

REGISTRY = {}


class Technique:
    """Override only the hooks the technique needs."""

    id = name = summary = ""
    stage = "prompt"  # prompt | generation | verification | evaluation
    order = 50
    runtime = None  # None for every runtime, or "gguf"

    def facts(self, case):
        """Return replacement evidence lines, or None to keep the plain records."""

    def prompt(self, case):
        """Return an instruction section, or None."""

    def schema(self, case):
        """Return a JSON Schema the answer must fit. Only for the generation stage."""

    def added(self):
        """Return what the owner added to this technique for the model to read, or None."""

    def after(self, case, prediction):
        """Return a dict of extra findings. Never modify the prediction."""


def register(cls):
    if not cls.id or cls.id in REGISTRY:
        raise ValueError(f"Technique id is missing or already used: {cls.id!r}")
    REGISTRY[cls.id] = cls()
    return cls


def pick(available, ids):
    """The chosen techniques, in the order they apply."""
    found = {t.id: t for t in available}
    unknown = set(ids) - set(found)
    if unknown:
        raise ValueError(f"Not available in this experiment: {', '.join(sorted(unknown))}")
    return sorted((found[i] for i in set(ids)), key=lambda t: t.order)


def select(ids):
    return pick(REGISTRY.values(), ids)


def listing(available=None):
    items = REGISTRY.values() if available is None else available
    return [
        dict(id=t.id, name=t.name, stage=t.stage, summary=t.summary, runtime=t.runtime)
        for t in sorted(items, key=lambda t: t.order)
    ]


for module in pkgutil.iter_modules(__path__):
    importlib.import_module(f"{__name__}.{module.name}")
