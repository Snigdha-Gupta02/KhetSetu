"""Internal routes for the notification inbox."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter
from khetsetu_shared.contracts.common import Page
from khetsetu_shared.contracts.notification import NotificationRead, ReminderRead, UnreadCount

from app.api.dependencies import ActorDep, ContainerDep, PageDep

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=Page[NotificationRead], summary="List my notifications")
async def list_notifications(
    actor: ActorDep, page: PageDep, container: ContainerDep
) -> Page[NotificationRead]:
    """List the caller's own notifications, newest first."""
    return await container.notifications.list_notifications(actor, page)


@router.get(
    "/reminders", response_model=Page[ReminderRead], summary="Season reminders sent to my farmers"
)
async def list_reminders(
    actor: ActorDep, page: PageDep, container: ContainerDep
) -> Page[ReminderRead]:
    """List the season reminders sent to the caller's farmers."""
    return await container.notifications.list_reminders(actor, page)


@router.get("/unread-count", response_model=UnreadCount, summary="Count unread notifications")
async def unread_count(actor: ActorDep, container: ContainerDep) -> UnreadCount:
    """Count the caller's unread notifications."""
    return await container.notifications.unread_count(actor)


@router.post(
    "/{notification_id}/read", response_model=NotificationRead, summary="Open a notification"
)
async def open_notification(
    notification_id: UUID, actor: ActorDep, container: ContainerDep
) -> NotificationRead:
    """Mark one of the caller's notifications as read."""
    return await container.notifications.open_notification(actor, notification_id)
