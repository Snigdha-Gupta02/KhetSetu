"""Internal routes for incomes."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, status
from khetsetu_shared.contracts.common import Page
from khetsetu_shared.contracts.farm import VoidRequest
from khetsetu_shared.contracts.income import IncomeCreate, IncomeRead

from app.api.dependencies import ActorDep, ContainerDep, PageDep

router = APIRouter(tags=["incomes"])


@router.post(
    "/farmers/{farmer_id}/incomes",
    response_model=IncomeRead,
    status_code=status.HTTP_201_CREATED,
    summary="Record an income",
)
async def create_income(
    farmer_id: UUID, data: IncomeCreate, actor: ActorDep, container: ContainerDep
) -> IncomeRead:
    """Record an income for an assigned farmer."""
    return await container.incomes.create_income(actor, farmer_id, data)


@router.get(
    "/farmers/{farmer_id}/incomes",
    response_model=Page[IncomeRead],
    summary="List a farmer's incomes",
)
async def list_incomes(
    farmer_id: UUID, actor: ActorDep, page: PageDep, container: ContainerDep
) -> Page[IncomeRead]:
    """List the incomes of a farmer the caller may see."""
    return await container.incomes.list_incomes(actor, farmer_id, page)


@router.post(
    "/incomes/{income_id}/void", status_code=status.HTTP_204_NO_CONTENT, summary="Void an income"
)
async def void_income(
    income_id: UUID, request: VoidRequest, actor: ActorDep, container: ContainerDep
) -> None:
    """Void an income with a reason."""
    await container.incomes.void_income(actor, income_id, request)
