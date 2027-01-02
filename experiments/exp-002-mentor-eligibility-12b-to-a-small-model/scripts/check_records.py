"""Validate each complete runner envelope and optionally emit its JSON Schema."""

import argparse
import json
from pathlib import Path
from typing import Literal
from pydantic import Field
from contract import Record, Prediction
from pipeline import getlines, validate_row, check, SPLITS


class Member(Record):
    org: str
    member: str
    name: str
    role: Literal["expert", "mentor"]
    available: bool | None
    years: int = Field(ge=0)
    history_complete: bool
    ref: str


class Event(Record):
    org: str
    event: str
    leader: str
    company: str
    market: Literal["DE", "FR"]
    ref: str


class Company(Record):
    org: str
    company: str
    name: str
    industry: Literal["software", "manufacturing"]
    ref: str


class Service(Record):
    roles: list[Literal["mentor", "expert"]] = Field(min_length=1)
    min_years: int = Field(ge=0)


class Policy(Record):
    version: str
    mentoring: Service
    consultation: Service
    requires_available: Literal[True]
    ref: str


class Context(Record):
    turns: list[str] = Field(min_length=1, max_length=8)
    member: Member
    events: list[Event]
    companies: list[Company]
    policy: Policy


class Envelope(Record):
    id: str
    pair: str
    family: str
    group: Literal["demo", "context", "links", "policy", "uncertainty", "stability"]
    approved: bool
    input: Context
    gold: Prediction
    alternatives: list[list[str]]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--emit", type=Path)
    parser.add_argument("--folder", type=Path, default=Path("build/runner"))
    args = parser.parse_args()
    count = 0
    for s, n in SPLITS.items():
        rows = getlines(args.folder / (s + ".jsonl"))
        check(len(rows) == n, "Wrong count")
        for r in rows:
            Envelope.model_validate(r)
            validate_row(r)
            count += 1
    if args.emit:
        with args.emit.open("x", encoding="utf-8") as out:
            json.dump(Envelope.model_json_schema(), out, indent=2)
            out.write("\n")
    print("Validated", count, "complete records")
