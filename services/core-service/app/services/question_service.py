"""Turns a farmer's "Ask my field agent" into a task for the agent (ADV-4)."""

from __future__ import annotations

import datetime as dt
import hashlib
from collections.abc import Callable

from khetsetu_shared.contracts.advice import AskAgentRequest
from khetsetu_shared.contracts.common import Actor, Language, NotificationType, Role
from khetsetu_shared.errors import NotFoundError

from app.notifications.pending import PendingNotice
from app.notifications.templates import NotificationTemplates
from app.repositories.unit_of_work import UnitOfWork
from app.services.access import require_role
from app.services.notification_service import NotificationService

AGENT_LANGUAGE = Language.EN
DIGEST_LENGTH = 16


class QuestionService:
    """Sends a farmer's question to their field agent."""

    def __init__(
        self,
        unit_of_work_factory: Callable[[], UnitOfWork],
        notifications: NotificationService,
        templates: NotificationTemplates,
        today: Callable[[], dt.date],
    ) -> None:
        """Receive collaborators; none is created here."""
        self._unit_of_work_factory = unit_of_work_factory
        self._notifications = notifications
        self._templates = templates
        self._today = today

    async def ask_agent(self, actor: Actor, request: AskAgentRequest) -> None:
        """Create a task for the farmer's field agent; the same question twice a day adds one.

        Raises:
            PermissionDeniedError: If the caller is not a farmer.
            NotFoundError: If the farmer no longer exists.

        """
        require_role(actor, Role.FARMER)
        async with self._unit_of_work_factory() as unit_of_work:
            farmer = await unit_of_work.farmers.find_by_id(actor.id)
        if farmer is None:
            raise NotFoundError("Farmer not found")
        digest = hashlib.sha256(request.question.strip().lower().encode()).hexdigest()
        text = self._templates.farmer_question(AGENT_LANGUAGE, farmer.name, request.question)
        await self._notifications.send_notice(
            PendingNotice(
                farmer.agent_id,
                NotificationType.AGENT_TASK,
                AGENT_LANGUAGE,
                text,
                f"question:{farmer.id}:{digest[:DIGEST_LENGTH]}:{self._today()}",
            )
        )
