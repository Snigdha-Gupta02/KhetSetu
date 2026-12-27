"""Stores notifications once per event, delivers them, and serves the inbox (NTF-1 to NTF-7)."""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from uuid import UUID

from khetsetu_shared.contracts.common import (
    Actor,
    Language,
    NotificationType,
    Page,
    PageRequest,
    Role,
)
from khetsetu_shared.contracts.notification import NotificationRead, ReminderRead, UnreadCount
from khetsetu_shared.errors import NotFoundError

from app.notifications.channels import NotificationChannel
from app.notifications.pending import PendingNotice
from app.repositories.unit_of_work import UnitOfWork
from app.services.access import require_page_within_limit, require_role

logger = logging.getLogger(__name__)


class NotificationService:
    """Creates notifications and lets people read their own."""

    def __init__(
        self,
        unit_of_work_factory: Callable[[], UnitOfWork],
        channels: Sequence[NotificationChannel],
        max_page_size: int,
    ) -> None:
        """Receive collaborators; none is created here."""
        self._unit_of_work_factory = unit_of_work_factory
        self._channels = channels
        self._max_page_size = max_page_size

    async def send(
        self,
        recipient_id: UUID,
        type: NotificationType,
        language: Language,
        title: str,
        body: str,
        event_key: str,
    ) -> bool:
        """Store a notification and pass it to every channel; skip it if this event was sent."""
        async with self._unit_of_work_factory() as unit_of_work:
            stored = await unit_of_work.notifications.add_if_new(
                recipient_id, type, language, title, body, event_key
            )
            created = NotificationRead.model_validate(stored) if stored else None
        if created is None:
            return False
        await self._deliver(created)
        return True

    async def send_notice(self, notice: PendingNotice) -> bool:
        """Send a notification a job decided on; return False if it was already sent."""
        return await self.send(
            notice.recipient_id,
            notice.type,
            notice.language,
            notice.text.title,
            notice.text.body,
            notice.event_key,
        )

    async def list_notifications(self, actor: Actor, page: PageRequest) -> Page[NotificationRead]:
        """List the actor's own notifications, newest first."""
        require_page_within_limit(page, self._max_page_size)
        async with self._unit_of_work_factory() as unit_of_work:
            rows, total = await unit_of_work.notifications.list_for_recipient(
                actor.id, page.limit, page.offset
            )
            items = [NotificationRead.model_validate(row) for row in rows]
        return Page[NotificationRead](
            items=items, total=total, limit=page.limit, offset=page.offset
        )

    async def list_reminders(self, actor: Actor, page: PageRequest) -> Page[ReminderRead]:
        """List the season reminders sent to the actor's farmers; an admin sees all (RMD-6)."""
        require_role(actor, Role.ADMIN, Role.AGENT)
        require_page_within_limit(page, self._max_page_size)
        agent_id = actor.id if actor.role == Role.AGENT else None
        async with self._unit_of_work_factory() as unit_of_work:
            items, total = await unit_of_work.notifications.list_reminders(
                agent_id, page.limit, page.offset
            )
        return Page[ReminderRead](items=items, total=total, limit=page.limit, offset=page.offset)

    async def unread_count(self, actor: Actor) -> UnreadCount:
        """Count the actor's unread notifications."""
        async with self._unit_of_work_factory() as unit_of_work:
            return UnreadCount(count=await unit_of_work.notifications.count_unread(actor.id))

    async def open_notification(self, actor: Actor, notification_id: UUID) -> NotificationRead:
        """Mark one of the actor's notifications as read and return it (NTF-7).

        Raises:
            NotFoundError: If the notification does not belong to the actor.

        """
        async with self._unit_of_work_factory() as unit_of_work:
            row = await unit_of_work.notifications.mark_read(notification_id, actor.id)
            if row is None:
                raise NotFoundError("Notification not found")
            return NotificationRead.model_validate(row)

    async def _deliver(self, notification: NotificationRead) -> None:
        for channel in self._channels:
            try:
                await channel.deliver(notification)
            except Exception:
                logger.exception("A notification channel failed for %s", notification.id)
