"""Contracts for the crop list and season calendar (RMD-1)."""

from __future__ import annotations

import datetime as dt
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from khetsetu_shared.contracts.common import Season, SoilType, WaterNeed
from khetsetu_shared.contracts.farm import MAX_NAME_LENGTH, MAX_YEAR, MIN_YEAR

MAX_DURATION_DAYS = 400


class CropCreate(BaseModel):
    """A crop the admin adds to the master list."""

    name: str = Field(min_length=1, max_length=MAX_NAME_LENGTH)
    family: str = Field(min_length=1, max_length=MAX_NAME_LENGTH)
    suitable_seasons: list[Season] = Field(min_length=1)
    suitable_soils: list[SoilType] = Field(min_length=1)
    water_need: WaterNeed
    duration_days: int = Field(ge=1, le=MAX_DURATION_DAYS)


class CropRead(BaseModel):
    """A crop in the master list."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    family: str
    suitable_seasons: list[Season]
    suitable_soils: list[SoilType]
    water_need: WaterNeed
    duration_days: int


class SeasonCreate(BaseModel):
    """A season with its dates for one year."""

    name: Season
    year: int = Field(ge=MIN_YEAR, le=MAX_YEAR)
    start_date: dt.date
    end_date: dt.date

    @model_validator(mode="after")
    def validate_dates(self) -> SeasonCreate:
        """Require the season to end after it starts."""
        if self.end_date <= self.start_date:
            raise ValueError("end_date must be after start_date")
        return self


class SeasonRead(BaseModel):
    """A season calendar entry."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: Season
    year: int
    start_date: dt.date
    end_date: dt.date
