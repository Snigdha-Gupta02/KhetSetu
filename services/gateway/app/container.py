"""Holds the gateway services for the application."""

from __future__ import annotations

from dataclasses import dataclass

import httpx

from app.clients.agent_client import AgentClient
from app.clients.auth_client import AuthClient
from app.clients.core_http import CoreHttp
from app.clients.farmer_client import FarmerClient
from app.core.config import GatewaySettings
from app.core.token_codec import TokenCodec
from app.services.auth_service import AuthService


@dataclass(frozen=True)
class GatewayContainer:
    """The services and helpers the routes use."""

    token_codec: TokenCodec
    auth: AuthService
    agents: AgentClient
    farmers: FarmerClient


def build_container(settings: GatewaySettings, http_client: httpx.AsyncClient) -> GatewayContainer:
    """Wire the real services from settings and an HTTP client for the core service."""
    core_http = CoreHttp(http_client, settings.internal_api_key.get_secret_value())
    token_codec = TokenCodec(settings.jwt_secret.get_secret_value(), settings.token_ttl_seconds)
    return GatewayContainer(
        token_codec=token_codec,
        auth=AuthService(AuthClient(core_http), token_codec),
        agents=AgentClient(core_http),
        farmers=FarmerClient(core_http),
    )
