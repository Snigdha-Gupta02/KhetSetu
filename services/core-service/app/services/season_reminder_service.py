"""Sends each farmer the plan for a field before a season starts (RMD-2 to RMD-5, RMD-7)."""

from __future__ import annotations

import datetime as dt
import logging
from collections.abc import Callable
from dataclasses import dataclass
from uuid import UUID

from khetsetu_shared.contracts.common import NotificationType, Season

from app.domain.season_plan import CropInfo, FieldInfo, PastCycle, SeasonPlan, build_plan
from app.notifications.pending import PendingNotice
from app.notifications.templates import NotificationTemplates, ReminderNotice
from app.repositories.farm_ports import CycleRecord, FieldRecord
from app.repositories.master_ports import CropRecord, SeasonRecord
from app.repositories.ports import FarmerRecord
from app.repositories.unit_of_work import UnitOfWork
from app.services.farmer_pages import farmer_pages
from app.services.notification_service import NotificationService

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ReminderSchedule:
    """How many days before a season the first and the second reminder are sent."""

    first_days: int
    second_days: int


@dataclass(frozen=True)
class _Due:
    season: SeasonRecord
    days: int


@dataclass(frozen=True)
class _Window:
    due: list[_Due]
    crops: list[CropRecord]
    crop_infos: list[CropInfo]


@dataclass(frozen=True)
class _Target:
    farmer: FarmerRecord
    field: FieldRecord
    info: FieldInfo


class SeasonReminderService:
    """Finds seasons that start soon and sends one reminder per field and stage."""

    def __init__(
        self,
        unit_of_work_factory: Callable[[], UnitOfWork],
        notifications: NotificationService,
        templates: NotificationTemplates,
        today: Callable[[], dt.date],
        schedule: ReminderSchedule,
    ) -> None:
        """Receive collaborators; none is created here."""
        self._unit_of_work_factory = unit_of_work_factory
        self._notifications = notifications
        self._templates = templates
        self._today = today
        self._schedule = schedule

    async def run(self) -> int:
        """Send every reminder that is due and not yet sent; return how many were sent.

        Running again the same day sends nothing more, because each reminder has a unique key.
        """
        pending = await self._collect()
        sent = 0
        for notice in pending:
            sent += await self._notifications.send(notice)
        logger.info("Season reminders: %s due, %s newly sent", len(pending), sent)
        return sent

    async def _collect(self) -> list[PendingNotice]:
        today = self._today()
        async with self._unit_of_work_factory() as unit_of_work:
            seasons = await unit_of_work.seasons.starting_between(
                today, today + dt.timedelta(days=self._schedule.first_days)
            )
            if not seasons:
                return []
            crops = await unit_of_work.crops.all_active()
            due = [_Due(season, (season.start_date - today).days) for season in seasons]
            window = _Window(due, crops, [_crop_info(crop) for crop in crops])
            return await self._plan_all(unit_of_work, window)

    async def _plan_all(self, unit_of_work: UnitOfWork, window: _Window) -> list[PendingNotice]:
        pending: list[PendingNotice] = []
        async for farmers in farmer_pages(unit_of_work):
            for farmer in farmers:
                pending.extend(await self._plan_farmer(unit_of_work, farmer, window))
        return pending

    async def _plan_farmer(
        self, unit_of_work: UnitOfWork, farmer: FarmerRecord, window: _Window
    ) -> list[PendingNotice]:
        fields = await unit_of_work.fields.all_for_farmer(farmer.id)
        cycles = await unit_of_work.cycles.all_for_farmer(farmer.id)
        pending = []
        for field in fields:
            past = _past_cycles(field.id, cycles, window.crops)
            target = _Target(
                farmer, field, FieldInfo(field.name, field.soil, field.irrigation, past)
            )
            pending.extend(self._notice(target, due, window) for due in window.due)
        return pending

    def _notice(self, target: _Target, due: _Due, window: _Window) -> PendingNotice:
        plan = build_plan(target.info, due.season.name, window.crop_infos)
        facts = _facts(target, due, plan)
        is_second = due.days <= self._schedule.second_days
        write = self._templates.second_reminder if is_second else self._templates.first_reminder
        stage = "second" if is_second else "first"
        season = due.season
        return PendingNotice(
            target.farmer.id,
            NotificationType.SEASON_REMINDER,
            target.farmer.language,
            write(target.farmer.language, facts),
            f"season:{target.field.id}:{season.name.value}:{season.year}:{stage}",
        )


def _facts(target: _Target, due: _Due, plan: SeasonPlan) -> ReminderNotice:
    return ReminderNotice(
        target.farmer.name,
        target.field.name,
        due.season.name.value,
        due.season.start_date.isoformat(),
        due.days,
        target.field.soil.value,
        target.field.irrigation.value,
        plan.last_crop,
        plan.crops,
        plan.tasks,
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
