"""Base ORM classes and columns shared by every table (ACC-4)."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Integer, MetaData, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.core.constants import SCHEMA_NAME

VOID_REASON_LENGTH = 255


class Base(DeclarativeBase):
    """Declarative base placing every table in the core schema."""

    metadata = MetaData(schema=SCHEMA_NAME)


class RecordMixin:
    """Columns every table carries: identity, creator, timestamps and voiding."""

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    voided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    void_reason: Mapped[str | None] = mapped_column(String(VOID_REASON_LENGTH), nullable=True)


class LoginGuardMixin:
    """Columns used to lock an account after repeated failed logins."""

    failed_login_count: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0", nullable=False
    )
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
