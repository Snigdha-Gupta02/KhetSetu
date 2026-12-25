"""Database access for agent logs."""

from __future__ import annotations

from uuid import UUID

from khetsetu_shared.contracts.common import Actor, Source
from khetsetu_shared.request_context import get_request_id
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.thread import AgentCall
from app.models.chat_models import AgentLogRow


class LogRepository:
    """Appends to the agent_logs table."""

    def __init__(self, session: AsyncSession) -> None:
        """Use the session of the current unit of work."""
        self._session = session

    async def add_calls(self, thread_id: UUID, actor: Actor, calls: list[AgentCall]) -> None:
        """Write one log row per agent call."""
        request_id = get_request_id()
        self._session.add_all(
            AgentLogRow(
                thread_id=thread_id,
                actor_id=actor.id,
                source=Source.CHAT,
                request_id=request_id,
                **call.model_dump(),
            )
            for call in calls
        )
