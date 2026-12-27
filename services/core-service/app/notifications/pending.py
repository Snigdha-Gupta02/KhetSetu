"""A notification decided by a job and sent once its data is saved."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from khetsetu_shared.contracts.common import Language, NotificationType

from app.notifications.templates import Text


@dataclass(frozen=True)
class PendingNotice:
    """Who gets which text, and the key that stops it being sent twice."""

    recipient_id: UUID
    type: NotificationType
    language: Language
    text: Text
    event_key: str
