"""ORM models of fields, crop cycles and expenses."""

from __future__ import annotations

import datetime as dt
import uuid
from decimal import Decimal

from khetsetu_shared.contracts.common import (
    CycleStatus,
    ExpenseCategory,
    IrrigationSource,
    Season,
    SoilType,
)
from khetsetu_shared.database import enum_column
from sqlalchemy import Date, ForeignKey, Index, Integer, Numeric, String, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.constants import SCHEMA_NAME
from app.models.base import Base, RecordMixin

NAME_LENGTH = 100
ITEM_LENGTH = 120
UNIT_LENGTH = 20
AREA_PRECISION = 12
AMOUNT_PRECISION = 14
DECIMAL_SCALE = 2
QUANTITY_SCALE = 3
IS_ACTIVE = text("voided_at IS NULL")


def _reference(table: str) -> ForeignKey:
    return ForeignKey(f"{SCHEMA_NAME}.{table}.id")


class FarmField(RecordMixin, Base):
    """A plot of land belonging to a farmer."""

    __tablename__ = "fields"
    __table_args__ = (
        Index(
            "uq_fields_farmer_name", "farmer_id", "name", unique=True, postgresql_where=IS_ACTIVE
        ),
    )

    farmer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), _reference("farmers"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(NAME_LENGTH), nullable=False)
    area_acres: Mapped[Decimal] = mapped_column(
        Numeric(AREA_PRECISION, DECIMAL_SCALE), nullable=False
    )
    soil: Mapped[SoilType] = mapped_column(enum_column(SoilType), nullable=False)
    irrigation: Mapped[IrrigationSource] = mapped_column(
        enum_column(IrrigationSource), nullable=False
    )


class CropCycle(RecordMixin, Base):
    """A crop grown on a field in one season."""

    __tablename__ = "crop_cycles"

    field_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), _reference("fields"), index=True, nullable=False
    )
    crop_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), _reference("crops"), nullable=False
    )
    season: Mapped[Season] = mapped_column(enum_column(Season), nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    sowing_date: Mapped[dt.date] = mapped_column(Date, nullable=False)
    area_acres: Mapped[Decimal] = mapped_column(
        Numeric(AREA_PRECISION, DECIMAL_SCALE), nullable=False
    )
    status: Mapped[CycleStatus] = mapped_column(
        enum_column(CycleStatus), default=CycleStatus.ACTIVE, nullable=False
    )


class Expense(RecordMixin, Base):
    """One input or cost line."""

    __tablename__ = "expenses"
    __table_args__ = (
        Index("ix_expenses_farmer_category_amount_date", "farmer_id", "category", "amount", "date"),
    )

    farmer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), _reference("farmers"), index=True, nullable=False
    )
    field_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), _reference("fields"), index=True, nullable=True
    )
    cycle_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), _reference("crop_cycles"), index=True, nullable=True
    )
    category: Mapped[ExpenseCategory] = mapped_column(enum_column(ExpenseCategory), nullable=False)
    item: Mapped[str] = mapped_column(String(ITEM_LENGTH), nullable=False)
    quantity: Mapped[Decimal | None] = mapped_column(
        Numeric(AMOUNT_PRECISION, QUANTITY_SCALE), nullable=True
    )
    unit: Mapped[str | None] = mapped_column(String(UNIT_LENGTH), nullable=True)
    amount: Mapped[Decimal] = mapped_column(
        Numeric(AMOUNT_PRECISION, DECIMAL_SCALE), nullable=False
    )
    date: Mapped[dt.date] = mapped_column(Date, nullable=False)
