"""Database access for crop cycles."""

from __future__ import annotations

from uuid import UUID

from khetsetu_shared.contracts.common import PageRequest
from khetsetu_shared.contracts.farm import CycleCreate
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.farm_models import CropCycle, FarmField
from app.models.master_models import Crop
from app.repositories.paging import fetch_page
from app.repositories.void_queries import VoidQueries


class CycleRepository:
    """Reads and writes the crop_cycles table."""

    def __init__(self, session: AsyncSession) -> None:
        """Use the session of the current unit of work."""
        self._session = session
        self._void_queries = VoidQueries(session, CropCycle)

    async def add_cycle(self, field_id: UUID, data: CycleCreate, created_by: UUID) -> CropCycle:
        """Insert a crop cycle and return it."""
        cycle = CropCycle(field_id=field_id, created_by=created_by, **data.model_dump())
        self._session.add(cycle)
        await self._session.flush()
        await self._session.refresh(cycle)
        return cycle

    async def find_by_id(self, cycle_id: UUID) -> CropCycle | None:
        """Return the active crop cycle with this id, if any."""
        statement = select(CropCycle).where(CropCycle.id == cycle_id, CropCycle.voided_at.is_(None))
        return await self._session.scalar(statement)

    async def list_for_field(
        self, field_id: UUID, page: PageRequest
    ) -> tuple[list[CropCycle], int]:
        """Return one page of the field's active crop cycles and the total."""
        return await fetch_page(self._session, CropCycle, [CropCycle.field_id == field_id], page)

    async def count_active_for_field(self, field_id: UUID) -> int:
        """Count the field's active crop cycles."""
        statement = (
            select(func.count())
            .select_from(CropCycle)
            .where(CropCycle.field_id == field_id, CropCycle.voided_at.is_(None))
        )
        return await self._session.scalar(statement) or 0

    async def all_for_farmer(self, farmer_id: UUID) -> list[CropCycle]:
        """Return every active crop cycle on the farmer's active fields."""
        statement = (
            select(CropCycle)
            .join(FarmField, CropCycle.field_id == FarmField.id)
            .where(
                FarmField.farmer_id == farmer_id,
                FarmField.voided_at.is_(None),
                CropCycle.voided_at.is_(None),
            )
        )
        return list((await self._session.scalars(statement)).all())

    async def crop_names_for_farmers(self, farmer_ids: list[UUID]) -> dict[UUID, set[str]]:
        """Return the names of the crops on each farmer's active crop cycles."""
        statement = (
            select(FarmField.farmer_id, Crop.name)
            .select_from(CropCycle)
            .join(FarmField, CropCycle.field_id == FarmField.id)
            .join(Crop, CropCycle.crop_id == Crop.id)
            .where(
                FarmField.farmer_id.in_(farmer_ids),
                FarmField.voided_at.is_(None),
                CropCycle.voided_at.is_(None),
            )
        )
        names: dict[UUID, set[str]] = {}
        for farmer_id, name in (await self._session.execute(statement)).all():
            names.setdefault(farmer_id, set()).add(name)
        return names

    async def void(self, cycle_id: UUID, reason: str) -> None:
        """Void the crop cycle."""
        await self._void_queries.void(cycle_id, reason)
