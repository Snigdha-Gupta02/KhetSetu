"""ORM models of income records and application settings."""

from __future__ import annotations

import datetime as dt
import uuid
from decimal import Decimal

from khetsetu_shared.contracts.common import IncomeType
from khetsetu_shared.database import enum_column
from sqlalchemy import Date, DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.constants import SCHEMA_NAME
from app.models.base import Base, RecordMixin
from app.models.farm_models import AMOUNT_PRECISION, DECIMAL_SCALE, QUANTITY_SCALE, UNIT_LENGTH

BUYER_LENGTH = 100
SETTING_LENGTH = 64


def _reference(table: str) -> ForeignKey:
    return ForeignKey(f"{SCHEMA_NAME}.{table}.id")


class Income(RecordMixin, Base):
    """Money received by a farmer."""

    __tablename__ = "incomes"

    farmer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), _reference("farmers"), index=True, nullable=False
    )
    cycle_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), _reference("crop_cycles"), index=True, nullable=True
    )
    crop_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), _reference("crops"), nullable=True
    )
    type: Mapped[IncomeType] = mapped_column(enum_column(IncomeType), nullable=False)
    quantity: Mapped[Decimal | None] = mapped_column(
        Numeric(AMOUNT_PRECISION, QUANTITY_SCALE), nullable=True
    )
    unit: Mapped[str | None] = mapped_column(String(UNIT_LENGTH), nullable=True)
    price: Mapped[Decimal | None] = mapped_column(
        Numeric(AMOUNT_PRECISION, DECIMAL_SCALE), nullable=True
    )
    amount: Mapped[Decimal] = mapped_column(
        Numeric(AMOUNT_PRECISION, DECIMAL_SCALE), nullable=False
    )
    buyer: Mapped[str | None] = mapped_column(String(BUYER_LENGTH), nullable=True)
    date: Mapped[dt.date] = mapped_column(Date, nullable=False)


class AppSetting(Base):
    """One named setting of the application."""

    __tablename__ = "app_settings"

    key: Mapped[str] = mapped_column(String(SETTING_LENGTH), primary_key=True)
    value: Mapped[str] = mapped_column(String(SETTING_LENGTH), nullable=False)
    updated_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
