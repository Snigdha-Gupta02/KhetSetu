"""What services may rely on from the storage layer."""

from __future__ import annotations

from datetime import datetime
from types import TracebackType
from typing import Protocol
from uuid import UUID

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


class UnitOfWork(Protocol):
    """What services need from a transaction."""

    threads: ThreadStore
    logs: LogStore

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
