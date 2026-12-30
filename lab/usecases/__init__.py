"""How each experiment asks and grades. Most need only files. A few have their own Python.

An experiment that names a plug-in in experiment.yaml uses that class. Every other experiment uses
lab/tasks.py, which reads its questions, rules and graphs from the experiment folder.

A plug-in is looked for in two places, in this order:

1. `experiments/<id>/plugins/<name>.py` -- the experiment's own. Nothing else in the lab sees it.
2. `PLUGINS` here -- shared by every experiment. Only put one here when several experiments use it.

The module must set `TASK` to its class, or define exactly one class whose name matches the file.
The class takes (folder, experiment) and offers what lab/tasks.py offers: techniques(), for_set(),
splits(), scopes(), cases(), adhoc() and summarize().
"""

import importlib.util
import re
import sys

from .. import store
from ..tasks import ExperimentTask

PLUGINS = {}  # Shared plug-ins, by name. An experiment's own are found in its plugins/ folder.
NAME = r"^[a-z_][a-z0-9_]{0,39}$"
_loaded = {}  # (experiment, name) -> (class, stamp)


def module(key, name):
    """An experiment's own plug-in module, or None. Read again when the file changes.

    A test of that experiment imports it this way, so the lab never has to hold the file itself.
    """
    if not re.fullmatch(NAME, name):
        raise ValueError(f"Not a plug-in name: {name}")
    file = store.folder(key) / "plugins" / f"{name}.py"
    if not file.is_file():
        return None
    stamp = file.stat().st_mtime_ns
    held = _loaded.get((key, name))
    if held and held[1] == stamp:
        return held[0]
    module_name = f"lab.usecases._own_{key.replace('-', '_').lower()}_{name}"
    spec = importlib.util.spec_from_file_location(module_name, file)
    made = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = made
    try:
        spec.loader.exec_module(made)
    except Exception as e:
        sys.modules.pop(module_name, None)
        raise ValueError(f"{key} cannot load plugins/{name}.py: {type(e).__name__}: {e}") from e
    if not isinstance(getattr(made, "TASK", None), type):
        raise ValueError(f"{key}: plugins/{name}.py must set TASK to its class")
    _loaded[key, name] = (made, stamp)
    return made


def own(key, name):
    """The class an experiment's own plug-in offers, or None."""
    found = module(key, name)
    return found and found.TASK


def classes(key):
    """Every plug-in this experiment may name, its own first."""
    folder = store.folder(key) / "plugins"
    mine = {f.stem for f in folder.glob("*.py") if re.fullmatch(NAME, f.stem)} if folder.is_dir() else set()
    return sorted(mine), sorted(PLUGINS)


def task_for(key):
    experiment = store.load(key)
    if experiment.plugin:
        made = own(key, experiment.plugin) or PLUGINS.get(experiment.plugin)
        if not made:
            raise ValueError(
                f"{key} names a plug-in this lab does not have: {experiment.plugin}. Put it in "
                f"{store.folder(key).name}/plugins/{experiment.plugin}.py, or clear the field."
            )
        return made(store.folder(key), experiment)
    return ExperimentTask(experiment)
