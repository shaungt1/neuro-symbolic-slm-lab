"""Every test works on a copy, so the suite can never touch real models, experiments or chats.

This sits at the root, not in tests/, because an experiment keeps its own tests in its own folder.
A conftest only covers its own folder and below, so from tests/ it would leave those tests outside
the copy and they would write into the real experiment.
"""

import os
import shutil
import tempfile
from pathlib import Path

# Programs and old versions inside an experiment are its data. One may be called test_something and is still no test.
collect_ignore_glob = ["experiments/*/scripts/*", "experiments/*/trash/*"]
ROOT = Path(__file__).parent
HOME = Path(tempfile.mkdtemp(prefix="lab-tests-"))
os.environ.update(LAB_MODELS=str(HOME / "models"), LAB_EXPERIMENTS=str(HOME / "experiments"),
                  LAB_STATE=str(HOME / "state"), LAB_TEMPLATES=str(HOME / "templates"), LAB_ENV_FILE=str(HOME / "none.env"))  # fmt: skip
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
