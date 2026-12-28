"""Contracts for the notification inbox (NTF-1, NTF-7)."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from khetsetu_shared.contracts.common import NotificationStatus, NotificationType


class NotificationRead(BaseModel):
    """A notification as the person sees it."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    type: NotificationType
    title: str
    body: str
    status: NotificationStatus
    created_at: datetime
    read_at: datetime | None


class UnreadCount(BaseModel):
    """How many notifications the person has not opened."""

    count: int
