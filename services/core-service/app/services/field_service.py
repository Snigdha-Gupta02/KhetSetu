"""Business rules for fields (ENT-3, ENT-9, ENT-11)."""

from __future__ import annotations

import logging
from collections.abc import Callable
from uuid import UUID

from khetsetu_shared.contracts.common import Actor, Page, PageRequest
from khetsetu_shared.contracts.farm import FieldCreate, FieldRead, VoidRequest
from khetsetu_shared.errors import ConflictError

from app.repositories.ports import FarmerRecord
from app.repositories.unit_of_work import UnitOfWork
from app.services.access import require_confirmation, require_page_within_limit
from app.services.farm_record_loader import FarmRecordLoader
from app.services.farmer_access import FarmerAccessGuard

logger = logging.getLogger(__name__)

FIELD_ENTITY = "field"


class FieldService:
    """Creates, lists and voids fields."""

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

    async def create_field(self, actor: Actor, farmer_id: UUID, data: FieldCreate) -> FieldRead:
        """Record a field for an assigned farmer.

        Raises:
            ConflictError: If the farmer already has a field with this name.
            ConfirmationRequiredError: If the field areas would exceed the farmer's land
                and the warning has not been acknowledged.

        """
        async with self._unit_of_work_factory() as unit_of_work:
            farmer = await self._guard.load_for_edit(unit_of_work, actor, farmer_id)
            if await unit_of_work.fields.find_by_name(farmer_id, data.name) is not None:
                raise ConflictError("This farmer already has a field with this name")
            await self._warn_if_over_total_land(unit_of_work, farmer, data)
            field = await unit_of_work.fields.add_field(farmer_id, data, actor.id)
            created = FieldRead.model_validate(field)
            await unit_of_work.audit.record_creation(actor, FIELD_ENTITY, created.id)
        logger.info("Field %s created by %s", created.id, actor.id)
        return created

    async def list_fields(
        self, actor: Actor, farmer_id: UUID, page: PageRequest
    ) -> Page[FieldRead]:
        """List the fields of a farmer the actor may see."""
        require_page_within_limit(page, self._max_page_size)
        async with self._unit_of_work_factory() as unit_of_work:
            await self._guard.load_for_view(unit_of_work, actor, farmer_id)
            fields, total = await unit_of_work.fields.list_for_farmer(
                farmer_id, page.limit, page.offset
            )
            items = [FieldRead.model_validate(field) for field in fields]
        return Page[FieldRead](items=items, total=total, limit=page.limit, offset=page.offset)

    async def void_field(self, actor: Actor, field_id: UUID, request: VoidRequest) -> None:
        """Void a field that has no active crop cycles or expenses."""
        async with self._unit_of_work_factory() as unit_of_work:
            await self._loader.field_for_edit(unit_of_work, actor, field_id)
            has_cycles = await unit_of_work.cycles.count_active_for_field(field_id) > 0
            has_expenses = await unit_of_work.expenses.count_active_for_field(field_id) > 0
            if has_cycles or has_expenses:
                raise ConflictError("Void the field's crop cycles and expenses first")
            await unit_of_work.fields.void(field_id, request.reason)
        logger.info("Field %s voided by %s", field_id, actor.id)

    @staticmethod
    async def _warn_if_over_total_land(
        unit_of_work: UnitOfWork, farmer: FarmerRecord, data: FieldCreate
    ) -> None:
        recorded = await unit_of_work.fields.total_area(farmer.id)
        combined = recorded + data.area_acres
        if combined > farmer.total_land_acres:
            warning = (
                f"Field areas add up to {combined} acres, more than the farmer's "
                f"total land of {farmer.total_land_acres} acres"
            )
            require_confirmation([warning], data.acknowledge_warnings)
