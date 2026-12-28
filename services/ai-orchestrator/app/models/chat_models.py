"""ORM models of conversations and agent logs."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from khetsetu_shared.contracts.chat import MessageRole
from khetsetu_shared.contracts.common import Language, Source
from khetsetu_shared.database import enum_column
from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.enums import AgentName, ThreadStatus
from app.models.base import Base

ENUM_LENGTH = 24
RESULT_LENGTH = 255
AGENT_LENGTH = 32


class ThreadRow(Base):
    """A conversation, with the draft that waits for Yes or No."""

    __tablename__ = "chat_threads"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    actor_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    status: Mapped[ThreadStatus] = mapped_column(
        enum_column(ThreadStatus, ENUM_LENGTH), nullable=False
    )
    language: Mapped[Language] = mapped_column(enum_column(Language, ENUM_LENGTH), nullable=False)
    agent: Mapped[AgentName | None] = mapped_column(
        enum_column(AgentName, ENUM_LENGTH), nullable=True
    )
    transcript: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    draft: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class AgentLogRow(Base):
    """One agent call, kept for audit (SUP-5, ACC-5)."""

    __tablename__ = "agent_logs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    thread_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    actor_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    agent: Mapped[str] = mapped_column(String(AGENT_LENGTH), nullable=False)
    tools: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    result: Mapped[str] = mapped_column(String(RESULT_LENGTH), nullable=False)
    source: Mapped[Source] = mapped_column(enum_column(Source, ENUM_LENGTH), nullable=False)
    request_id: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class MessageRow(Base):
    """One message of a person's conversation history (ADV-7)."""

    __tablename__ = "chat_messages"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    actor_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), index=True, nullable=False)
    thread_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    role: Mapped[MessageRole] = mapped_column(enum_column(MessageRole, ENUM_LENGTH), nullable=False)
    agent: Mapped[str | None] = mapped_column(String(AGENT_LENGTH), nullable=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
