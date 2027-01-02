from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Criteria(Record):
    mode: Literal["mentoring", "consultation"] | None
    industry: Literal["software", "manufacturing"] | None
    market: Literal["DE", "FR"] | None


class Prediction(Record):
    criteria: Criteria
    decision: Literal["eligible", "ineligible", "clarify", "insufficient"]
    reason: Literal[
        "match",
        "role",
        "years",
        "unavailable",
        "experience",
        "request",
        "availability_unknown",
        "history_unknown",
    ]
    ask_for: Literal["mode", "industry", "market"] | None
    evidence: list[str] = Field(max_length=64)
