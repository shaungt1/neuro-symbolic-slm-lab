"""The catalogue: reference text for every method that can be added to a model. Nothing here runs."""

from typing import Literal

from fastapi import APIRouter, HTTPException, Query

from .. import catalogue

router = APIRouter(prefix="/api/catalogue")
Place = Literal[tuple(catalogue.PLACES)]  # type: ignore[misc]
Family = Literal[tuple(catalogue.FAMILIES)]  # type: ignore[misc]
Maturity = Literal["established", "emerging", "research"]


@router.get("")
def listing(
    find: str = Query("", max_length=120),
    family: Family | None = None,
    place: Place | None = None,
    template: str | None = None,
    maturity: Maturity | None = None,
    limit: int = Query(60, ge=1, le=600),
):
    """Short rows for a list or a picker. The full text of one entry comes from /api/catalogue/{ident}."""
    rows = catalogue.find(find) if find else catalogue.entries()
    rows = [
        r for r in rows
        if (family is None or r["family"] == family)
        and (place is None or place in r["attaches"])
        and (template is None or r["template"] == template)
        and (maturity is None or r["maturity"] == maturity)
    ]
    return dict(
        found=len(rows),
        counts=catalogue.counts(),
        families=catalogue.FAMILIES,
        places=catalogue.PLACES,
        templates=catalogue.TEMPLATES,
        methods=[
            dict(id=r["id"], name=r["name"], family=r["family"], simple=r["simple"],
                 attaches=r["attaches"], template=r["template"], maturity=r["maturity"])
            for r in rows[:limit]
        ],
    )


@router.get("/{ident}")
def entry(ident: str):
    """Everything an information dialog shows for one method."""
    found = catalogue.by_id(ident)
    if not found:
        raise HTTPException(404, f"No method has the id {ident}.")
    return found | dict(
        family_name=catalogue.FAMILIES[found["family"]],
        place_names=[catalogue.PLACES[p] for p in found["attaches"]],
        related=[dict(id=i, name=(catalogue.by_id(i) or {}).get("name", i))
                 for i in found.get("see_also") or []],
    )
