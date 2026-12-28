"""Conversation and agent log records as services see them."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from khetsetu_shared.contracts.common import Language
from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import AgentName, ThreadStatus


class ChatThread(BaseModel):
    """One conversation with the assistant."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    actor_id: UUID
    status: ThreadStatus
    language: Language
    agent: AgentName | None = None
    transcript: list[str] = Field(default_factory=list)
    draft: dict[str, Any] | None = None
    summary: str | None = None
    updated_at: datetime | None = None


class AgentCall(BaseModel):
    """One call to an AI agent: who, which tools, what came of it (SUP-5)."""

    agent: str
    tools: list[str] = Field(default_factory=list)
    result: str
