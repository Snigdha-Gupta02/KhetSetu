"""Holds the gateway services for the application."""

from __future__ import annotations

from dataclasses import dataclass

import httpx
from khetsetu_shared.service_http import ServiceHttp

from app.clients.agent_client import AgentClient
from app.clients.ai_client import AiClient
from app.clients.auth_client import AuthClient
from app.clients.expense_client import ExpenseClient
from app.clients.farmer_client import FarmerClient
from app.clients.field_client import CycleClient, FieldClient
from app.clients.income_client import IncomeClient
from app.clients.master_client import CropClient, SeasonClient
from app.clients.report_client import ReportClient
from app.clients.scheme_client import NotificationClient, SchemeClient
from app.core.concurrency_limiter import ConcurrencyLimiter
from app.core.config import GatewaySettings
from app.core.token_codec import TokenCodec
from app.services.auth_service import AuthService
from app.services.chat_service import ChatService
from app.services.scheme_proposal_service import SchemeProposalService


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
    incomes: IncomeClient
    reports: ReportClient
    chat: ChatService
    schemes: SchemeClient
    notifications: NotificationClient
    scheme_proposals: SchemeProposalService


def build_container(
    settings: GatewaySettings, core_client: httpx.AsyncClient, ai_client: httpx.AsyncClient
) -> GatewayContainer:
    """Wire the real services from settings and the HTTP clients of the other services."""
    core_http = ServiceHttp(
        core_client, settings.internal_api_key.get_secret_value(), "Core service"
    )
    ai_http = ServiceHttp(
        ai_client, settings.internal_api_key.get_secret_value(), "AI orchestrator"
    )
    limiter = ConcurrencyLimiter(
        settings.max_concurrent_llm_calls, settings.llm_capacity_wait_seconds
    )
    ai = AiClient(ai_http)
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
        incomes=IncomeClient(core_http),
        reports=ReportClient(core_http),
        chat=ChatService(ai, limiter),
        schemes=SchemeClient(core_http),
        notifications=NotificationClient(core_http),
        scheme_proposals=SchemeProposalService(ai, limiter),
    )
