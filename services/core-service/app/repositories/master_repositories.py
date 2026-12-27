"""Database access for the crop list and season calendar."""

from __future__ import annotations

import datetime as dt
from uuid import UUID

from khetsetu_shared.contracts.common import Season
from khetsetu_shared.contracts.master import CropCreate, SeasonCreate
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.master_models import Crop, SeasonCalendar
from app.repositories.paging import fetch_page
from app.repositories.void_queries import VoidQueries


class CropRepository:
    """Reads and writes the crops table."""

    def __init__(self, session: AsyncSession) -> None:
        """Use the session of the current unit of work."""
        self._session = session
        self._void_queries = VoidQueries(session, Crop)

    async def add_crop(self, data: CropCreate, created_by: UUID) -> Crop:
        """Insert a crop and return it."""
        crop = Crop(
            **data.model_dump(exclude={"suitable_seasons", "suitable_soils"}),
            suitable_seasons=[season.value for season in data.suitable_seasons],
            suitable_soils=[soil.value for soil in data.suitable_soils],
            created_by=created_by,
        )
        self._session.add(crop)
        await self._session.flush()
        await self._session.refresh(crop)
        return crop

    async def find_by_id(self, crop_id: UUID) -> Crop | None:
        """Return the active crop with this id, if any."""
        statement = select(Crop).where(Crop.id == crop_id, Crop.voided_at.is_(None))
        return await self._session.scalar(statement)

    async def names_by_id(self, crop_ids: set[UUID]) -> dict[UUID, str]:
        """Return the names of the crops, including voided ones, so old reports stay readable."""
        statement = select(Crop.id, Crop.name).where(Crop.id.in_(crop_ids))
        return {crop_id: name for crop_id, name in (await self._session.execute(statement)).all()}

    async def find_by_name(self, name: str) -> Crop | None:
        """Return the active crop with this name, if any."""
        statement = select(Crop).where(Crop.name == name, Crop.voided_at.is_(None))
        return await self._session.scalar(statement)

    async def all_active(self) -> list[Crop]:
        """Return every active crop."""
        statement = select(Crop).where(Crop.voided_at.is_(None)).order_by(Crop.name)
        return list((await self._session.scalars(statement)).all())

    async def list_crops(self, limit: int, offset: int) -> tuple[list[Crop], int]:
        """Return one page of active crops and the total."""
        return await fetch_page(self._session, Crop, [], limit, offset)

    async def void(self, crop_id: UUID, reason: str) -> None:
        """Void the crop."""
        await self._void_queries.void(crop_id, reason)


class SeasonRepository:
    """Reads and writes the season_calendar table."""

    def __init__(self, session: AsyncSession) -> None:
        """Use the session of the current unit of work."""
        self._session = session
        self._void_queries = VoidQueries(session, SeasonCalendar)

    async def add_season(self, data: SeasonCreate, created_by: UUID) -> SeasonCalendar:
        """Insert a season and return it."""
        season = SeasonCalendar(**data.model_dump(), created_by=created_by)
        self._session.add(season)
        await self._session.flush()
        await self._session.refresh(season)
        return season

    async def find_by_id(self, season_id: UUID) -> SeasonCalendar | None:
        """Return the active season with this id, if any."""
        statement = select(SeasonCalendar).where(
            SeasonCalendar.id == season_id, SeasonCalendar.voided_at.is_(None)
        )
        return await self._session.scalar(statement)

    async def find_by_name_and_year(self, name: Season, year: int) -> SeasonCalendar | None:
        """Return the active entry for this season and year, if any."""
        statement = select(SeasonCalendar).where(
            SeasonCalendar.name == name,
            SeasonCalendar.year == year,
            SeasonCalendar.voided_at.is_(None),
        )
        return await self._session.scalar(statement)

    async def starting_between(self, after: dt.date, until: dt.date) -> list[SeasonCalendar]:
        """Return active seasons that start after one date and on or before another."""
        statement = select(SeasonCalendar).where(
            SeasonCalendar.start_date > after,
            SeasonCalendar.start_date <= until,
            SeasonCalendar.voided_at.is_(None),
        )
        return list((await self._session.scalars(statement)).all())

    async def list_seasons(self, limit: int, offset: int) -> tuple[list[SeasonCalendar], int]:
        """Return one page of active seasons and the total."""
        return await fetch_page(self._session, SeasonCalendar, [], limit, offset)

    async def void(self, season_id: UUID, reason: str) -> None:
        """Void the season entry."""
        await self._void_queries.void(season_id, reason)
