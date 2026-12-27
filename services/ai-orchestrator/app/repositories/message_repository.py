"""Database access for the conversation history."""

from __future__ import annotations

from uuid import UUID

from khetsetu_shared.contracts.chat import ChatMessageRead, MessageRole
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chat_models import MessageRow


class MessageRepository:
    """Reads and writes the chat_messages table."""

    def __init__(self, session: AsyncSession) -> None:
        """Use the session of the current unit of work."""
        self._session = session

    async def add_exchange(
        self, actor_id: UUID, thread_id: UUID, question: str, answer: str, agent: str | None
    ) -> None:
        """Store what the person said and what the assistant answered."""
        self._session.add_all(
            [
                MessageRow(
                    actor_id=actor_id, thread_id=thread_id, role=MessageRole.USER, text=question
                ),
                MessageRow(
                    actor_id=actor_id,
                    thread_id=thread_id,
                    role=MessageRole.ASSISTANT,
                    agent=agent,
                    text=answer,
                ),
            ]
        )

    async def recent(self, actor_id: UUID, limit: int) -> list[ChatMessageRead]:
        """Return the person's latest messages, oldest first."""
        statement = (
            select(MessageRow)
            .where(MessageRow.actor_id == actor_id)
            .order_by(MessageRow.created_at.desc(), MessageRow.role)
            .limit(limit)
        )
        rows = (await self._session.scalars(statement)).all()
        return [ChatMessageRead.model_validate(row) for row in reversed(rows)]
