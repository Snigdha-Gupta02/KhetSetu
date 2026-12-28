"""Inbox actions for farmers and field agents."""

from __future__ import annotations

from uuid import UUID

from khetsetu_shared.contracts.common import Page
from khetsetu_shared.contracts.notification import NotificationRead, ReminderRead

from app.clients.scheme_api import NotificationApi
from app.controllers.base_controller import SessionController
from app.controllers.outcome import Outcome, run_save


class InboxController(SessionController[NotificationApi]):
    """Lists the person's notifications and marks opened ones as read."""

    def notifications(self) -> Page[NotificationRead]:
        """List the person's notifications, newest first."""
        return self._api.list_notifications(self._token())

    def unread_count(self) -> int:
        """Count the person's unread notifications."""
        return self._api.unread_count(self._token())

    def open_notification(self, notification_id: UUID) -> Outcome:
        """Open a notification so it counts as read."""
        return run_save(lambda: self._api.open_notification(self._token(), notification_id))

    def reminders(self) -> Page[ReminderRead]:
        """List the season reminders sent to the agent's farmers."""
        return self._api.list_reminders(self._token())

    def ask_agent(self, question: str) -> Outcome:
        """Send a question to the farmer's field agent."""
        return run_save(lambda: self._api.ask_agent(self._token(), question))
