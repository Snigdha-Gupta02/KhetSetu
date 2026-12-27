"""Sends each farmer the plan for a field before a season starts (RMD-2 to RMD-5, RMD-7)."""

from __future__ import annotations

import datetime as dt
import logging
from collections.abc import Callable
from uuid import UUID

from khetsetu_shared.contracts.common import NotificationType, Season

from app.domain.season_plan import CropInfo, FieldInfo, PastCycle, build_plan
from app.notifications.pending import PendingNotice
from app.notifications.templates import NotificationTemplates, ReminderNotice
from app.repositories.farm_ports import CycleRecord, FieldRecord
from app.repositories.master_ports import CropRecord, SeasonRecord
from app.repositories.ports import FarmerRecord
from app.repositories.unit_of_work import UnitOfWork
from app.services.notification_service import NotificationService

logger = logging.getLogger(__name__)

FARMER_PAGE_SIZE = 200


class SeasonReminderService:
    """Finds seasons that start soon and sends one reminder per field and stage."""

    def __init__(
        self,
        unit_of_work_factory: Callable[[], UnitOfWork],
        notifications: NotificationService,
        templates: NotificationTemplates,
        today: Callable[[], dt.date],
        days_before: int,
        second_days_before: int,
    ) -> None:
        """Receive collaborators; none is created here."""
        self._unit_of_work_factory = unit_of_work_factory
        self._notifications = notifications
        self._templates = templates
        self._today = today
        self._days_before = days_before
        self._second_days_before = second_days_before

    async def run(self) -> int:
        """Send every reminder that is due and not yet sent; return how many were sent.

        Running again the same day sends nothing more, because each reminder has a unique key.
        """
        today = self._today()
        pending: list[PendingNotice] = []
        async with self._unit_of_work_factory() as unit_of_work:
            seasons = await unit_of_work.seasons.starting_between(
                today, today + dt.timedelta(days=self._days_before)
            )
            if seasons:
                crops = await unit_of_work.crops.all_active()
                pending = await self._plan_all(unit_of_work, seasons, crops, today)
        sent = 0
        for notice in pending:
            sent += await self._notifications.send_notice(notice)
        logger.info("Season reminders: %s due, %s newly sent", len(pending), sent)
        return sent

    async def _plan_all(
        self,
        unit_of_work: UnitOfWork,
        seasons: list[SeasonRecord],
        crops: list[CropRecord],
        today: dt.date,
    ) -> list[PendingNotice]:
        pending: list[PendingNotice] = []
        offset = 0
        while True:
            farmers, total = await unit_of_work.farmers.list_farmers(None, FARMER_PAGE_SIZE, offset)
            for farmer in farmers:
                pending.extend(await self._plan_farmer(unit_of_work, farmer, seasons, crops, today))
            offset += FARMER_PAGE_SIZE
            if offset >= total:
                return pending

    async def _plan_farmer(
        self,
        unit_of_work: UnitOfWork,
        farmer: FarmerRecord,
        seasons: list[SeasonRecord],
        crops: list[CropRecord],
        today: dt.date,
    ) -> list[PendingNotice]:
        fields = await unit_of_work.fields.all_for_farmer(farmer.id)
        cycles = await unit_of_work.cycles.all_for_farmer(farmer.id)
        info = [_crop_info(crop) for crop in crops]
        pending = []
        for field in fields:
            past = _past_cycles(field.id, cycles, crops)
            for season in seasons:
                pending.append(self._notice(farmer, field, season, info, past, today))
        return pending

    def _notice(
        self,
        farmer: FarmerRecord,
        field: FieldRecord,
        season: SeasonRecord,
        crops: list[CropInfo],
        past: list[PastCycle],
        today: dt.date,
    ) -> PendingNotice:
        days = (season.start_date - today).days
        is_second = days <= self._second_days_before
        plan = build_plan(
            FieldInfo(field.name, field.soil, field.irrigation), season.name, crops, past
        )
        notice = ReminderNotice(
            farmer.name,
            field.name,
            season.name.value,
            season.start_date.isoformat(),
            days,
            field.soil.value,
            field.irrigation.value,
            plan.last_crop,
            plan.crops,
            plan.tasks,
        )
        stage = "second" if is_second else "first"
        return PendingNotice(
            farmer.id,
            NotificationType.SEASON_REMINDER,
            farmer.language,
            self._templates.season_reminder(farmer.language, notice, is_second),
            f"season:{field.id}:{season.name.value}:{season.year}:{stage}",
        )


def _crop_info(crop: CropRecord) -> CropInfo:
    return CropInfo(
        crop.name,
        crop.family,
        frozenset(crop.suitable_seasons),
        frozenset(crop.suitable_soils),
        crop.water_need,
    )


def _past_cycles(
    field_id: UUID, cycles: list[CycleRecord], crops: list[CropRecord]
) -> list[PastCycle]:
    by_id = {crop.id: crop for crop in crops}
    return [
        PastCycle(by_id[c.crop_id].name, by_id[c.crop_id].family, Season(c.season), c.year)
        for c in cycles
        if c.field_id == field_id and c.crop_id in by_id
    ]
