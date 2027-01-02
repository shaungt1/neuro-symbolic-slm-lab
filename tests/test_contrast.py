"""Colour contrast of the interface, measured rather than eyeballed.

The owner asked for real accessibility. Contrast is the part of it that is arithmetic, so it should
never be a matter of opinion or of nobody having checked. Until 2 January 2027 nobody had: the plan
listed "colour contrast measured" as not done.

WCAG 2.1 asks for 4.5:1 for ordinary text, 3:1 for large text, and 3:1 for the visual information
that identifies a control or its state. The ratios here are computed from the palette in
`web/src/style.css`, so a change to a colour is checked the moment the tests run.
"""

import re
from pathlib import Path

import pytest

CSS = Path(__file__).resolve().parent.parent / "web" / "src" / "style.css"

BACKGROUND = "#10141b"  # --color-background, the page itself
SECTION = "#12171e"  # every panel on every page


def channel(value):
    part = value / 255
    return part / 12.92 if part <= 0.04045 else ((part + 0.055) / 1.055) ** 2.4


def brightness(colour):
    digits = colour.lstrip("#")
    if len(digits) == 3:
        digits = "".join(ch * 2 for ch in digits)
    red, green, blue = (int(digits[at:at + 2], 16) for at in (0, 2, 4))
    return 0.2126 * channel(red) + 0.7152 * channel(green) + 0.0722 * channel(blue)


def contrast(front, back):
    """How far apart two colours are, 1 for identical and 21 for black on white."""
    lighter, darker = sorted((brightness(front), brightness(back)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


# Every pair where words are read. All of these must reach 4.5:1.
WORDS = [
    ("body text on the page", "#eef1f5", BACKGROUND),
    ("body text in a section", "#eef1f5", SECTION),
    ("quiet text, --soft", "#96a1b1", SECTION),
    ("muted text", "#9ba6b8", BACKGROUND),
    ("the mint accent in a section", "#60e2c5", SECTION),
    ("the mint accent on the page", "#61e3c8", BACKGROUND),
    ("words on a mint button", "#09251f", "#61e3c8"),
    ("secondary text on its own surface", "#e7edf5", "#202834"),
]


@pytest.mark.parametrize(("what", "front", "back"), WORDS, ids=[w[0] for w in WORDS])
def test_every_colour_words_are_read_in_passes_wcag_aa(what, front, back):
    found = contrast(front, back)
    assert found >= 4.5, (
        f"{what} is {found:.2f}:1 and ordinary text needs 4.5:1. Somebody with low vision cannot "
        f"read {front} on {back}. Lighten the text or darken what is behind it."
    )


def test_the_focus_ring_can_be_seen_against_both_surfaces():
    """Where the keyboard is must be visible, or the interface cannot be used without a mouse."""
    for surface, name in ((BACKGROUND, "the page"), (SECTION, "a section")):
        found = contrast("#57d6bf", surface)
        assert found >= 3, f"the focus ring is {found:.2f}:1 against {name} and a control needs 3:1"


def test_the_palette_in_the_stylesheet_is_the_palette_measured_here():
    """These numbers are worth nothing if somebody changes a colour and this file keeps the old one."""
    text = CSS.read_text(encoding="utf-8")
    for name, colour in (("--color-background", BACKGROUND), ("--color-foreground", "#eef1f5"),
                         ("--color-ring", "#57d6bf"), ("--mint", "#60e2c5"), ("--soft", "#96a1b1")):  # fmt: skip
        assert re.search(rf"{re.escape(name)}\s*:\s*{colour}\b", text, re.I), (
            f"{name} is no longer {colour} in web/src/style.css, so the contrast measured in this "
            "file is of a palette the application no longer uses. Update both together."
        )


# Known and not fixed, on purpose. A resting input is identified by a 1px border of --line
# (#232932), which is 1.23:1 against a section, and in places #29313c, which is 1.39:1. WCAG 1.4.11
# asks 3:1 for the visual information that identifies a control, and reaching it on this background
# needs a border around #5f6b7a - visibly lighter, on every input in the application. Working rule 10
# says to keep the look of the app, so this is the owner's call and not an agent's, and it is written
# in plan/THE-WORK.md for them to decide. The focus state already passes at 10.09:1, so a keyboard
# user can always see where they are; what fails is only the resting outline of an unfocused field.
def test_the_resting_input_outline_is_recorded_as_it_is():
    """Holds the known number, so that if somebody does change it, it changes deliberately."""
    assert round(contrast("#232932", SECTION), 2) == 1.23
    assert contrast("#57d6bf", SECTION) >= 3, "the focus state must keep passing whatever is decided"
