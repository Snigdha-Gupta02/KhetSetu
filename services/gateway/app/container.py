"""Holds the gateway services for the application."""

from __future__ import annotations

from dataclasses import dataclass

import httpx

from app.clients.agent_client import AgentClient
from app.clients.auth_client import AuthClient
from app.clients.core_http import CoreHttp
from app.clients.expense_client import ExpenseClient
from app.clients.farmer_client import FarmerClient
from app.clients.field_client import CycleClient, FieldClient
from app.clients.master_client import CropClient, SeasonClient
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
    fields: FieldClient
    cycles: CycleClient
    expenses: ExpenseClient
    crops: CropClient
    seasons: SeasonClient


def build_container(settings: GatewaySettings, http_client: httpx.AsyncClient) -> GatewayContainer:
    """Wire the real services from settings and an HTTP client for the core service."""
    core_http = CoreHttp(http_client, settings.internal_api_key.get_secret_value())
    token_codec = TokenCodec(settings.jwt_secret.get_secret_value(), settings.token_ttl_seconds)
    return GatewayContainer(
        token_codec=token_codec,
        auth=AuthService(AuthClient(core_http), token_codec),
        agents=AgentClient(core_http),
        farmers=FarmerClient(core_http),
        fields=FieldClient(core_http),
        cycles=CycleClient(core_http),
        expenses=ExpenseClient(core_http),
        crops=CropClient(core_http),
        seasons=SeasonClient(core_http),
    )
