"""Database access for the audit log."""

from __future__ import annotations

from uuid import UUID

from khetsetu_shared.contracts.common import Actor
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_model import AuditEntry

CREATE_ACTION = "CREATE"


class AuditRepository:
    """Appends to the audit log."""

    def __init__(self, session: AsyncSession) -> None:
        """Use the session of the current unit of work."""
        self._session = session

    async def record_creation(self, actor: Actor, entity: str, entity_id: UUID) -> None:
        """Log that the actor created a record, with the way they did it."""
        self._session.add(
            AuditEntry(
                actor_id=actor.id,
                action=CREATE_ACTION,
                entity=entity,
                entity_id=entity_id,
                source=actor.source,
            )
        )
