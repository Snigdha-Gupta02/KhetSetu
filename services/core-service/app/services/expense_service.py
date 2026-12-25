"""Business rules for expenses (ENT-5, ENT-8, ENT-10, ENT-11)."""

from __future__ import annotations

import logging
from collections.abc import Callable
from uuid import UUID

from khetsetu_shared.contracts.common import Actor, Page, PageRequest
from khetsetu_shared.contracts.farm import ExpenseCreate, ExpenseRead, VoidRequest
from khetsetu_shared.errors import NotFoundError, ValidationAppError

from app.repositories.unit_of_work import UnitOfWork
from app.services.access import require_confirmation, require_page_within_limit
from app.services.farm_record_loader import FarmRecordLoader
from app.services.farmer_access import FarmerAccessGuard

logger = logging.getLogger(__name__)

EXPENSE_ENTITY = "expense"
DUPLICATE_WARNING = "An expense with the same category, amount and date already exists"


class ExpenseService:
    """Creates, lists and voids expenses."""

    def __init__(
        self,
        unit_of_work_factory: Callable[[], UnitOfWork],
        guard: FarmerAccessGuard,
        loader: FarmRecordLoader,
        max_page_size: int,
    ) -> None:
        """Receive collaborators; none is created here."""
        self._unit_of_work_factory = unit_of_work_factory
        self._guard = guard
        self._loader = loader
        self._max_page_size = max_page_size

    async def create_expense(
        self, actor: Actor, farmer_id: UUID, data: ExpenseCreate
    ) -> ExpenseRead:
        """Record an expense line for an assigned farmer.

        Raises:
            NotFoundError: If the field or crop cycle is not the farmer's.
            ConfirmationRequiredError: If a duplicate is suspected and not acknowledged.

        """
        async with self._unit_of_work_factory() as unit_of_work:
            await self._guard.load_for_edit(unit_of_work, actor, farmer_id)
            await self._check_links(unit_of_work, farmer_id, data)
            if await unit_of_work.expenses.has_duplicate(farmer_id, data):
                require_confirmation([DUPLICATE_WARNING], data.acknowledge_warnings)
            expense = await unit_of_work.expenses.add_expense(farmer_id, data, actor.id)
            created = ExpenseRead.model_validate(expense)
            await unit_of_work.audit.record_creation(actor, EXPENSE_ENTITY, created.id)
        logger.info("Expense %s created by %s", created.id, actor.id)
        return created

    async def list_expenses(
        self, actor: Actor, farmer_id: UUID, page: PageRequest
    ) -> Page[ExpenseRead]:
        """List the expenses of a farmer the actor may see."""
        require_page_within_limit(page, self._max_page_size)
        async with self._unit_of_work_factory() as unit_of_work:
            await self._guard.load_for_view(unit_of_work, actor, farmer_id)
            expenses, total = await unit_of_work.expenses.list_for_farmer(
                farmer_id, page.limit, page.offset
            )
            items = [ExpenseRead.model_validate(expense) for expense in expenses]
        return Page[ExpenseRead](items=items, total=total, limit=page.limit, offset=page.offset)

    async def void_expense(self, actor: Actor, expense_id: UUID, request: VoidRequest) -> None:
        """Void an expense; reports then recalculate without it."""
        async with self._unit_of_work_factory() as unit_of_work:
            await self._loader.expense_for_edit(unit_of_work, actor, expense_id)
            await unit_of_work.expenses.void(expense_id, request.reason)
        logger.info("Expense %s voided by %s", expense_id, actor.id)

    @staticmethod
    async def _check_links(unit_of_work: UnitOfWork, farmer_id: UUID, data: ExpenseCreate) -> None:
        if data.field_id is not None:
            field = await unit_of_work.fields.find_by_id(data.field_id)
            if field is None or field.farmer_id != farmer_id:
                raise NotFoundError("Field not found")
        if data.cycle_id is not None:
            cycle = await unit_of_work.cycles.find_by_id(data.cycle_id)
            cycle_field = cycle and await unit_of_work.fields.find_by_id(cycle.field_id)
            if cycle_field is None or cycle_field.farmer_id != farmer_id:
                raise NotFoundError("Crop cycle not found")
            if data.field_id is not None and cycle.field_id != data.field_id:
                raise ValidationAppError("The crop cycle belongs to a different field")
