"""Database access for expenses."""

from __future__ import annotations

from uuid import UUID

from khetsetu_shared.contracts.common import PageRequest
from khetsetu_shared.contracts.farm import ExpenseCreate
from sqlalchemy import ColumnElement, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.farm_models import Expense
from app.repositories.paging import fetch_page
from app.repositories.void_queries import VoidQueries


class ExpenseRepository:
    """Reads and writes the expenses table."""

    def __init__(self, session: AsyncSession) -> None:
        """Use the session of the current unit of work."""
        self._session = session
        self._void_queries = VoidQueries(session, Expense)

    async def add_expense(self, farmer_id: UUID, data: ExpenseCreate, created_by: UUID) -> Expense:
        """Insert an expense and return it."""
        expense = Expense(
            farmer_id=farmer_id,
            created_by=created_by,
            **data.model_dump(exclude={"acknowledge_warnings"}),
        )
        self._session.add(expense)
        await self._session.flush()
        await self._session.refresh(expense)
        return expense

    async def find_by_id(self, expense_id: UUID) -> Expense | None:
        """Return the active expense with this id, if any."""
        statement = select(Expense).where(Expense.id == expense_id, Expense.voided_at.is_(None))
        return await self._session.scalar(statement)

    async def list_for_farmer(
        self, farmer_id: UUID, page: PageRequest
    ) -> tuple[list[Expense], int]:
        """Return one page of the farmer's active expenses and the total."""
        return await fetch_page(self._session, Expense, [Expense.farmer_id == farmer_id], page)

    async def has_duplicate(self, farmer_id: UUID, data: ExpenseCreate) -> bool:
        """Return True if an active expense has the same farmer, category, amount and date."""
        statement = (
            select(func.count())
            .select_from(Expense)
            .where(
                Expense.farmer_id == farmer_id,
                Expense.category == data.category,
                Expense.amount == data.amount,
                Expense.date == data.date,
                Expense.voided_at.is_(None),
            )
        )
        return (await self._session.scalar(statement) or 0) > 0

    async def count_active_for_field(self, field_id: UUID) -> int:
        """Count active expenses recorded against the field."""
        return await self._count_active(Expense.field_id == field_id)

    async def count_active_for_cycle(self, cycle_id: UUID) -> int:
        """Count active expenses recorded against the crop cycle."""
        return await self._count_active(Expense.cycle_id == cycle_id)

    async def all_for_farmer(self, farmer_id: UUID) -> list[Expense]:
        """Return every active expense of the farmer."""
        statement = select(Expense).where(
            Expense.farmer_id == farmer_id, Expense.voided_at.is_(None)
        )
        return list((await self._session.scalars(statement)).all())

    async def void(self, expense_id: UUID, reason: str) -> None:
        """Void the expense."""
        await self._void_queries.void(expense_id, reason)

    async def _count_active(self, condition: ColumnElement[bool]) -> int:
        statement = (
            select(func.count()).select_from(Expense).where(condition, Expense.voided_at.is_(None))
        )
        return await self._session.scalar(statement) or 0
