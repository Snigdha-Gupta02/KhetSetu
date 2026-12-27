"""Profit and loss by crop, field, season and overall, worked out by code (BAL-2 to BAL-5)."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

from khetsetu_shared.contracts.common import GeneralCostMode, ProfitResult, Season
from khetsetu_shared.contracts.report import BalanceReport, ReportLine

from app.domain.money import split_amount

ZERO = Decimal("0.00")


@dataclass(frozen=True)
class FieldInfo:
    """A field as the calculator needs it."""

    id: UUID
    name: str
    area_acres: Decimal


@dataclass(frozen=True)
class CycleInfo:
    """A crop cycle as the calculator needs it."""

    id: UUID
    field_id: UUID
    crop_id: UUID
    season: Season
    year: int
    area_acres: Decimal


@dataclass(frozen=True)
class MoneyEntry:
    """An expense or an income, with whatever it is tied to."""

    amount: Decimal
    cycle_id: UUID | None = None
    field_id: UUID | None = None
    crop_id: UUID | None = None


@dataclass(frozen=True)
class Share:
    """The part of an entry that falls on one cycle and field."""

    amount: Decimal
    cycle_id: UUID | None
    field_id: UUID | None
    crop_id: UUID | None


@dataclass(frozen=True)
class Period:
    """The season and year a report is limited to; empty means all time."""

    season: Season | None = None
    year: int | None = None


ALL_TIME = Period()

LineKey = Callable[["Share"], list[tuple[UUID | None, str]]]


def result_of(profit: Decimal) -> ProfitResult:
    """Say whether an amount is a profit, a loss or neither."""
    if profit > 0:
        return ProfitResult.PROFIT
    return ProfitResult.LOSS if profit < 0 else ProfitResult.BREAK_EVEN


class BalanceCalculator:
    """Builds a balance sheet from a farmer's fields, cycles, expenses and incomes."""

    def __init__(
        self,
        fields: Iterable[FieldInfo],
        cycles: Iterable[CycleInfo],
        names: dict[UUID, str],
        mode: GeneralCostMode,
    ) -> None:
        """Keep the farmer's land and the names of the crops."""
        self._fields = {field.id: field for field in fields}
        self._cycles = {cycle.id: cycle for cycle in cycles}
        self._cycles_by_field: dict[UUID, list[CycleInfo]] = defaultdict(list)
        for cycle in self._cycles.values():
            self._cycles_by_field[cycle.field_id].append(cycle)
        self._names = names
        self._mode = mode

    def build(
        self,
        farmer_id: UUID,
        expenses: Iterable[MoneyEntry],
        incomes: Iterable[MoneyEntry],
        period: Period = ALL_TIME,
    ) -> BalanceReport:
        """Work out the whole report, optionally for one season and year."""
        cost_shares = [share for entry in expenses for share in self._allocate_expense(entry)]
        income_shares = [self._income_share(entry) for entry in incomes]
        if period != ALL_TIME:
            keep = self._cycles_in(period)
            cost_shares = [share for share in cost_shares if share.cycle_id in keep]
            income_shares = [share for share in income_shares if share.cycle_id in keep]
        by_crop = self._lines(cost_shares, income_shares, self._crop_key)
        total_expense = sum((share.amount for share in cost_shares), ZERO)
        total_income = sum((share.amount for share in income_shares), ZERO)
        return BalanceReport(
            farmer_id=farmer_id,
            season=period.season,
            year=period.year,
            general_cost_mode=self._mode,
            total_expense=total_expense,
            total_income=total_income,
            profit=total_income - total_expense,
            result=result_of(total_income - total_expense),
            by_crop=by_crop,
            by_field=self._lines(cost_shares, income_shares, self._field_key),
            by_season=self._lines(cost_shares, income_shares, self._season_key),
            general_cost=sum((s.amount for s in cost_shares if s.cycle_id is None), ZERO),
            unassigned_income=sum(
                (s.amount for s in income_shares if s.crop_id is None and s.cycle_id is None),
                ZERO,
            ),
            best_crop=by_crop[0] if by_crop else None,
            worst_crop=by_crop[-1] if by_crop else None,
        )

    def _cycles_in(self, period: Period) -> set[UUID]:
        return {
            cycle.id
            for cycle in self._cycles.values()
            if period.season in (None, cycle.season) and period.year in (None, cycle.year)
        }

    def _allocate_expense(self, entry: MoneyEntry) -> list[Share]:
        if entry.cycle_id is not None:
            return [self._cycle_share(entry.amount, entry.cycle_id)]
        if entry.field_id is not None:
            return self._split_over_field(entry.amount, entry.field_id)
        if self._mode == GeneralCostMode.SPLIT_BY_AREA and self._fields:
            fields = list(self._fields.values())
            parts = split_amount(entry.amount, [field.area_acres for field in fields])
            return [
                share
                for field, part in zip(fields, parts, strict=True)
                for share in self._split_over_field(part, field.id)
            ]
        return [Share(entry.amount, None, None, None)]

    def _split_over_field(self, amount: Decimal, field_id: UUID) -> list[Share]:
        cycles = self._cycles_by_field.get(field_id, [])
        if not cycles:
            return [Share(amount, None, field_id, None)]
        parts = split_amount(amount, [cycle.area_acres for cycle in cycles])
        return [
            Share(part, cycle.id, field_id, cycle.crop_id)
            for cycle, part in zip(cycles, parts, strict=True)
        ]

    def _cycle_share(self, amount: Decimal, cycle_id: UUID) -> Share:
        cycle = self._cycles[cycle_id]
        return Share(amount, cycle.id, cycle.field_id, cycle.crop_id)

    def _income_share(self, entry: MoneyEntry) -> Share:
        if entry.cycle_id is not None:
            return self._cycle_share(entry.amount, entry.cycle_id)
        return Share(entry.amount, None, None, entry.crop_id)

    def _crop_key(self, share: Share) -> list[tuple[UUID | None, str]]:
        if share.crop_id is None:
            return []
        return [(share.crop_id, self._names.get(share.crop_id, ""))]

    def _field_key(self, share: Share) -> list[tuple[UUID | None, str]]:
        if share.field_id is None:
            return []
        return [(share.field_id, self._fields[share.field_id].name)]

    def _season_key(self, share: Share) -> list[tuple[UUID | None, str]]:
        if share.cycle_id is None:
            return []
        cycle = self._cycles[share.cycle_id]
        return [(None, f"{cycle.season.value} {cycle.year}")]

    @staticmethod
    def _totals(shares: list[Share], key_of: LineKey) -> dict:
        totals: dict = defaultdict(lambda: ZERO)
        for share in shares:
            for key in key_of(share):
                totals[key] += share.amount
        return totals

    @classmethod
    def _lines(cls, costs: list[Share], incomes: list[Share], key_of: LineKey) -> list[ReportLine]:
        expense = cls._totals(costs, key_of)
        income = cls._totals(incomes, key_of)
        lines = [
            ReportLine(
                id=key[0],
                label=key[1],
                expense=expense[key],
                income=income[key],
                profit=income[key] - expense[key],
                result=result_of(income[key] - expense[key]),
            )
            for key in expense.keys() | income.keys()
        ]
        return sorted(lines, key=lambda line: (-line.profit, line.label))
