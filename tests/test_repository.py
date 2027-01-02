"""What this repository may and may not carry.

The owner set the rule on 2 January 2027, in these words: "The only things that should be excluded
are the .env files, any keys, and the admin local folder... Everything else is fair game." and
"Every single thing that I have in the docs folder is public."

Two mistakes on two days made these tests worth writing. An agent decided on its own that
`docs/open-source/` was private, removed it from the repository, added it to .gitignore, and then
quoted its own guess back to the owner as their rule. Then, un-ignoring the folders that guess had
swept up, the same agent published `runs/keys.db` - the lab's key store, a `secret` column with one
row per API key. It happened to be empty, so nothing leaked. Neither mistake would survive these
tests.
"""

import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

# Names that hold a credential, or exist to. A file matching one of these is never in Git, whether
# or not it happens to be empty today: the next write to it is the one that leaks.
SECRETS = (".env", ".env.local", "keys.db", "credentials.json", "id_rsa", "id_ed25519")
SECRET_SUFFIXES = (".pem", ".key", ".p12", ".pfx")


def tracked():
    """Every path Git is carrying, as Git spells it."""
    done = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=False)
    if done.returncode:  # Not a clone, or no git on this machine: there is nothing to check.
        pytest.skip("This is not a Git working tree")
    return [line for line in done.stdout.splitlines() if line]


def rules():
    """Every line of .gitignore that excludes something, without the comments."""
    text = (ROOT / ".gitignore").read_text(encoding="utf-8")
    return [line.strip() for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")]


def test_no_secret_or_key_store_is_in_the_repository():
    """The owner's rule names `.env` files and keys. This is the half of it a test can hold."""
    carried = tracked()
    named = [p for p in carried if Path(p).name in SECRETS]
    suffixed = [p for p in carried if Path(p).suffix in SECRET_SUFFIXES]
    found = sorted(named + suffixed)
    assert not found, (
        "These hold a credential, or are the file a credential gets written into, and this "
        f"repository is public: {', '.join(found)}. Take each out with `git rm --cached` and add "
        "it to .gitignore. An empty one is not safe; the next write to it is the one that leaks."
    )


def test_nothing_under_docs_is_excluded():
    """Said on 2 January 2027: every single thing in the docs folder is public."""
    wrong = [r for r in rules() if "docs/" in r and not r.startswith("!") and r != "docs/_build/"]
    assert not wrong, (
        "The owner said every single thing in `docs/` is public, and nobody ever asked for a folder "
        f"inside it to be private. Remove: {', '.join(wrong)}. If something genuinely must stay out "
        "of this repository, it goes in `.admin-local/` instead."
    )


def test_no_experiment_is_excluded_by_name():
    """An experiment stays out only while its own `local_only` switch is on, which writes a
    `.gitignore` inside that experiment's folder. It is never named in the repository's own list,
    because then the switch could not turn it back on."""
    wrong = [r for r in rules() if "experiments/" in r and "exp-" in r.lower()]
    assert not wrong, (
        f"An experiment is named in .gitignore: {', '.join(wrong)}. Whether an experiment is "
        "published is its own `local_only` setting, which the lab acts on in store.save. Naming one "
        "here puts the decision somewhere the owner cannot reach it from the app."
    )


def test_the_private_folder_is_excluded():
    """The other half of the rule: `.admin-local/` is the one folder that stays out."""
    assert ".admin-local/" in rules(), (
        "`.admin-local/` is the folder the owner keeps private, and it is not excluded. Anything "
        "that must stay out of this public repository belongs in it, so it must never be carried."
    )


def test_no_tracked_file_is_too_big_for_github():
    """GitHub refuses any single file over 100 MB and warns above 50 MB.

    This is easy to break by accident and impossible to notice until a push fails. On 2 January 2027
    one line of .gitignore nearly carried an 82 MB adapter into the repository: `*.safetensors` is
    excluded near the top of the file, but `!/experiments/**` appears below it and un-ignores
    everything under an experiment, and in .gitignore a later rule wins.
    """
    limit = 50 * 1024 * 1024
    big = []
    for path in tracked():
        whole = ROOT / path
        if whole.is_file() and whole.stat().st_size > limit:
            big.append(f"{path} ({whole.stat().st_size // (1024 * 1024)} MB)")
    assert not big, (
        "GitHub warns above 50 MB and refuses above 100 MB, so a push carrying these would fail or "
        f"bloat the clone for everyone: {', '.join(sorted(big))}. Exclude the weights, not the "
        "folder: an adapter's settings are a few kilobytes and are worth keeping."
    )
