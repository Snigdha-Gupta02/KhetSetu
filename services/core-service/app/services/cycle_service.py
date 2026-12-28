"""Business rules for crop cycles (ENT-4, ENT-11)."""

from __future__ import annotations

import logging
from collections.abc import Callable
from uuid import UUID

from khetsetu_shared.contracts.common import Actor, Page, PageRequest
from khetsetu_shared.contracts.farm import CycleCreate, CycleRead, VoidRequest
from khetsetu_shared.errors import ConflictError, NotFoundError, ValidationAppError

from app.repositories.unit_of_work import UnitOfWork
from app.services.access import require_page_within_limit
from app.services.farm_record_loader import FarmRecordLoader

logger = logging.getLogger(__name__)

CYCLE_ENTITY = "crop_cycle"


class CycleService:
    """Creates, lists and voids crop cycles."""

    def __init__(
        self,
        unit_of_work_factory: Callable[[], UnitOfWork],
        loader: FarmRecordLoader,
        max_page_size: int,
    ) -> None:
        """Receive collaborators; none is created here."""
        self._unit_of_work_factory = unit_of_work_factory
        self._loader = loader
        self._max_page_size = max_page_size

    async def create_cycle(self, actor: Actor, field_id: UUID, data: CycleCreate) -> CycleRead:
        """Record a crop cycle on a field of an assigned farmer.

        Raises:
            NotFoundError: If the crop is not in the master list.
            ValidationAppError: If the cycle area is bigger than the field.

        """
        async with self._unit_of_work_factory() as unit_of_work:
            field = await self._loader.field_for_edit(unit_of_work, actor, field_id)
            if await unit_of_work.crops.find_by_id(data.crop_id) is None:
                raise NotFoundError("Crop not found")
            if data.area_acres > field.area_acres:
                raise ValidationAppError("Cycle area cannot be more than the field area")
            cycle = await unit_of_work.cycles.add_cycle(field_id, data, actor.id)
            created = CycleRead.model_validate(cycle)
            await unit_of_work.audit.record_creation(actor, CYCLE_ENTITY, created.id)
        logger.info("Crop cycle %s created by %s", created.id, actor.id)
        return created

    async def list_cycles(self, actor: Actor, field_id: UUID, page: PageRequest) -> Page[CycleRead]:
        """List the crop cycles of a field the actor may see."""
        require_page_within_limit(page, self._max_page_size)
        async with self._unit_of_work_factory() as unit_of_work:
            await self._loader.field_for_view(unit_of_work, actor, field_id)
            cycles, total = await unit_of_work.cycles.list_for_field(
                field_id, page.limit, page.offset
            )
            items = [CycleRead.model_validate(cycle) for cycle in cycles]
        return Page[CycleRead](items=items, total=total, limit=page.limit, offset=page.offset)

    async def void_cycle(self, actor: Actor, cycle_id: UUID, request: VoidRequest) -> None:
        """Void a crop cycle that has no active expenses or incomes."""
        async with self._unit_of_work_factory() as unit_of_work:
            await self._loader.cycle_for_edit(unit_of_work, actor, cycle_id)
            if await unit_of_work.expenses.count_active_for_cycle(cycle_id) > 0:
                raise ConflictError("Void the crop cycle's expenses first")
            if await unit_of_work.incomes.count_active_for_cycle(cycle_id) > 0:
                raise ConflictError("Void the crop cycle's incomes first")
            await unit_of_work.cycles.void(cycle_id, request.reason)
        logger.info("Crop cycle %s voided by %s", cycle_id, actor.id)
