"""Names the orchestrator's services and storage agree on."""

from __future__ import annotations

from enum import StrEnum


class ThreadStatus(StrEnum):
    """Where a conversation stands."""

    ASKING = "ASKING"
    AWAITING_CONFIRMATION = "AWAITING_CONFIRMATION"
    CONFIRMING = "CONFIRMING"
    CLOSED = "CLOSED"
    FAILED = "FAILED"


class Intent(StrEnum):
    """What a message is about."""

    RECORD_DATA = "RECORD_DATA"
    FARM_QUESTION = "FARM_QUESTION"
    INCOME_OR_PROFIT = "INCOME_OR_PROFIT"
    ADD_SCHEME = "ADD_SCHEME"
    OTHER = "OTHER"


class AgentName(StrEnum):
    """The AI agents the supervisor can hand a message to."""

    SUPERVISOR = "SUPERVISOR"
    DATA_ENTRY = "DATA_ENTRY"
    CHATBOT = "CHATBOT"
    BALANCE_SHEET = "BALANCE_SHEET"
    SCHEME = "SCHEME"


class EntryKind(StrEnum):
    """What a data entry message records."""

    EXPENSE = "EXPENSE"
    FIELD = "FIELD"
    CROP_CYCLE = "CROP_CYCLE"
