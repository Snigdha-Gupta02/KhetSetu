"""Contracts for field agents and farmers."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from khetsetu_shared.contracts.auth import (
    MAX_PASSWORD_LENGTH,
    MAX_USERNAME_LENGTH,
    MIN_PASSWORD_LENGTH,
    MIN_USERNAME_LENGTH,
    PHONE_PATTERN,
    PIN_PATTERN,
)
from khetsetu_shared.contracts.common import (
    Gender,
    LandOwnership,
    Language,
    Role,
    SocialCategory,
)
from khetsetu_shared.states import INDIAN_STATES

MAX_NAME_LENGTH = 120
MAX_PLACE_LENGTH = 100
MAX_FARMER_AGE = 120
MAX_LAND_ACRES = Decimal("100000")


class AgentCreate(BaseModel):
    """Data an admin enters to create a field agent."""

    username: str = Field(min_length=MIN_USERNAME_LENGTH, max_length=MAX_USERNAME_LENGTH)
    password: str = Field(min_length=MIN_PASSWORD_LENGTH, max_length=MAX_PASSWORD_LENGTH)


class AgentRead(BaseModel):
    """A field agent as shown to an admin."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    username: str
    role: Role
    created_at: datetime


class FarmerCreate(BaseModel):
    """Profile a field agent records for a farmer (ENT-2)."""

    name: str = Field(min_length=1, max_length=MAX_NAME_LENGTH)
    phone: str = Field(pattern=PHONE_PATTERN)
    pin: str = Field(pattern=PIN_PATTERN)
    village: str = Field(min_length=1, max_length=MAX_PLACE_LENGTH)
    district: str = Field(min_length=1, max_length=MAX_PLACE_LENGTH)
    state: str
    language: Language
    age: int = Field(ge=0, le=MAX_FARMER_AGE)
    gender: Gender
    social_category: SocialCategory
    land_ownership: LandOwnership
    total_land_acres: Decimal = Field(ge=0, le=MAX_LAND_ACRES, decimal_places=2)
    annual_income: Decimal | None = Field(default=None, ge=0, decimal_places=2)

    @field_validator("state")
    @classmethod
    def validate_state(cls, value: str) -> str:
        """Accept only known Indian states and union territories."""
        if value not in INDIAN_STATES:
            raise ValueError("unknown state")
        return value


class FarmerRead(BaseModel):
    """A farmer profile without secrets."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    phone: str
    village: str
    district: str
    state: str
    language: Language
    age: int
    gender: Gender
    social_category: SocialCategory
    land_ownership: LandOwnership
    total_land_acres: Decimal
    annual_income: Decimal | None
    agent_id: UUID
    created_at: datetime


class FarmerAssign(BaseModel):
    """Admin request to assign or reassign a farmer to a field agent."""

    agent_id: UUID
