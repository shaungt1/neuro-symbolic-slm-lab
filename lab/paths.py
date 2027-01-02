"""Where everything lives. Each location can be moved with an environment variable."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def place(variable, default):
    return Path(os.environ[variable]).resolve() if os.environ.get(variable) else ROOT / default


MODELS = place("LAB_MODELS", "models")  # Original downloads, shared by every experiment.
EXPERIMENTS = place("LAB_EXPERIMENTS", "experiments")  # One folder per experiment.
STATE = place("LAB_STATE", "runs")  # Jobs, logs, uploads waiting for review, the index.
# Saved API keys. Outside the project, in the private folder of this person's account, because everything in
# runs/ may be published with Git. A lab with its own LAB_STATE is a separate lab and keeps its own keys.
PRIVATE = Path(os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
KEYS = STATE if os.environ.get("LAB_STATE") and not os.environ.get("LAB_KEYS") else place("LAB_KEYS", PRIVATE / "NeuroSLM Lab")
# Capabilities an owner handed from one experiment to every experiment. One file each, so what
# became shared is plain to read, reviewable in git, and can be taken back by deleting the file.
TEMPLATES = place("LAB_TEMPLATES", "templates")
