"""What services may rely on from the crop list and season calendar data layer."""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from khetsetu_shared.contracts.common import Season
from khetsetu_shared.contracts.master import CropCreate, SeasonCreate


class MasterRecord(Protocol):
    """A stored crop or season entry."""

    id: UUID


class CropStore(Protocol):
    """Storage of the crop list."""

    async def add_crop(self, data: CropCreate, created_by: UUID) -> MasterRecord:
        """Insert a crop."""
        ...

    async def find_by_id(self, crop_id: UUID) -> MasterRecord | None:
        """Return the active crop with this id."""
        ...

    async def names_by_id(self, crop_ids: set[UUID]) -> dict[UUID, str]:
        """Return the names of the crops, including voided ones."""
        ...

    async def find_by_name(self, name: str) -> MasterRecord | None:
        """Return the active crop with this name."""
        ...

    async def list_crops(self, limit: int, offset: int) -> tuple[list[MasterRecord], int]:
        """Return one page of crops and the total."""
        ...

    async def void(self, crop_id: UUID, reason: str) -> None:
        """Void the crop."""
        ...


class SeasonStore(Protocol):
    """Storage of the season calendar."""

    async def add_season(self, data: SeasonCreate, created_by: UUID) -> MasterRecord:
        """Insert a season entry."""
        ...

    async def find_by_id(self, season_id: UUID) -> MasterRecord | None:
        """Return the active entry with this id."""
        ...

    async def find_by_name_and_year(self, name: Season, year: int) -> MasterRecord | None:
        """Return the active entry for this season and year."""
        ...

    async def list_seasons(self, limit: int, offset: int) -> tuple[list[MasterRecord], int]:
        """Return one page of entries and the total."""
        ...

    async def void(self, season_id: UUID, reason: str) -> None:
        """Void the entry."""
        ...
