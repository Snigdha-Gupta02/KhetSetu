"""Turns verified logins into access tokens."""

from __future__ import annotations

from khetsetu_shared.contracts.auth import FarmerLoginRequest, StaffLoginRequest, TokenResponse
from khetsetu_shared.contracts.common import Actor

from app.clients.auth_client import AuthClient
from app.core.token_codec import TokenCodec


class AuthService:
    """Logs people in through the core service and issues tokens."""

    def __init__(self, auth_client: AuthClient, token_codec: TokenCodec) -> None:
        """Receive collaborators; none is created here."""
        self._auth_client = auth_client
        self._token_codec = token_codec

    async def login_staff(self, request: StaffLoginRequest) -> TokenResponse:
        """Log in an admin or field agent."""
        return self._issue_token(await self._auth_client.verify_staff(request))

    async def login_farmer(self, request: FarmerLoginRequest) -> TokenResponse:
        """Log in a farmer."""
        return self._issue_token(await self._auth_client.verify_farmer(request))

    def _issue_token(self, actor: Actor) -> TokenResponse:
        return TokenResponse(
            access_token=self._token_codec.issue(actor),
            expires_in=self._token_codec.ttl_seconds,
            role=actor.role,
        )
