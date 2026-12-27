"""What services may rely on from the notification and scheme data layer."""

from __future__ import annotations

import datetime as dt
from datetime import datetime
from typing import Protocol
from uuid import UUID

from khetsetu_shared.contracts.common import (
    Language,
    MatchResponse,
    NotificationStatus,
    NotificationType,
    SchemeStatus,
)
from khetsetu_shared.contracts.notification import ReminderRead
from khetsetu_shared.contracts.scheme import MatchRead, SchemeCreate, SchemeRules

from app.domain.eligibility import Verdict


class NotificationRecord(Protocol):
    """A stored notification."""

    id: UUID
    recipient_id: UUID
    type: NotificationType
    language: Language
    title: str
    body: str
    status: NotificationStatus
    created_at: datetime
    read_at: datetime | None


class SchemeRecord(Protocol):
    """A stored scheme."""

    id: UUID
    name: str
    status: SchemeStatus
    deadline: dt.date | None
    link: str | None


class NotificationStore(Protocol):
    """Storage of notifications."""

    async def add_if_new(
        self,
        recipient_id: UUID,
        type: NotificationType,
        language: Language,
        title: str,
        body: str,
        event_key: str,
    ) -> NotificationRecord | None:
        """Insert a notification; return None if the same event already reached the person."""
        ...

    async def list_for_recipient(
        self, recipient_id: UUID, limit: int, offset: int
    ) -> tuple[list[NotificationRecord], int]:
        """Return one page of the person's notifications, newest first, and the total."""
        ...

    async def list_reminders(
        self, agent_id: UUID | None, limit: int, offset: int
    ) -> tuple[list[ReminderRead], int]:
        """Return one page of season reminders, optionally of one agent's farmers, and the total."""
        ...

    async def count_unread(self, recipient_id: UUID) -> int:
        """Count the person's unread notifications."""
        ...

    async def mark_read(
        self, notification_id: UUID, recipient_id: UUID
    ) -> NotificationRecord | None:
        """Mark the person's notification as read and return it, or None if it is not theirs."""
        ...


class SchemeStore(Protocol):
    """Storage of schemes and their rules."""

    async def add_scheme(self, data: SchemeCreate, created_by: UUID) -> SchemeRecord:
        """Insert a draft scheme."""
        ...

    async def find_by_id(self, scheme_id: UUID) -> SchemeRecord | None:
        """Return the active scheme with this id."""
        ...

    async def list_schemes(
        self, status: SchemeStatus | None, limit: int, offset: int
    ) -> tuple[list[SchemeRecord], int]:
        """Return one page of schemes, optionally of one status, and the total."""
        ...

    async def list_open_approved(self, today: dt.date) -> list[SchemeRecord]:
        """Return approved schemes whose deadline has not passed."""
        ...

    async def set_status(self, scheme_id: UUID, status: SchemeStatus) -> None:
        """Change the status of a scheme."""
        ...

    async def save_rules(self, scheme_id: UUID, rules: SchemeRules) -> None:
        """Create or replace the rules of a scheme."""
        ...

    async def get_rules(self, scheme_id: UUID) -> SchemeRules | None:
        """Return the rules of a scheme, or None if none were saved."""
        ...


class MatchStore(Protocol):
    """Storage of scheme matches."""

    async def save_verdict(self, scheme_id: UUID, farmer_id: UUID, verdict: Verdict) -> None:
        """Create or update a match, keeping the farmer's response."""
        ...

    async def list_for_scheme(
        self, scheme_id: UUID, agent_id: UUID | None, limit: int, offset: int
    ) -> tuple[list[MatchRead], int]:
        """Return one page of matches, optionally of one agent's farmers, and the total."""
        ...

    async def set_response(self, scheme_id: UUID, farmer_id: UUID, response: MatchResponse) -> bool:
        """Store the response; return False if the farmer has no match for the scheme."""
        ...
