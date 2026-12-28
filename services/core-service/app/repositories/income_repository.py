"""Database access for incomes."""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from khetsetu_shared.contracts.common import PageRequest
from khetsetu_shared.contracts.income import IncomeCreate
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.income_models import Income
from app.repositories.paging import fetch_page
from app.repositories.void_queries import VoidQueries


class IncomeRepository:
    """Reads and writes the incomes table."""

    def __init__(self, session: AsyncSession) -> None:
        """Use the session of the current unit of work."""
        self._session = session
        self._void_queries = VoidQueries(session, Income)

    async def add_income(
        self, farmer_id: UUID, data: IncomeCreate, amount: Decimal, created_by: UUID
    ) -> Income:
        """Insert an income with its calculated amount and return it."""
        income = Income(
            farmer_id=farmer_id,
            created_by=created_by,
            **data.model_dump(exclude={"amount"}),
            amount=amount,
        )
        self._session.add(income)
        await self._session.flush()
        await self._session.refresh(income)
        return income

    async def find_by_id(self, income_id: UUID) -> Income | None:
        """Return the active income with this id, if any."""
        statement = select(Income).where(Income.id == income_id, Income.voided_at.is_(None))
        return await self._session.scalar(statement)

    async def list_for_farmer(self, farmer_id: UUID, page: PageRequest) -> tuple[list[Income], int]:
        """Return one page of the farmer's active incomes and the total."""
        return await fetch_page(self._session, Income, [Income.farmer_id == farmer_id], page)

    async def all_for_farmer(self, farmer_id: UUID) -> list[Income]:
        """Return every active income of the farmer."""
        statement = select(Income).where(Income.farmer_id == farmer_id, Income.voided_at.is_(None))
        return list((await self._session.scalars(statement)).all())

    async def count_active_for_cycle(self, cycle_id: UUID) -> int:
        """Count active incomes recorded against the crop cycle."""
        statement = (
            select(func.count())
            .select_from(Income)
            .where(Income.cycle_id == cycle_id, Income.voided_at.is_(None))
        )
        return await self._session.scalar(statement) or 0

    async def void(self, income_id: UUID, reason: str) -> None:
        """Void the income."""
        await self._void_queries.void(income_id, reason)
