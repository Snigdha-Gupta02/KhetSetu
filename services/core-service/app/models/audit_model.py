"""ORM model of the append-only audit log (ACC-5)."""

from __future__ import annotations

import uuid
from datetime import datetime

from khetsetu_shared.contracts.common import Source
from khetsetu_shared.database import enum_column
from sqlalchemy import DateTime, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base

ACTION_LENGTH = 32


class AuditEntry(Base):
    """One write, with who did it and whether it came from chat or a form."""

    __tablename__ = "audit_log"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    actor_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    action: Mapped[str] = mapped_column(String(ACTION_LENGTH), nullable=False)
    entity: Mapped[str] = mapped_column(String(ACTION_LENGTH), nullable=False)
    entity_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    source: Mapped[Source] = mapped_column(enum_column(Source), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
