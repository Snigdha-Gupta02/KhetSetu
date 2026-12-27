"""What a farmer's chatbot may know about their own land (ADV-2)."""

from __future__ import annotations

from collections.abc import Callable
from uuid import UUID

from khetsetu_shared.contracts.advice import CropUse, FarmContext, FieldContext
from khetsetu_shared.contracts.common import Actor

from app.repositories.unit_of_work import UnitOfWork
from app.services.farmer_access import FarmerAccessGuard


class FarmContextService:
    """Collects fields, soil, irrigation and crops into one read-only view."""

    def __init__(
        self, unit_of_work_factory: Callable[[], UnitOfWork], guard: FarmerAccessGuard
    ) -> None:
        """Receive collaborators; none is created here."""
        self._unit_of_work_factory = unit_of_work_factory
        self._guard = guard

    async def get_context(self, actor: Actor, farmer_id: UUID) -> FarmContext:
        """Return the farmer's land and crops, if the actor may see this farmer."""
        async with self._unit_of_work_factory() as unit_of_work:
            farmer = await self._guard.load_for_view(unit_of_work, actor, farmer_id)
            fields = await unit_of_work.fields.all_for_farmer(farmer_id)
            cycles = await unit_of_work.cycles.all_for_farmer(farmer_id)
            names = await unit_of_work.crops.names_by_id({cycle.crop_id for cycle in cycles})
        return FarmContext(
            farmer_name=farmer.name,
            state=farmer.state,
            district=farmer.district,
            fields=[
                FieldContext(
                    name=field.name,
                    area_acres=field.area_acres,
                    soil=field.soil,
                    irrigation=field.irrigation,
                    cycles=[
                        CropUse(
                            crop=names.get(cycle.crop_id, ""),
                            season=cycle.season,
                            year=cycle.year,
                            status=cycle.status,
                        )
                        for cycle in cycles
                        if cycle.field_id == field.id
                    ],
                )
                for field in fields
            ],
        )
