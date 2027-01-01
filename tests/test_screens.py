"""Every section of a screen has to say what it is for. Checked on the source, not by reading it."""

import re
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parents[1] / "web" / "src"
# The screens of the experiment section. Each is one tab or a part of one.
SCREENS = ["Experiments", "Files", "Stages", "Designer", "Tools", "Scripts", "Measures", "Import", "History", "Preview"]
# A section is an h3. An h4 is a part of one, and is covered by whatever explains the section it
# sits in, so requiring an icon on every one of those produces noise rather than understanding.
HEAD = re.compile(r"<(h3)[^>]*>(.*?)</\1>(.{0,120})", re.S)


def sections(name):
    """(heading, what follows it) for every section heading of one screen."""
    src = (WEB / f"{name}.tsx").read_text("utf8", errors="replace")
    return [(m.group(2), m.group(3)) for m in HEAD.finditer(src)]


def explained(head, after):
    """A heading explains itself with an information icon, a catalogue link, or a sentence under it."""
    return "<Tip" in head or "<Lookup" in head or "<p" in after or "className=\"quiet\"" in after


def words(head):
    return re.sub(r"<[^>]+>|\{[^}]*\}", "", head).strip()


@pytest.mark.parametrize("screen", SCREENS)
def test_every_section_of_a_screen_says_what_it_is_for(screen):
    """A heading on its own tells a person the name of a thing and nothing about it.

    Every section has to carry either an information icon, a link into the catalogue of methods,
    or a sentence directly under it. Which of the three does not matter; having none does.
    """
    bare = [words(h) for h, after in sections(screen) if words(h) and not explained(h, after)]
    assert not bare, f"{screen}.tsx has sections with no explanation: {bare}"


@pytest.mark.parametrize("screen", SCREENS)
def test_an_explanation_is_long_enough_to_be_worth_reading(screen):
    """An information icon holding three words is worse than none: it looks answered and is not."""
    thin = []
    for head, _ in sections(screen):
        if "<Tip" not in head:
            continue
        inside = head[head.index("<Tip"):]
        text = re.sub(r"<[^>]+>", " ", inside)
        text = re.sub(r"\s+", " ", text).strip()
        if len(text.split()) < 12:
            thin.append((words(head)[:40], len(text.split())))
    assert not thin, f"{screen}.tsx explains these in too few words: {thin}"
