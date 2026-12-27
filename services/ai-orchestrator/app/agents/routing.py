"""Which agent a message goes to, and which roles may reach it (SUP-1, SUP-2)."""

from __future__ import annotations

from khetsetu_shared.contracts.common import Role

from app.domain.enums import AgentName, Intent

INTENT_AGENT: dict[Intent, AgentName | None] = {
    Intent.RECORD_DATA: AgentName.DATA_ENTRY,
    Intent.FARM_QUESTION: AgentName.CHATBOT,
    Intent.INCOME_OR_PROFIT: AgentName.BALANCE_SHEET,
    Intent.ADD_SCHEME: AgentName.SCHEME,
    Intent.OTHER: None,
}

ROLE_AGENTS: dict[Role, frozenset[AgentName]] = {
    Role.FARMER: frozenset({AgentName.CHATBOT}),
    Role.AGENT: frozenset(
        {AgentName.DATA_ENTRY, AgentName.BALANCE_SHEET, AgentName.SCHEME, AgentName.CHATBOT}
    ),
    Role.ADMIN: frozenset(
        {AgentName.DATA_ENTRY, AgentName.BALANCE_SHEET, AgentName.SCHEME, AgentName.CHATBOT}
    ),
}

DATA_ENTRY_NODE = "extract"
BALANCE_NODE = "balance"
CHATBOT_NODE = "chatbot"

AGENT_NODES: dict[AgentName, str] = {
    AgentName.DATA_ENTRY: DATA_ENTRY_NODE,
    AgentName.BALANCE_SHEET: BALANCE_NODE,
    AgentName.CHATBOT: CHATBOT_NODE,
}
