"""Builds the services of the AI orchestrator and wires them together."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta

import httpx
from khetsetu_shared.database import DatabaseManager
from khetsetu_shared.service_http import ServiceHttp

from app.agents.balance_sheet_agent import BalanceSheetAgent
from app.agents.chat_graph import build_chat_graph
from app.agents.chatbot_agent import ChatbotAgent
from app.agents.data_entry_agent import DataEntryAgent
from app.agents.entry_kinds import build_entry_handlers
from app.agents.scheme_rules_agent import SchemeRulesAgent
from app.agents.supervisor import Supervisor
from app.core.clock import Clock, now_in_india
from app.core.config import AiSettings
from app.llm.client import LlmClient
from app.llm.gemini_client import GeminiClient
from app.llm.voice import GeminiVoice, Voice
from app.prompts.library import PromptLibrary
from app.repositories.ports import UnitOfWork
from app.repositories.unit_of_work import DatabaseUnitOfWork
from app.services.chat_service import ChatService
from app.services.confirmation_service import ConfirmationService
from app.services.voice_service import VoiceChatService
from app.tools.core_tools import CoreTools


@dataclass(frozen=True)
class ServiceContainer:
    """Everything the routes need."""

    chat: ChatService
    confirmation: ConfirmationService
    scheme_rules: SchemeRulesAgent
    voice: VoiceChatService


def build_container(
    settings: AiSettings, database: DatabaseManager, http_client: httpx.AsyncClient
) -> ServiceContainer:
    """Create the services with their real collaborators."""
    llm = GeminiClient(
        settings.gemini_api_key.get_secret_value(),
        settings.gemini_model,
        settings.llm_timeout_seconds,
        settings.llm_retries,
    )
    core_http = ServiceHttp(
        http_client, settings.internal_api_key.get_secret_value(), "Core service"
    )
    voice = GeminiVoice(
        settings.gemini_api_key.get_secret_value(),
        settings.gemini_model,
        settings.gemini_tts_model,
        settings.llm_timeout_seconds,
    )
    adapters = Adapters(llm, CoreTools(core_http), lambda: DatabaseUnitOfWork(database), voice)
    return build_services(adapters, settings)


@dataclass(frozen=True)
class Adapters:
    """What the service talks to: the model, the core service and the database."""

    llm: LlmClient
    tools: CoreTools
    unit_of_work_factory: Callable[[], UnitOfWork]
    voice: Voice


def build_services(
    adapters: Adapters, settings: AiSettings, clock: Clock = now_in_india
) -> ServiceContainer:
    """Wire the agents and services around a model, tools and storage."""
    llm, tools = adapters.llm, adapters.tools
    unit_of_work_factory = adapters.unit_of_work_factory
    prompts = PromptLibrary()
    handlers = build_entry_handlers(tools)
    data_entry = DataEntryAgent(llm, handlers, prompts, lambda: clock().date())
    balance_sheet = BalanceSheetAgent(llm, tools, prompts)
    chatbot = ChatbotAgent(llm, tools, prompts, lambda: clock().date())
    graph = build_chat_graph(Supervisor(llm, prompts), data_entry, balance_sheet, chatbot)
    ttl = timedelta(minutes=settings.thread_ttl_minutes)
    chat = ChatService(unit_of_work_factory, graph, prompts, clock, ttl)
    return ServiceContainer(
        chat=chat,
        confirmation=ConfirmationService(unit_of_work_factory, handlers, prompts, clock, ttl),
        scheme_rules=SchemeRulesAgent(llm, tools, prompts),
        voice=VoiceChatService(chat, adapters.voice, adapters.voice),
    )
