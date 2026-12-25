"""Field and crop cycle calls to the core service."""

from __future__ import annotations

from uuid import UUID

from khetsetu_shared.contracts.common import Actor, Page, PageRequest
from khetsetu_shared.contracts.farm import (
    CycleCreate,
    CycleRead,
    FieldCreate,
    FieldRead,
    VoidRequest,
)
from khetsetu_shared.service_http import ServiceHttp


class FieldClient:
    """Creates, lists and voids fields on behalf of an actor."""

    def __init__(self, core_http: ServiceHttp) -> None:
        """Use the shared transport."""
        self._core_http = core_http

    async def create_field(self, actor: Actor, farmer_id: UUID, data: FieldCreate) -> FieldRead:
        """Record a field."""
        path = f"/farmers/{farmer_id}/fields"
        return FieldRead.model_validate(
            await self._core_http.send("POST", path, actor=actor, body=data)
        )

    async def list_fields(
        self, actor: Actor, farmer_id: UUID, page: PageRequest
    ) -> Page[FieldRead]:
        """List a farmer's fields."""
        path = f"/farmers/{farmer_id}/fields"
        payload = await self._core_http.send("GET", path, actor=actor, params=page.model_dump())
        return Page[FieldRead].model_validate(payload)

    async def void_field(self, actor: Actor, field_id: UUID, request: VoidRequest) -> None:
        """Void a field."""
        await self._core_http.send("POST", f"/fields/{field_id}/void", actor=actor, body=request)


class CycleClient:
    """Creates, lists and voids crop cycles on behalf of an actor."""

    def __init__(self, core_http: ServiceHttp) -> None:
        """Use the shared transport."""
        self._core_http = core_http

    async def create_cycle(self, actor: Actor, field_id: UUID, data: CycleCreate) -> CycleRead:
        """Record a crop cycle."""
        path = f"/fields/{field_id}/cycles"
        return CycleRead.model_validate(
            await self._core_http.send("POST", path, actor=actor, body=data)
        )

    async def list_cycles(self, actor: Actor, field_id: UUID, page: PageRequest) -> Page[CycleRead]:
        """List a field's crop cycles."""
        path = f"/fields/{field_id}/cycles"
        payload = await self._core_http.send("GET", path, actor=actor, params=page.model_dump())
        return Page[CycleRead].model_validate(payload)

    async def void_cycle(self, actor: Actor, cycle_id: UUID, request: VoidRequest) -> None:
        """Void a crop cycle."""
        await self._core_http.send("POST", f"/cycles/{cycle_id}/void", actor=actor, body=request)
