"""Internal routes for expenses."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, status
from khetsetu_shared.contracts.common import Page
from khetsetu_shared.contracts.farm import ExpenseCreate, ExpenseRead, VoidRequest

from app.api.dependencies import ActorDep, ContainerDep, PageDep

router = APIRouter(tags=["expenses"])


@router.post(
    "/farmers/{farmer_id}/expenses",
    response_model=ExpenseRead,
    status_code=status.HTTP_201_CREATED,
    summary="Record an expense",
)
async def create_expense(
    farmer_id: UUID, data: ExpenseCreate, actor: ActorDep, container: ContainerDep
) -> ExpenseRead:
    """Record an expense line for an assigned farmer."""
    return await container.expenses.create_expense(actor, farmer_id, data)


@router.get(
    "/farmers/{farmer_id}/expenses",
    response_model=Page[ExpenseRead],
    summary="List a farmer's expenses",
)
async def list_expenses(
    farmer_id: UUID, actor: ActorDep, page: PageDep, container: ContainerDep
) -> Page[ExpenseRead]:
    """List the expenses of a farmer the caller may see."""
    return await container.expenses.list_expenses(actor, farmer_id, page)


@router.post(
    "/expenses/{expense_id}/void", status_code=status.HTTP_204_NO_CONTENT, summary="Void an expense"
)
async def void_expense(
    expense_id: UUID, request: VoidRequest, actor: ActorDep, container: ContainerDep
) -> None:
    """Void an expense with a reason."""
    await container.expenses.void_expense(actor, expense_id, request)
