"""Every test works on a copy, so the suite can never touch real models, experiments or chats."""

import os
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).parents[1]
HOME = Path(tempfile.mkdtemp(prefix="lab-tests-"))
os.environ.update(LAB_MODELS=str(HOME / "models"), LAB_EXPERIMENTS=str(HOME / "experiments"),
                  LAB_STATE=str(HOME / "state"), LAB_ENV_FILE=str(HOME / "none.env"))  # fmt: skip
SKIP = shutil.ignore_patterns("models", "adapters", "runs", "tests", "trash")
shutil.copytree(ROOT / "experiments", HOME / "experiments", ignore=SKIP)
(HOME / "models").mkdir()

import pytest  # noqa: E402


@pytest.fixture
def fresh():
    """A new, empty experiment."""
    from lab import store

    return store.create(name="A test experiment", goal="measure").id


def pytest_sessionfinish():
    shutil.rmtree(HOME, ignore_errors=True)
