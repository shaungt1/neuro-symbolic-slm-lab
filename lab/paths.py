"""Where everything lives. Each location can be moved with an environment variable."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def place(variable, default):
    return Path(os.environ[variable]).resolve() if os.environ.get(variable) else ROOT / default


MODELS = place("LAB_MODELS", "models")  # Original downloads, shared by every experiment.
EXPERIMENTS = place("LAB_EXPERIMENTS", "experiments")  # One folder per experiment.
STATE = place("LAB_STATE", "runs")  # Jobs, logs, uploads waiting for review, the index.
