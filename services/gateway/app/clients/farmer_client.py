"""Farmer calls to the core service."""

from __future__ import annotations

from uuid import UUID

from khetsetu_shared.contracts.common import Actor, Page, PageRequest
from khetsetu_shared.contracts.people import FarmerAssign, FarmerCreate, FarmerRead
from khetsetu_shared.service_http import ServiceHttp


class FarmerClient:
    """Creates, lists, reads and assigns farmers on behalf of an actor."""

    def __init__(self, core_http: ServiceHttp) -> None:
        """Use the shared transport."""
        self._core_http = core_http

    async def create_farmer(self, actor: Actor, profile: FarmerCreate) -> FarmerRead:
        """Create a farmer."""
        payload = await self._core_http.send("POST", "/farmers", actor=actor, body=profile)
        return FarmerRead.model_validate(payload)

    async def list_farmers(self, actor: Actor, page: PageRequest) -> Page[FarmerRead]:
        """List farmers visible to the actor."""
        payload = await self._core_http.send(
            "GET", "/farmers", actor=actor, params=page.model_dump()
        )
        return Page[FarmerRead].model_validate(payload)

    async def get_farmer(self, actor: Actor, farmer_id: UUID) -> FarmerRead:
        """Fetch one farmer."""
        payload = await self._core_http.send("GET", f"/farmers/{farmer_id}", actor=actor)
        return FarmerRead.model_validate(payload)

    async def assign_agent(
        self, actor: Actor, farmer_id: UUID, assignment: FarmerAssign
    ) -> FarmerRead:
        """Assign or reassign a farmer."""
        payload = await self._core_http.send(
            "PUT", f"/farmers/{farmer_id}/agent", actor=actor, body=assignment
        )
        return FarmerRead.model_validate(payload)
