"""The setting that decides how general costs are shown (BAL-5)."""

from __future__ import annotations

import logging
from collections.abc import Callable

from khetsetu_shared.contracts.common import Actor, GeneralCostMode, Role
from khetsetu_shared.contracts.report import GeneralCostSetting

from app.repositories.unit_of_work import UnitOfWork
from app.services.access import require_role

logger = logging.getLogger(__name__)

GENERAL_COST_KEY = "general_cost_mode"


class SettingService:
    """Reads and changes application settings."""

    def __init__(self, unit_of_work_factory: Callable[[], UnitOfWork]) -> None:
        """Receive collaborators; none is created here."""
        self._unit_of_work_factory = unit_of_work_factory

    async def get_general_cost(self, actor: Actor) -> GeneralCostSetting:
        """Return how general costs are shown."""
        require_role(actor, Role.ADMIN, Role.AGENT)
        async with self._unit_of_work_factory() as unit_of_work:
            value = await unit_of_work.settings.get(GENERAL_COST_KEY)
        return GeneralCostSetting(mode=GeneralCostMode(value or GeneralCostMode.GENERAL))

    async def set_general_cost(
        self, actor: Actor, setting: GeneralCostSetting
    ) -> GeneralCostSetting:
        """Change how general costs are shown."""
        require_role(actor, Role.ADMIN)
        async with self._unit_of_work_factory() as unit_of_work:
            await unit_of_work.settings.set(GENERAL_COST_KEY, setting.mode.value, actor.id)
        logger.info("General cost mode set to %s by %s", setting.mode, actor.id)
        return setting
