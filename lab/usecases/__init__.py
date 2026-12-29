"""How each experiment asks and marks. Most need only files. A few have their own Python.

An experiment that names a plug-in in experiment.yaml uses that class. Every other experiment uses
lab/tasks.py, which reads its questions, rules and graphs from the experiment folder.
"""

from .. import store
from ..tasks import ExperimentTask
from .mentor import Mentor

PLUGINS = {"mentor": Mentor}


def task_for(key):
    experiment = store.load(key)
    if experiment.plugin:
        if experiment.plugin not in PLUGINS:
            raise ValueError(f"{key} needs a plug-in this lab does not have: {experiment.plugin}")
        return PLUGINS[experiment.plugin](store.folder(key), experiment)
    return ExperimentTask(experiment)
