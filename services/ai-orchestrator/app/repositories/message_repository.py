"""Database access for the conversation history."""

from __future__ import annotations

from uuid import UUID

from khetsetu_shared.contracts.chat import ChatMessageRead, MessageRole
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chat_models import MessageRow
from app.repositories.ports import Exchange


class MessageRepository:
    """Reads and writes the chat_messages table."""

    def __init__(self, session: AsyncSession) -> None:
        """Use the session of the current unit of work."""
        self._session = session

    async def add_exchange(self, exchange: Exchange) -> None:
        """Store what the person said and what the assistant answered."""
        self._session.add_all(
            [
                MessageRow(
                    actor_id=exchange.actor_id,
                    thread_id=exchange.thread_id,
                    role=MessageRole.USER,
                    text=exchange.question,
                ),
                MessageRow(
                    actor_id=exchange.actor_id,
                    thread_id=exchange.thread_id,
                    role=MessageRole.ASSISTANT,
                    agent=exchange.agent,
                    text=exchange.answer,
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
