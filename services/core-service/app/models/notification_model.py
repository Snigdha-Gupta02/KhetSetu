"""ORM model of notifications."""

from __future__ import annotations

import datetime as dt
import uuid

from khetsetu_shared.contracts.common import Language, NotificationStatus, NotificationType
from khetsetu_shared.database import enum_column
from sqlalchemy import DateTime, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base

TITLE_LENGTH = 200
EVENT_KEY_LENGTH = 150


class Notification(Base):
    """A message for one farmer or field agent (NTF-1)."""

    __tablename__ = "notifications"
    __table_args__ = (UniqueConstraint("recipient_id", "event_key", name="uq_notification_event"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    recipient_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), index=True, nullable=False)
    type: Mapped[NotificationType] = mapped_column(enum_column(NotificationType), nullable=False)
    language: Mapped[Language] = mapped_column(enum_column(Language), nullable=False)
    title: Mapped[str] = mapped_column(String(TITLE_LENGTH), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    event_key: Mapped[str] = mapped_column(String(EVENT_KEY_LENGTH), nullable=False)
    status: Mapped[NotificationStatus] = mapped_column(
        enum_column(NotificationStatus), nullable=False, default=NotificationStatus.UNREAD
    )
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    read_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
