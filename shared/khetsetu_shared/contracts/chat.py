"""Chat messages between the screen, the gateway and the AI orchestrator."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from khetsetu_shared.contracts.common import Language

MAX_MESSAGE_LENGTH = 1000


class ChatOutcome(StrEnum):
    """What the reply asks of the person next."""

    REPLY = "REPLY"
    QUESTION = "QUESTION"
    CONFIRMATION = "CONFIRMATION"
    SAVED = "SAVED"
    DISCARDED = "DISCARDED"
    REFUSED = "REFUSED"


class ChatRequest(BaseModel):
    """One typed message, optionally continuing an earlier conversation."""

    message: str = Field(min_length=1, max_length=MAX_MESSAGE_LENGTH)
    thread_id: UUID | None = None
    language: Language = Language.EN


class ConfirmRequest(BaseModel):
    """The Yes or No answer to a summary."""

    thread_id: UUID
    confirmed: bool


class ChatResponse(BaseModel):
    """What the assistant says back."""

    thread_id: UUID
    outcome: ChatOutcome
    message: str


class MessageRole(StrEnum):
    """Who wrote a stored message."""

    USER = "USER"
    ASSISTANT = "ASSISTANT"


class ChatMessageRead(BaseModel):
    """One message of a person's conversation history (ADV-7)."""

    model_config = ConfigDict(from_attributes=True)

    role: MessageRole
    text: str
    created_at: datetime
