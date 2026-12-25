"""Business rules for incomes (BAL-1, ACC-5)."""

from __future__ import annotations

import logging
from collections.abc import Callable
from decimal import Decimal
from uuid import UUID

from khetsetu_shared.contracts.common import Actor, IncomeType, Page, PageRequest
from khetsetu_shared.contracts.farm import VoidRequest
from khetsetu_shared.contracts.income import IncomeCreate, IncomeRead
from khetsetu_shared.errors import NotFoundError, ValidationAppError

from app.domain.money import to_money
from app.repositories.unit_of_work import UnitOfWork
from app.services.access import require_page_within_limit
from app.services.farm_record_loader import FarmRecordLoader
from app.services.farmer_access import FarmerAccessGuard

logger = logging.getLogger(__name__)

INCOME_ENTITY = "income"


class IncomeService:
    """Creates, lists and voids incomes."""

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

    async def create_income(self, actor: Actor, farmer_id: UUID, data: IncomeCreate) -> IncomeRead:
        """Record an income for an assigned farmer; a sale's amount is quantity times price.

        Raises:
            NotFoundError: If the crop or crop cycle is not the farmer's.
            ValidationAppError: If the crop does not match the crop cycle.

        """
        async with self._unit_of_work_factory() as unit_of_work:
            await self._guard.load_for_edit(unit_of_work, actor, farmer_id)
            data = await self._with_crop(unit_of_work, farmer_id, data)
            amount = self._amount_of(data)
            income = await unit_of_work.incomes.add_income(farmer_id, data, amount, actor.id)
            created = IncomeRead.model_validate(income)
            await unit_of_work.audit.record_creation(actor, INCOME_ENTITY, created.id)
        logger.info("Income %s created by %s", created.id, actor.id)
        return created

    async def list_incomes(
        self, actor: Actor, farmer_id: UUID, page: PageRequest
    ) -> Page[IncomeRead]:
        """List the incomes of a farmer the actor may see."""
        require_page_within_limit(page, self._max_page_size)
        async with self._unit_of_work_factory() as unit_of_work:
            await self._guard.load_for_view(unit_of_work, actor, farmer_id)
            incomes, total = await unit_of_work.incomes.list_for_farmer(
                farmer_id, page.limit, page.offset
            )
            items = [IncomeRead.model_validate(income) for income in incomes]
        return Page[IncomeRead](items=items, total=total, limit=page.limit, offset=page.offset)

    async def void_income(self, actor: Actor, income_id: UUID, request: VoidRequest) -> None:
        """Void an income; reports then recalculate without it."""
        async with self._unit_of_work_factory() as unit_of_work:
            await self._loader.income_for_edit(unit_of_work, actor, income_id)
            await unit_of_work.incomes.void(income_id, request.reason)
        logger.info("Income %s voided by %s", income_id, actor.id)

    @staticmethod
    def _amount_of(data: IncomeCreate) -> Decimal:
        if data.type == IncomeType.SALE:
            return to_money(data.quantity * data.price)
        return data.amount

    @staticmethod
    async def _with_crop(
        unit_of_work: UnitOfWork, farmer_id: UUID, data: IncomeCreate
    ) -> IncomeCreate:
        if data.cycle_id is not None:
            cycle = await unit_of_work.cycles.find_by_id(data.cycle_id)
            field = cycle and await unit_of_work.fields.find_by_id(cycle.field_id)
            if field is None or field.farmer_id != farmer_id:
                raise NotFoundError("Crop cycle not found")
            if data.crop_id not in (None, cycle.crop_id):
                raise ValidationAppError("The crop does not match the crop cycle")
            return data.model_copy(update={"crop_id": cycle.crop_id})
        if data.crop_id is not None and await unit_of_work.crops.find_by_id(data.crop_id) is None:
            raise NotFoundError("Crop not found")
        return data
