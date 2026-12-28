"""Contracts for the balance sheet (BAL-2 to BAL-5, BAL-7)."""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel

from khetsetu_shared.contracts.common import GeneralCostMode, ProfitResult, Season


class ReportLine(BaseModel):
    """Cost, income and profit of one crop, field or season."""

    id: UUID | None
    label: str
    expense: Decimal
    income: Decimal
    profit: Decimal
    result: ProfitResult


class BalanceReport(BaseModel):
    """Everything the balance sheet shows for one farmer; every number comes from code."""

    farmer_id: UUID
    season: Season | None
    year: int | None
    general_cost_mode: GeneralCostMode
    total_expense: Decimal
    total_income: Decimal
    profit: Decimal
    result: ProfitResult
    by_crop: list[ReportLine]
    by_field: list[ReportLine]
    by_season: list[ReportLine]
    general_cost: Decimal
    unassigned_income: Decimal
    best_crop: ReportLine | None
    worst_crop: ReportLine | None


class GeneralCostSetting(BaseModel):
    """The setting that decides how general costs are shown."""

    mode: GeneralCostMode
