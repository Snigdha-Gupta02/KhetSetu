"""Contracts for fields, crop cycles and expenses."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from khetsetu_shared.contracts.common import (
    CycleStatus,
    ExpenseCategory,
    IrrigationSource,
    Season,
    SoilType,
)

MAX_NAME_LENGTH = 100
MAX_ITEM_LENGTH = 120
MAX_UNIT_LENGTH = 20
MAX_REASON_LENGTH = 255
MIN_REASON_LENGTH = 3
MAX_AREA_ACRES = Decimal("100000")
MAX_AMOUNT = Decimal("100000000")
MAX_QUANTITY = Decimal("1000000000")
MIN_YEAR = 2000
MAX_YEAR = 2100


class VoidRequest(BaseModel):
    """Reason for voiding an entry (ENT-11)."""

    reason: str = Field(min_length=MIN_REASON_LENGTH, max_length=MAX_REASON_LENGTH)


class FieldCreate(BaseModel):
    """A plot of land to record for a farmer (ENT-3)."""

    name: str = Field(min_length=1, max_length=MAX_NAME_LENGTH)
    area_acres: Decimal = Field(gt=0, le=MAX_AREA_ACRES, decimal_places=2)
    soil: SoilType
    irrigation: IrrigationSource
    acknowledge_warnings: bool = False


class FieldRead(BaseModel):
    """A recorded field."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    farmer_id: UUID
    name: str
    area_acres: Decimal
    soil: SoilType
    irrigation: IrrigationSource
    created_at: dt.datetime


class CycleCreate(BaseModel):
    """A crop grown on a field in one season (ENT-4)."""

    crop_id: UUID
    season: Season
    year: int = Field(ge=MIN_YEAR, le=MAX_YEAR)
    sowing_date: dt.date
    area_acres: Decimal = Field(gt=0, le=MAX_AREA_ACRES, decimal_places=2)


class CycleRead(BaseModel):
    """A recorded crop cycle."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    field_id: UUID
    crop_id: UUID
    season: Season
    year: int
    sowing_date: dt.date
    area_acres: Decimal
    status: CycleStatus
    created_at: dt.datetime


class ExpenseCreate(BaseModel):
    """An input or cost line for a farmer (ENT-5, ENT-8)."""

    category: ExpenseCategory
    item: str = Field(min_length=1, max_length=MAX_ITEM_LENGTH)
    quantity: Decimal | None = Field(default=None, gt=0, le=MAX_QUANTITY)
    unit: str | None = Field(default=None, min_length=1, max_length=MAX_UNIT_LENGTH)
    amount: Decimal = Field(gt=0, le=MAX_AMOUNT, decimal_places=2)
    date: dt.date
    field_id: UUID | None = None
    cycle_id: UUID | None = None
    acknowledge_warnings: bool = False

    @model_validator(mode="after")
    def validate_line(self) -> ExpenseCreate:
        """Require quantity and unit together, and no future dates."""
        if (self.quantity is None) != (self.unit is None):
            raise ValueError("quantity and unit must be given together")
        if self.date > dt.date.today():
            raise ValueError("date cannot be in the future")
        return self


class ExpenseRead(BaseModel):
    """A recorded expense line."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    farmer_id: UUID
    field_id: UUID | None
    cycle_id: UUID | None
    category: ExpenseCategory
    item: str
    quantity: Decimal | None
    unit: str | None
    amount: Decimal
    date: dt.date
    created_at: dt.datetime
