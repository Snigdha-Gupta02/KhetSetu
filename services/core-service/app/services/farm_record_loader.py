"""Loads fields, crop cycles and expenses together with the access check on their farmer."""

from __future__ import annotations

from uuid import UUID

from khetsetu_shared.contracts.common import Actor
from khetsetu_shared.errors import NotFoundError

from app.repositories.farm_ports import CycleRecord, ExpenseRecord, FieldRecord, IncomeRecord
from app.repositories.unit_of_work import UnitOfWork
from app.services.farmer_access import FarmerAccessGuard

FIELD_NOT_FOUND = "Field not found"
CYCLE_NOT_FOUND = "Crop cycle not found"
EXPENSE_NOT_FOUND = "Expense not found"
INCOME_NOT_FOUND = "Income not found"


class FarmRecordLoader:
    """Finds a record and checks that the actor may see or change its farmer."""

    def __init__(self, guard: FarmerAccessGuard) -> None:
        """Use the guard that checks farmer access."""
        self._guard = guard

    async def field_for_view(
        self, unit_of_work: UnitOfWork, actor: Actor, field_id: UUID
    ) -> FieldRecord:
        """Return the field if the actor may see its farmer."""
        field = await self._find_field(unit_of_work, field_id)
        await self._guard.load_for_view(unit_of_work, actor, field.farmer_id)
        return field

    async def field_for_edit(
        self, unit_of_work: UnitOfWork, actor: Actor, field_id: UUID
    ) -> FieldRecord:
        """Return the field if the actor may change its farmer's data."""
        field = await self._find_field(unit_of_work, field_id)
        await self._guard.load_for_edit(unit_of_work, actor, field.farmer_id)
        return field

    async def cycle_for_edit(
        self, unit_of_work: UnitOfWork, actor: Actor, cycle_id: UUID
    ) -> CycleRecord:
        """Return the crop cycle if the actor may change its farmer's data."""
        cycle = await unit_of_work.cycles.find_by_id(cycle_id)
        if cycle is None:
            raise NotFoundError(CYCLE_NOT_FOUND)
        await self.field_for_edit(unit_of_work, actor, cycle.field_id)
        return cycle

    async def expense_for_edit(
        self, unit_of_work: UnitOfWork, actor: Actor, expense_id: UUID
    ) -> ExpenseRecord:
        """Return the expense if the actor may change its farmer's data."""
        expense = await unit_of_work.expenses.find_by_id(expense_id)
        if expense is None:
            raise NotFoundError(EXPENSE_NOT_FOUND)
        await self._guard.load_for_edit(unit_of_work, actor, expense.farmer_id)
        return expense

    async def income_for_edit(
        self, unit_of_work: UnitOfWork, actor: Actor, income_id: UUID
    ) -> IncomeRecord:
        """Return the income if the actor may change its farmer's data."""
        income = await unit_of_work.incomes.find_by_id(income_id)
        if income is None:
            raise NotFoundError(INCOME_NOT_FOUND)
        await self._guard.load_for_edit(unit_of_work, actor, income.farmer_id)
        return income

    @staticmethod
    async def _find_field(unit_of_work: UnitOfWork, field_id: UUID) -> FieldRecord:
        field = await unit_of_work.fields.find_by_id(field_id)
        if field is None:
            raise NotFoundError(FIELD_NOT_FOUND)
        return field
