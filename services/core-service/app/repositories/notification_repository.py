"""Database access for notifications."""

from __future__ import annotations

from uuid import UUID

from khetsetu_shared.contracts.common import Language, NotificationStatus, NotificationType
from khetsetu_shared.contracts.notification import ReminderRead
from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.farmer_model import Farmer
from app.models.notification_model import Notification


class NotificationRepository:
    """Reads and writes the notifications table."""

    def __init__(self, session: AsyncSession) -> None:
        """Use the session of the current unit of work."""
        self._session = session

    async def add_if_new(
        self,
        recipient_id: UUID,
        type: NotificationType,
        language: Language,
        title: str,
        body: str,
        event_key: str,
    ) -> Notification | None:
        """Insert a notification; return None if the same event already reached the person."""
        statement = (
            insert(Notification)
            .values(
                recipient_id=recipient_id,
                type=type,
                language=language,
                title=title,
                body=body,
                event_key=event_key,
                status=NotificationStatus.UNREAD,
            )
            .on_conflict_do_nothing(constraint="uq_notification_event")
            .returning(Notification)
        )
        return await self._session.scalar(statement, execution_options={"populate_existing": True})

    async def list_for_recipient(
        self, recipient_id: UUID, limit: int, offset: int
    ) -> tuple[list[Notification], int]:
        """Return one page of the person's notifications, newest first, and the total."""
        condition = Notification.recipient_id == recipient_id
        page = (
            select(Notification)
            .where(condition)
            .order_by(Notification.created_at.desc(), Notification.id)
            .limit(limit)
            .offset(offset)
        )
        total = select(func.count()).select_from(Notification).where(condition)
        rows = await self._session.scalars(page)
        return list(rows), await self._session.scalar(total) or 0

    async def count_unread(self, recipient_id: UUID) -> int:
        """Count the person's unread notifications."""
        statement = (
            select(func.count())
            .select_from(Notification)
            .where(
                Notification.recipient_id == recipient_id,
                Notification.status == NotificationStatus.UNREAD,
            )
        )
        return await self._session.scalar(statement) or 0

    async def mark_read(self, notification_id: UUID, recipient_id: UUID) -> Notification | None:
        """Mark the person's notification as read and return it, or None if it is not theirs."""
        statement = (
            update(Notification)
            .where(Notification.id == notification_id, Notification.recipient_id == recipient_id)
            .values(
                status=NotificationStatus.READ,
                read_at=func.coalesce(Notification.read_at, func.now()),
            )
            .returning(Notification)
            .execution_options(populate_existing=True)
        )
        return await self._session.scalar(statement)

    async def list_reminders(
        self, agent_id: UUID | None, limit: int, offset: int
    ) -> tuple[list[ReminderRead], int]:
        """Return one page of season reminders sent to farmers, optionally one agent's."""
        conditions = [
            Notification.type == NotificationType.SEASON_REMINDER,
            Farmer.voided_at.is_(None),
        ]
        if agent_id is not None:
            conditions.append(Farmer.agent_id == agent_id)
        joined = Notification.recipient_id == Farmer.id
        page = (
            select(Notification, Farmer.name)
            .join(Farmer, joined)
            .where(*conditions)
            .order_by(Notification.created_at.desc(), Notification.id)
            .limit(limit)
            .offset(offset)
        )
        count = (
            select(func.count()).select_from(Notification).join(Farmer, joined).where(*conditions)
        )
        reminders = [
            ReminderRead(
                farmer_id=row.recipient_id,
                farmer_name=name,
                title=row.title,
                status=row.status,
                created_at=row.created_at,
            )
            for row, name in (await self._session.execute(page)).all()
        ]
        return reminders, await self._session.scalar(count) or 0
