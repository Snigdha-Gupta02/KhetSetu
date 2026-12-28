"""Income calls to the core service."""

from __future__ import annotations

from uuid import UUID

from khetsetu_shared.contracts.common import Actor, Page, PageRequest
from khetsetu_shared.contracts.farm import VoidRequest
from khetsetu_shared.contracts.income import IncomeCreate, IncomeRead
from khetsetu_shared.service_http import ServiceHttp


class IncomeClient:
    """Creates, lists and voids incomes on behalf of an actor."""

    def __init__(self, core_http: ServiceHttp) -> None:
        """Use the shared transport."""
        self._core_http = core_http

    async def create_income(self, actor: Actor, farmer_id: UUID, data: IncomeCreate) -> IncomeRead:
        """Record an income."""
        path = f"/farmers/{farmer_id}/incomes"
        return IncomeRead.model_validate(
            await self._core_http.send("POST", path, actor=actor, body=data)
        )

    async def list_incomes(
        self, actor: Actor, farmer_id: UUID, page: PageRequest
    ) -> Page[IncomeRead]:
        """List a farmer's incomes."""
        path = f"/farmers/{farmer_id}/incomes"
        payload = await self._core_http.send("GET", path, actor=actor, params=page.model_dump())
        return Page[IncomeRead].model_validate(payload)

    async def void_income(self, actor: Actor, income_id: UUID, request: VoidRequest) -> None:
        """Void an income."""
        path = f"/incomes/{income_id}/void"
        await self._core_http.send("POST", path, actor=actor, body=request)
