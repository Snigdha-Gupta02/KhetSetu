"""The balance sheet of a farmer (BAL-2 to BAL-5, BAL-7)."""

from __future__ import annotations

from collections.abc import Callable
from uuid import UUID

from khetsetu_shared.contracts.common import Actor, GeneralCostMode, Season
from khetsetu_shared.contracts.report import BalanceReport

from app.domain.profit import BalanceCalculator, CycleInfo, FieldInfo, MoneyEntry, Period
from app.repositories.unit_of_work import UnitOfWork
from app.services.farmer_access import FarmerAccessGuard
from app.services.setting_service import GENERAL_COST_KEY


class ReportService:
    """Loads a farmer's records and hands them to the calculator."""

    def __init__(
        self, unit_of_work_factory: Callable[[], UnitOfWork], guard: FarmerAccessGuard
    ) -> None:
        """Receive collaborators; none is created here."""
        self._unit_of_work_factory = unit_of_work_factory
        self._guard = guard

    async def balance_sheet(
        self, actor: Actor, farmer_id: UUID, season: Season | None, year: int | None
    ) -> BalanceReport:
        """Work out cost, income and profit for a farmer the actor may see."""
        async with self._unit_of_work_factory() as unit_of_work:
            await self._guard.load_for_view(unit_of_work, actor, farmer_id)
            fields = await unit_of_work.fields.all_for_farmer(farmer_id)
            cycles = await unit_of_work.cycles.all_for_farmer(farmer_id)
            expenses = await unit_of_work.expenses.all_for_farmer(farmer_id)
            incomes = await unit_of_work.incomes.all_for_farmer(farmer_id)
            stored_mode = await unit_of_work.settings.get(GENERAL_COST_KEY)
            crop_ids = {cycle.crop_id for cycle in cycles} | {
                income.crop_id for income in incomes if income.crop_id
            }
            names = await unit_of_work.crops.names_by_id(crop_ids)
        calculator = BalanceCalculator(
            [FieldInfo(field.id, field.name, field.area_acres) for field in fields],
            [
                CycleInfo(c.id, c.field_id, c.crop_id, c.season, c.year, c.area_acres)
                for c in cycles
            ],
            names,
            GeneralCostMode(stored_mode) if stored_mode else GeneralCostMode.GENERAL,
        )
        return calculator.build(
            farmer_id,
            [MoneyEntry(e.amount, e.cycle_id, e.field_id) for e in expenses],
            [MoneyEntry(i.amount, i.cycle_id, None, i.crop_id) for i in incomes],
            Period(season, year),
        )
