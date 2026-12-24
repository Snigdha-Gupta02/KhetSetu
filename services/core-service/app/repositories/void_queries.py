"""Marks a record as voided without deleting it (ACC-4, ENT-11)."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import func, update
from sqlalchemy.ext.asyncio import AsyncSession


class VoidQueries:
    """Voids rows of one table."""

    def __init__(self, session: AsyncSession, model: Any) -> None:
        """Use the session of the unit of work and the table's model."""
        self._session = session
        self._model = model

    async def void(self, record_id: UUID, reason: str) -> None:
        """Set the void time and reason on an active row."""
        statement = (
            update(self._model)
            .where(self._model.id == record_id, self._model.voided_at.is_(None))
            .values(voided_at=func.now(), void_reason=reason)
        )
        await self._session.execute(statement)
