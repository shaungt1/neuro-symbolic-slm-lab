"""The guide of every page, for the information button at the top."""

from fastapi import APIRouter

from .. import pageguide

router = APIRouter(prefix="/api")


@router.get("/guides")
def every_guide():
    return [g.model_dump() for g in pageguide.guides()]
