"""What one experiment may use. The only place that decides it.

An original belongs to everybody. A model or an adapter that an experiment made belongs to that experiment, and
another one may use the model only when it is on its own list of models. Chats, measurements, jobs and scored tests
all ask here, so nothing depends on what a page happens to show.
"""

from . import models, store


def owner(name, kind="models"):
    """The experiment that made it, or None for an original or a file that is shared."""
    return next((key for folder, key in models.own(kind) if folder.name == name), None)


def foreign(experiment, name, kind="models"):
    """The experiment it belongs to, when `experiment` may not use it."""
    whose = owner(name, kind)
    if whose in (None, experiment):
        return None
    if experiment and kind == "models" and name in store.load(experiment).models:
        return None
    return whose


def require(experiment, *names, kind="models"):
    for name in names:
        if name and (whose := foreign(experiment, name, kind)):
            raise ValueError(f"{name} belongs to {whose}. Open that experiment to use it")


def require_targets(experiment, targets):
    require(experiment, *(t.model for t in targets))
    require(experiment, *(t.adapter for t in targets), kind="adapters")
