"""Saved conversations of the Chat page, and the answer that is being written."""

from typing import Annotated

from fastapi import APIRouter, Path

from .. import chats, live

router = APIRouter(prefix="/api/chats")
Ident = Annotated[str, Path(pattern=r"^([a-f0-9]{16}|[a-f0-9]{32})$")]


@router.get("")
def listing(experiment: str | None = None):
    """Every conversation of one experiment, or the ones that belong to none."""
    return chats.listing(experiment)


@router.get("/writing")
def writing(experiment: str | None = None):
    """The answer that is being written now. A page that was refreshed uses this to find it again."""
    return dict(writing=live.writing(experiment))


@router.get("/{ident}")
def read(ident: Ident, experiment: str | None = None):
    return chats.read(ident, experiment)


@router.delete("/{ident}")
def remove(ident: Ident, experiment: str | None = None):
    """Take a whole conversation out of the history. Its files move to a trash folder."""
    return dict(removed=chats.remove(ident, experiment))
