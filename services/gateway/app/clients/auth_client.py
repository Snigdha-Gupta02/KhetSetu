"""Login checks against the core service."""

from __future__ import annotations

from khetsetu_shared.contracts.auth import FarmerLoginRequest, StaffLoginRequest
from khetsetu_shared.contracts.common import Actor
from khetsetu_shared.service_http import ServiceHttp


class AuthClient:
    """Asks the core service to verify credentials."""

    def __init__(self, core_http: ServiceHttp) -> None:
        """Use the shared transport."""
        self._core_http = core_http

    async def verify_staff(self, request: StaffLoginRequest) -> Actor:
        """Check an admin or agent login."""
        return Actor.model_validate(await self._core_http.send("POST", "/auth/staff", body=request))

    async def verify_farmer(self, request: FarmerLoginRequest) -> Actor:
        """Check a farmer login."""
        payload = await self._core_http.send("POST", "/auth/farmer", body=request)
        return Actor.model_validate(payload)
