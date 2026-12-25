"""Database access for conversations."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import ThreadStatus
from app.domain.thread import ChatThread
from app.models.chat_models import ThreadRow


class ThreadRepository:
    """Reads and writes the chat_threads table."""

    def __init__(self, session: AsyncSession) -> None:
        """Use the session of the current unit of work."""
        self._session = session

    async def find(self, thread_id: UUID) -> ChatThread | None:
        """Return a conversation, or None."""
        row = await self._session.get(ThreadRow, thread_id)
        return ChatThread.model_validate(row) if row else None

    async def save(self, thread: ChatThread) -> None:
        """Insert or update a conversation."""
        values = thread.model_dump(exclude={"updated_at"})
        await self._session.merge(ThreadRow(**values))

    async def claim_for_confirmation(
        self, thread_id: UUID, actor_id: UUID, not_before: datetime
    ) -> ChatThread | None:
        """Move a waiting, unexpired draft of this person to CONFIRMING; None if there is none."""
        statement = (
            update(ThreadRow)
            .where(
                ThreadRow.id == thread_id,
                ThreadRow.actor_id == actor_id,
                ThreadRow.status == ThreadStatus.AWAITING_CONFIRMATION,
                ThreadRow.updated_at >= not_before,
            )
            .values(status=ThreadStatus.CONFIRMING)
            .returning(ThreadRow)
        )
        row = (await self._session.execute(statement)).scalar_one_or_none()
        return ChatThread.model_validate(row) if row else None
