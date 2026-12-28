"""Balance sheet routes."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter
from khetsetu_shared.contracts.common import Season
from khetsetu_shared.contracts.report import BalanceReport, GeneralCostSetting

from app.api.dependencies import ActorDep, AdminDep, ContainerDep, StaffDep

router = APIRouter(tags=["balance sheet"])


@router.get(
    "/farmers/{farmer_id}/balance-sheet",
    response_model=BalanceReport,
    summary="Profit and loss of a farmer",
)
async def balance_sheet(
    farmer_id: UUID,
    actor: ActorDep,
    container: ContainerDep,
    season: Season | None = None,
    year: int | None = None,
) -> BalanceReport:
    """Report cost, income and profit by crop, field, season and overall."""
    return await container.reports.balance_sheet(actor, farmer_id, season, year)


@router.get(
    "/settings/general-cost", response_model=GeneralCostSetting, summary="How general costs show"
)
async def get_general_cost(actor: StaffDep, container: ContainerDep) -> GeneralCostSetting:
    """Return how costs that belong to no field are shown."""
    return await container.reports.get_general_cost(actor)


@router.put(
    "/settings/general-cost",
    response_model=GeneralCostSetting,
    summary="Change how general costs show",
)
async def set_general_cost(
    setting: GeneralCostSetting, actor: AdminDep, container: ContainerDep
) -> GeneralCostSetting:
    """Change how costs that belong to no field are shown."""
    return await container.reports.set_general_cost(actor, setting)
