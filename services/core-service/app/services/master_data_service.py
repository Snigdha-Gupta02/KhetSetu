"""Business rules for the crop list and season calendar (RMD-1)."""

from __future__ import annotations

import logging
from collections.abc import Callable
from uuid import UUID

from khetsetu_shared.contracts.common import Actor, Page, PageRequest, Role
from khetsetu_shared.contracts.farm import VoidRequest
from khetsetu_shared.contracts.master import CropCreate, CropRead, SeasonCreate, SeasonRead
from khetsetu_shared.errors import ConflictError, NotFoundError

from app.repositories.unit_of_work import UnitOfWork
from app.services.access import require_page_within_limit, require_role

logger = logging.getLogger(__name__)


class CropService:
    """Maintains the crop list; admins write, agents read."""

    def __init__(self, unit_of_work_factory: Callable[[], UnitOfWork], max_page_size: int) -> None:
        """Receive collaborators; none is created here."""
        self._unit_of_work_factory = unit_of_work_factory
        self._max_page_size = max_page_size

    async def create_crop(self, actor: Actor, data: CropCreate) -> CropRead:
        """Add a crop; only an admin may do this."""
        require_role(actor, Role.ADMIN)
        async with self._unit_of_work_factory() as unit_of_work:
            if await unit_of_work.crops.find_by_name(data.name) is not None:
                raise ConflictError("A crop with this name already exists")
            created = CropRead.model_validate(await unit_of_work.crops.add_crop(data, actor.id))
        logger.info("Crop %s created by %s", created.id, actor.id)
        return created

    async def list_crops(self, actor: Actor, page: PageRequest) -> Page[CropRead]:
        """List crops for admins and field agents."""
        require_role(actor, Role.ADMIN, Role.AGENT)
        require_page_within_limit(page, self._max_page_size)
        async with self._unit_of_work_factory() as unit_of_work:
            crops, total = await unit_of_work.crops.list_crops(page.limit, page.offset)
            items = [CropRead.model_validate(crop) for crop in crops]
        return Page[CropRead](items=items, total=total, limit=page.limit, offset=page.offset)

    async def void_crop(self, actor: Actor, crop_id: UUID, request: VoidRequest) -> None:
        """Void a crop; only an admin may do this."""
        require_role(actor, Role.ADMIN)
        async with self._unit_of_work_factory() as unit_of_work:
            if await unit_of_work.crops.find_by_id(crop_id) is None:
                raise NotFoundError("Crop not found")
            await unit_of_work.crops.void(crop_id, request.reason)
        logger.info("Crop %s voided by %s", crop_id, actor.id)


class SeasonService:
    """Maintains the season calendar; admins write, agents read."""

    def __init__(self, unit_of_work_factory: Callable[[], UnitOfWork], max_page_size: int) -> None:
        """Receive collaborators; none is created here."""
        self._unit_of_work_factory = unit_of_work_factory
        self._max_page_size = max_page_size

    async def create_season(self, actor: Actor, data: SeasonCreate) -> SeasonRead:
        """Add a season for a year; only an admin may do this."""
        require_role(actor, Role.ADMIN)
        async with self._unit_of_work_factory() as unit_of_work:
            if await unit_of_work.seasons.find_by_name_and_year(data.name, data.year) is not None:
                raise ConflictError("This season is already in the calendar for that year")
            season = await unit_of_work.seasons.add_season(data, actor.id)
            created = SeasonRead.model_validate(season)
        logger.info("Season %s created by %s", created.id, actor.id)
        return created

    async def list_seasons(self, actor: Actor, page: PageRequest) -> Page[SeasonRead]:
        """List the season calendar for admins and field agents."""
        require_role(actor, Role.ADMIN, Role.AGENT)
        require_page_within_limit(page, self._max_page_size)
        async with self._unit_of_work_factory() as unit_of_work:
            seasons, total = await unit_of_work.seasons.list_seasons(page.limit, page.offset)
            items = [SeasonRead.model_validate(season) for season in seasons]
        return Page[SeasonRead](items=items, total=total, limit=page.limit, offset=page.offset)

    async def void_season(self, actor: Actor, season_id: UUID, request: VoidRequest) -> None:
        """Void a calendar entry; only an admin may do this."""
        require_role(actor, Role.ADMIN)
        async with self._unit_of_work_factory() as unit_of_work:
            if await unit_of_work.seasons.find_by_id(season_id) is None:
                raise NotFoundError("Season not found")
            await unit_of_work.seasons.void(season_id, request.reason)
        logger.info("Season %s voided by %s", season_id, actor.id)
