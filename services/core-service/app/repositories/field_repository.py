"""Database access for fields."""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from khetsetu_shared.contracts.common import PageRequest
from khetsetu_shared.contracts.farm import FieldCreate
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.farm_models import FarmField
from app.repositories.paging import fetch_page
from app.repositories.void_queries import VoidQueries


class FieldRepository:
    """Reads and writes the fields table."""

    def __init__(self, session: AsyncSession) -> None:
        """Use the session of the current unit of work."""
        self._session = session
        self._void_queries = VoidQueries(session, FarmField)

    async def add_field(self, farmer_id: UUID, data: FieldCreate, created_by: UUID) -> FarmField:
        """Insert a field and return it."""
        field = FarmField(
            farmer_id=farmer_id,
            created_by=created_by,
            **data.model_dump(exclude={"acknowledge_warnings"}),
        )
        self._session.add(field)
        await self._session.flush()
        await self._session.refresh(field)
        return field

    async def find_by_id(self, field_id: UUID) -> FarmField | None:
        """Return the active field with this id, if any."""
        statement = select(FarmField).where(FarmField.id == field_id, FarmField.voided_at.is_(None))
        return await self._session.scalar(statement)

    async def find_by_name(self, farmer_id: UUID, name: str) -> FarmField | None:
        """Return the farmer's active field with this name, if any."""
        statement = select(FarmField).where(
            FarmField.farmer_id == farmer_id, FarmField.name == name, FarmField.voided_at.is_(None)
        )
        return await self._session.scalar(statement)

    async def list_for_farmer(
        self, farmer_id: UUID, page: PageRequest
    ) -> tuple[list[FarmField], int]:
        """Return one page of the farmer's active fields and the total."""
        return await fetch_page(self._session, FarmField, [FarmField.farmer_id == farmer_id], page)

    async def total_area(self, farmer_id: UUID) -> Decimal:
        """Return the summed area of the farmer's active fields."""
        statement = select(func.coalesce(func.sum(FarmField.area_acres), 0)).where(
            FarmField.farmer_id == farmer_id, FarmField.voided_at.is_(None)
        )
        return Decimal(await self._session.scalar(statement))

    async def all_for_farmer(self, farmer_id: UUID) -> list[FarmField]:
        """Return every active field of the farmer."""
        statement = select(FarmField).where(
            FarmField.farmer_id == farmer_id, FarmField.voided_at.is_(None)
        )
        return list((await self._session.scalars(statement)).all())

    async def void(self, field_id: UUID, reason: str) -> None:
        """Void the field."""
        await self._void_queries.void(field_id, reason)
