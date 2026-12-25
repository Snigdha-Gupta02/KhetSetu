"""Expense calls to the core service."""

from __future__ import annotations

from uuid import UUID

from khetsetu_shared.contracts.common import Actor, Page, PageRequest
from khetsetu_shared.contracts.farm import ExpenseCreate, ExpenseRead, VoidRequest
from khetsetu_shared.service_http import ServiceHttp


class ExpenseClient:
    """Creates, lists and voids expenses on behalf of an actor."""

    def __init__(self, core_http: ServiceHttp) -> None:
        """Use the shared transport."""
        self._core_http = core_http

    async def create_expense(
        self, actor: Actor, farmer_id: UUID, data: ExpenseCreate
    ) -> ExpenseRead:
        """Record an expense."""
        path = f"/farmers/{farmer_id}/expenses"
        return ExpenseRead.model_validate(
            await self._core_http.send("POST", path, actor=actor, body=data)
        )

    async def list_expenses(
        self, actor: Actor, farmer_id: UUID, page: PageRequest
    ) -> Page[ExpenseRead]:
        """List a farmer's expenses."""
        path = f"/farmers/{farmer_id}/expenses"
        payload = await self._core_http.send("GET", path, actor=actor, params=page.model_dump())
        return Page[ExpenseRead].model_validate(payload)

    async def void_expense(self, actor: Actor, expense_id: UUID, request: VoidRequest) -> None:
        """Void an expense."""
        path = f"/expenses/{expense_id}/void"
        await self._core_http.send("POST", path, actor=actor, body=request)
