"""What services may rely on from the storage layer."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from types import TracebackType
from typing import Protocol
from uuid import UUID

from khetsetu_shared.contracts.chat import ChatMessageRead
from khetsetu_shared.contracts.common import Actor

from app.domain.thread import AgentCall, ChatThread


class ThreadStore(Protocol):
    """Storage of conversations."""

    async def find(self, thread_id: UUID) -> ChatThread | None:
        """Return a conversation, or None."""
        ...

    async def save(self, thread: ChatThread) -> None:
        """Insert or update a conversation."""
        ...

    async def claim_for_confirmation(
        self, thread_id: UUID, actor_id: UUID, not_before: datetime
    ) -> ChatThread | None:
        """Move a waiting, unexpired draft of this person to CONFIRMING; None if there is none."""
        ...


class LogStore(Protocol):
    """Storage of agent logs."""

    async def add_calls(self, thread_id: UUID, actor: Actor, calls: list[AgentCall]) -> None:
        """Write one log row per agent call."""
        ...


@dataclass(frozen=True)
class Exchange:
    """A question and the answer it got."""

    actor_id: UUID
    thread_id: UUID
    question: str
    answer: str
    agent: str | None


class MessageStore(Protocol):
    """Storage of the conversation history."""

    async def add_exchange(self, exchange: Exchange) -> None:
        """Store what the person said and what the assistant answered."""
        ...

    async def recent(self, actor_id: UUID, limit: int) -> list[ChatMessageRead]:
        """Return the person's latest messages, oldest first."""
        ...


class UnitOfWork(Protocol):
    """What services need from a transaction."""

    threads: ThreadStore
    logs: LogStore
    messages: MessageStore

    async def __aenter__(self) -> UnitOfWork:
        """Begin the transaction."""
        ...

    async def __aexit__(
        self,
        error_type: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool | None:
        """Commit on success, roll back on error."""
        ...
