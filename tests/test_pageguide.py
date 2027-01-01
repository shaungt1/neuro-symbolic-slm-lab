"""Every page has a guide, and the guide describes what is really there."""

import re

import pytest
from fastapi.testclient import TestClient

from lab import pageguide
from lab.paths import ROOT

WEB = "\n".join(f.read_text("utf8") for f in sorted((ROOT / "web" / "src").glob("*.tsx")) if ".test." not in f.name)
ALL = pageguide.guides()


def test_every_page_of_the_menu_has_a_guide():
    menu = re.findall(r'\["([A-Z][a-z ]+)", [A-Z]\w+\]', (ROOT / "web/src/App.tsx").read_text("utf8"))
    assert len(menu) >= 8
    assert set(menu) | {"Start"} == {g.page for g in ALL}


@pytest.mark.parametrize("g", ALL, ids=lambda g: g.page)
def test_the_walkthrough_points_at_things_that_exist(g):
    for p in g.parts:
        if p.at.startswith("tab:"):
            assert re.search(r"[\">]" + re.escape(p.at[4:]) + r"[\"<{]", WEB), f"{g.page}: there is no tab {p.at[4:]}"
        else:
            assert f'"{p.at}"' in WEB, f"{g.page}: nothing on the page is marked {p.at}"
    assert len({p.at for p in g.parts}) == len(g.parts)


@pytest.mark.parametrize("g", ALL, ids=lambda g: g.page)
def test_a_guide_is_written_in_whole_sentences(g):
    texts = [g.purpose, g.when, *g.rules, *(b.what for b in g.flow), *(w.means for w in g.words)]
    texts += [t for p in g.parts for t in (p.what, p.how)] + [s for t in g.tasks for s in t.steps]
    for t in texts:
        assert t.endswith(".") and t[0].isupper() or t[0].isdigit(), f"{g.page}: {t}"
        assert len(t) > 11, f"{g.page}: {t}"


@pytest.mark.parametrize("g", ALL, ids=lambda g: g.page)
def test_the_documents_it_names_are_there(g):
    for name in g.more:
        assert (ROOT / name).is_file(), f"{g.page}: {name} is missing"


def test_the_handbook_is_up_to_date():
    assert pageguide.FILE.read_text("utf8") == pageguide.document(), "Run ./start.sh manual"


def test_the_app_can_read_every_guide():
    from lab.api import app

    found = TestClient(app).get("/api/guides").json()
    assert [g["page"] for g in found] == [g.page for g in ALL]
