"""ORM models of the admin-maintained crop list and season calendar."""

from __future__ import annotations

import datetime as dt

from khetsetu_shared.contracts.common import Season, WaterNeed
from khetsetu_shared.database import enum_column
from sqlalchemy import ARRAY, Date, Index, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, RecordMixin
from app.models.columns import ENUM_LENGTH

NAME_LENGTH = 100
IS_ACTIVE = text("voided_at IS NULL")


class Crop(RecordMixin, Base):
    """A crop in the master list."""

    __tablename__ = "crops"
    __table_args__ = (Index("uq_crops_name", "name", unique=True, postgresql_where=IS_ACTIVE),)

    name: Mapped[str] = mapped_column(String(NAME_LENGTH), nullable=False)
    family: Mapped[str] = mapped_column(String(NAME_LENGTH), nullable=False)
    suitable_seasons: Mapped[list[str]] = mapped_column(ARRAY(String(ENUM_LENGTH)), nullable=False)
    suitable_soils: Mapped[list[str]] = mapped_column(ARRAY(String(ENUM_LENGTH)), nullable=False)
    water_need: Mapped[WaterNeed] = mapped_column(enum_column(WaterNeed), nullable=False)
    duration_days: Mapped[int] = mapped_column(Integer, nullable=False)


class SeasonCalendar(RecordMixin, Base):
    """The dates of one season in one year."""

    __tablename__ = "season_calendar"
    __table_args__ = (
        Index(
            "uq_season_calendar_name_year", "name", "year", unique=True, postgresql_where=IS_ACTIVE
        ),
    )

    name: Mapped[Season] = mapped_column(enum_column(Season), nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    start_date: Mapped[dt.date] = mapped_column(Date, nullable=False)
    end_date: Mapped[dt.date] = mapped_column(Date, nullable=False)
