"""ORM models of schemes, their rules and their matches."""

from __future__ import annotations

import datetime as dt
import uuid
from decimal import Decimal

from khetsetu_shared.contracts.common import (
    MatchResponse,
    MatchResult,
    SchemeLevel,
    SchemeStatus,
)
from khetsetu_shared.database import enum_column
from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.constants import SCHEMA_NAME
from app.models.base import Base, RecordMixin
from app.models.farm_models import DECIMAL_SCALE
from app.models.farmer_model import LAND_PRECISION

NAME_LENGTH = 150
STATE_LENGTH = 100
LINK_LENGTH = 300
ITEM_LENGTH = 120
BENEFIT_LENGTH = 500
REASON_LENGTH = 255
INCOME_PRECISION = 14


def _reference(table: str) -> ForeignKey:
    return ForeignKey(f"{SCHEMA_NAME}.{table}.id")


def _text_list() -> Mapped[list[str]]:
    return mapped_column(ARRAY(String(REASON_LENGTH)), nullable=False, server_default="{}")


class Scheme(RecordMixin, Base):
    """A government scheme and the text it was read from."""

    __tablename__ = "schemes"

    name: Mapped[str] = mapped_column(String(NAME_LENGTH), nullable=False)
    level: Mapped[SchemeLevel] = mapped_column(enum_column(SchemeLevel), nullable=False)
    state: Mapped[str | None] = mapped_column(String(STATE_LENGTH), nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    deadline: Mapped[dt.date | None] = mapped_column(Date, nullable=True)
    link: Mapped[str | None] = mapped_column(String(LINK_LENGTH), nullable=True)
    source_text: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[SchemeStatus] = mapped_column(
        enum_column(SchemeStatus), nullable=False, default=SchemeStatus.DRAFT
    )


class SchemeRuleSet(Base):
    """The eligibility rules of one scheme (SCH-2)."""

    __tablename__ = "scheme_rules"

    scheme_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), _reference("schemes"), primary_key=True
    )
    states: Mapped[list[str]] = _text_list()
    min_land: Mapped[Decimal | None] = mapped_column(
        Numeric(LAND_PRECISION, DECIMAL_SCALE), nullable=True
    )
    max_land: Mapped[Decimal | None] = mapped_column(
        Numeric(LAND_PRECISION, DECIMAL_SCALE), nullable=True
    )
    crops: Mapped[list[str]] = _text_list()
    categories: Mapped[list[str]] = _text_list()
    genders: Mapped[list[str]] = _text_list()
    min_age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    max_age: Mapped[int | None] = mapped_column(Integer, nullable=True)
    max_income: Mapped[Decimal | None] = mapped_column(
        Numeric(INCOME_PRECISION, DECIMAL_SCALE), nullable=True
    )
    documents: Mapped[list[str]] = _text_list()
    benefit: Mapped[str] = mapped_column(String(BENEFIT_LENGTH), nullable=False, default="")


class SchemeMatch(Base):
    """How one farmer stands against one scheme (SCH-4)."""

    __tablename__ = "scheme_matches"
    __table_args__ = (UniqueConstraint("scheme_id", "farmer_id", name="uq_scheme_matches"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    scheme_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), _reference("schemes"), index=True, nullable=False
    )
    farmer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), _reference("farmers"), index=True, nullable=False
    )
    result: Mapped[MatchResult] = mapped_column(enum_column(MatchResult), nullable=False)
    reasons: Mapped[list[str]] = _text_list()
    missing_fields: Mapped[list[str]] = _text_list()
    response: Mapped[MatchResponse | None] = mapped_column(
        enum_column(MatchResponse), nullable=True
    )
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
