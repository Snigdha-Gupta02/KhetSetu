"""Contracts for schemes, their rules and matches (SCH-1 to SCH-8)."""

from __future__ import annotations

import datetime as dt
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from khetsetu_shared.contracts.common import (
    Gender,
    MatchResponse,
    MatchResult,
    SchemeLevel,
    SchemeStatus,
    SocialCategory,
)
from khetsetu_shared.contracts.people import MAX_FARMER_AGE, MAX_LAND_ACRES
from khetsetu_shared.states import INDIAN_STATES

MAX_SCHEME_NAME_LENGTH = 150
MAX_DESCRIPTION_LENGTH = 2000
MAX_LINK_LENGTH = 300
MAX_SOURCE_TEXT_LENGTH = 20000
MAX_LIST_ITEMS = 30
MAX_ITEM_LENGTH = 120
MAX_BENEFIT_LENGTH = 500
MAX_INCOME = Decimal("1000000000")
LINK_PATTERN = r"^https?://\S+$"


class SchemeCreate(BaseModel):
    """A scheme added as text, with the facts a person types (SCH-1)."""

    name: str = Field(min_length=1, max_length=MAX_SCHEME_NAME_LENGTH)
    level: SchemeLevel
    state: str | None = None
    description: str = Field(default="", max_length=MAX_DESCRIPTION_LENGTH)
    deadline: dt.date | None = None
    link: str | None = Field(default=None, pattern=LINK_PATTERN, max_length=MAX_LINK_LENGTH)
    source_text: str = Field(min_length=1, max_length=MAX_SOURCE_TEXT_LENGTH)

    @model_validator(mode="after")
    def check_state(self) -> SchemeCreate:
        """Require a known state for a state scheme and none for a central one."""
        if self.level == SchemeLevel.STATE and self.state not in INDIAN_STATES:
            raise ValueError("a state scheme needs a known state")
        if self.level == SchemeLevel.CENTRAL and self.state is not None:
            raise ValueError("a central scheme has no state")
        return self


class SchemeRead(BaseModel):
    """A scheme as stored."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    level: SchemeLevel
    state: str | None
    description: str
    deadline: dt.date | None
    link: str | None
    source_text: str
    status: SchemeStatus
    created_at: datetime


class SchemeRules(BaseModel):
    """Eligibility rules; an empty list or a missing limit means no restriction (SCH-2)."""

    states: list[str] = Field(default_factory=list, max_length=MAX_LIST_ITEMS)
    min_land: Decimal | None = Field(default=None, ge=0, le=MAX_LAND_ACRES)
    max_land: Decimal | None = Field(default=None, ge=0, le=MAX_LAND_ACRES)
    crops: list[str] = Field(default_factory=list, max_length=MAX_LIST_ITEMS)
    categories: list[SocialCategory] = Field(default_factory=list)
    genders: list[Gender] = Field(default_factory=list)
    min_age: int | None = Field(default=None, ge=0, le=MAX_FARMER_AGE)
    max_age: int | None = Field(default=None, ge=0, le=MAX_FARMER_AGE)
    max_income: Decimal | None = Field(default=None, ge=0, le=MAX_INCOME)
    documents: list[str] = Field(default_factory=list, max_length=MAX_LIST_ITEMS)
    benefit: str = Field(default="", max_length=MAX_BENEFIT_LENGTH)

    @field_validator("states")
    @classmethod
    def check_states(cls, values: list[str]) -> list[str]:
        """Accept only known Indian states and union territories."""
        if any(value not in INDIAN_STATES for value in values):
            raise ValueError("unknown state")
        return values

    @field_validator("crops", "documents")
    @classmethod
    def check_items(cls, values: list[str]) -> list[str]:
        """Keep short, non-empty entries."""
        if any(not value.strip() or len(value) > MAX_ITEM_LENGTH for value in values):
            raise ValueError("entries must be 1 to 120 characters")
        return [value.strip() for value in values]

    @model_validator(mode="after")
    def check_ranges(self) -> SchemeRules:
        """Keep each minimum at or below its maximum."""
        if None not in (self.min_land, self.max_land) and self.min_land > self.max_land:
            raise ValueError("min_land is above max_land")
        if None not in (self.min_age, self.max_age) and self.min_age > self.max_age:
            raise ValueError("min_age is above max_age")
        return self


class MatchRead(BaseModel):
    """How one farmer stands against one scheme (SCH-4)."""

    model_config = ConfigDict(from_attributes=True)

    scheme_id: UUID
    farmer_id: UUID
    farmer_name: str
    result: MatchResult
    reasons: list[str]
    missing_fields: list[str]
    response: MatchResponse | None


class MatchResponseUpdate(BaseModel):
    """The agent marks a scheme Applied or Not interested for a farmer (SCH-8)."""

    response: MatchResponse
