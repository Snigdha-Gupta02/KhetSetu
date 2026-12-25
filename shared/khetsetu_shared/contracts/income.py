"""Contracts for income records (BAL-1)."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from khetsetu_shared.contracts.common import IncomeType
from khetsetu_shared.contracts.farm import MAX_AMOUNT, MAX_QUANTITY, MAX_UNIT_LENGTH

MAX_BUYER_LENGTH = 100


class IncomeCreate(BaseModel):
    """Money received by a farmer. The amount of a sale is calculated, never typed."""

    type: IncomeType
    crop_id: UUID | None = None
    cycle_id: UUID | None = None
    quantity: Decimal | None = Field(default=None, gt=0, le=MAX_QUANTITY)
    unit: str | None = Field(default=None, min_length=1, max_length=MAX_UNIT_LENGTH)
    price: Decimal | None = Field(default=None, gt=0, le=MAX_AMOUNT, decimal_places=2)
    amount: Decimal | None = Field(default=None, gt=0, le=MAX_AMOUNT, decimal_places=2)
    buyer: str | None = Field(default=None, min_length=1, max_length=MAX_BUYER_LENGTH)
    date: dt.date

    @model_validator(mode="after")
    def validate_income(self) -> IncomeCreate:
        """Require crop, quantity, unit and price for a sale and an amount for other income."""
        if self.date > dt.date.today():
            raise ValueError("date cannot be in the future")
        if self.type == IncomeType.SALE:
            self._validate_sale()
        elif self.amount is None:
            raise ValueError("amount is required")
        return self

    def _validate_sale(self) -> None:
        if self.amount is not None:
            raise ValueError("the amount of a sale is calculated")
        if None in (self.quantity, self.unit, self.price):
            raise ValueError("quantity, unit and price are required for a sale")
        if self.crop_id is None and self.cycle_id is None:
            raise ValueError("a sale needs a crop or a crop cycle")


class IncomeRead(BaseModel):
    """A recorded income."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    farmer_id: UUID
    cycle_id: UUID | None
    crop_id: UUID | None
    type: IncomeType
    quantity: Decimal | None
    unit: str | None
    price: Decimal | None
    amount: Decimal
    buyer: str | None
    date: dt.date
    created_at: dt.datetime
