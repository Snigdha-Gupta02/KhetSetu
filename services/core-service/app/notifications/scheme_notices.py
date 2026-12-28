"""Builds the notifications sent when a farmer matches a scheme (SCH-5, SCH-6)."""

from __future__ import annotations

from khetsetu_shared.contracts.common import Language, NotificationType
from khetsetu_shared.contracts.scheme import SchemeRules

from app.notifications.pending import PendingNotice
from app.notifications.templates import NotificationTemplates, SchemeNotice, TaskNotice
from app.repositories.ports import FarmerRecord
from app.repositories.scheme_ports import SchemeRecord

AGENT_LANGUAGE = Language.EN


class SchemeNoticeWriter:
    """Writes the farmer's alert and the agent's task for a scheme."""

    def __init__(self, templates: NotificationTemplates) -> None:
        """Receive the templates; none is created here."""
        self._templates = templates

    def eligible(
        self, scheme: SchemeRecord, rules: SchemeRules, farmer: FarmerRecord
    ) -> PendingNotice:
        """Tell an eligible farmer about the scheme, in the farmer's language."""
        deadline = scheme.deadline.isoformat() if scheme.deadline else None
        notice = SchemeNotice(
            farmer.name, scheme.name, rules.benefit, rules.documents, deadline, scheme.link
        )
        return PendingNotice(
            farmer.id,
            NotificationType.SCHEME_MATCH,
            farmer.language,
            self._templates.scheme_match(farmer.language, notice),
            f"scheme:{scheme.id}",
        )

    def task(self, scheme: SchemeRecord, farmer: FarmerRecord, missing: list[str]) -> PendingNotice:
        """Ask the farmer's agent to collect the details the rules need."""
        notice = TaskNotice(farmer.name, scheme.name, missing)
        return PendingNotice(
            farmer.agent_id,
            NotificationType.AGENT_TASK,
            AGENT_LANGUAGE,
            self._templates.agent_task(AGENT_LANGUAGE, notice),
            f"scheme-missing:{scheme.id}:{farmer.id}",
        )
