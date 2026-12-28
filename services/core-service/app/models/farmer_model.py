"""ORM model of farmers."""

from __future__ import annotations

import uuid
from decimal import Decimal

from khetsetu_shared.contracts.common import Gender, LandOwnership, Language, SocialCategory
from sqlalchemy import Enum, ForeignKey, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.constants import SCHEMA_NAME
from app.models.base import Base, LoginGuardMixin, RecordMixin
from app.models.user_model import HASH_LENGTH, ROLE_COLUMN_LENGTH

NAME_LENGTH = 120
PLACE_LENGTH = 100
PHONE_LENGTH = 10
LAND_PRECISION = 12
DECIMAL_SCALE = 2


def _enum_column(enum_class: type) -> Enum:
    return Enum(enum_class, native_enum=False, length=ROLE_COLUMN_LENGTH)


class Farmer(RecordMixin, LoginGuardMixin, Base):
    """A farmer profile; the farmer logs in with phone and PIN."""

    __tablename__ = "farmers"

    name: Mapped[str] = mapped_column(String(NAME_LENGTH), nullable=False)
    phone: Mapped[str] = mapped_column(String(PHONE_LENGTH), unique=True, nullable=False)
    pin_hash: Mapped[str] = mapped_column(String(HASH_LENGTH), nullable=False)
    village: Mapped[str] = mapped_column(String(PLACE_LENGTH), nullable=False)
    district: Mapped[str] = mapped_column(String(PLACE_LENGTH), nullable=False)
    state: Mapped[str] = mapped_column(String(PLACE_LENGTH), nullable=False)
    language: Mapped[Language] = mapped_column(_enum_column(Language), nullable=False)
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    gender: Mapped[Gender] = mapped_column(_enum_column(Gender), nullable=False)
    social_category: Mapped[SocialCategory] = mapped_column(
        _enum_column(SocialCategory), nullable=False
    )
    land_ownership: Mapped[LandOwnership] = mapped_column(
        _enum_column(LandOwnership), nullable=False
    )
    total_land_acres: Mapped[Decimal] = mapped_column(
        Numeric(LAND_PRECISION, DECIMAL_SCALE), nullable=False
    )
    annual_income: Mapped[Decimal | None] = mapped_column(
        Numeric(LAND_PRECISION, DECIMAL_SCALE), nullable=True
    )
    agent_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey(f"{SCHEMA_NAME}.users.id"), index=True, nullable=False
    )
