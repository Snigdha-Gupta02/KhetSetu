"""Matches farmers to schemes with the rules engine and sends the alerts (SCH-4 to SCH-8)."""

from __future__ import annotations

import datetime as dt
import logging
from collections.abc import Callable
from dataclasses import dataclass
from uuid import UUID

from khetsetu_shared.contracts.common import (
    Actor,
    Language,
    MatchResponse,
    MatchResult,
    NotificationType,
    Page,
    PageRequest,
    Role,
    SchemeStatus,
)
from khetsetu_shared.contracts.scheme import MatchRead, SchemeRules
from khetsetu_shared.errors import NotFoundError

from app.domain.eligibility import FarmerFacts, evaluate
from app.notifications.templates import NotificationTemplates, SchemeNotice, Text
from app.repositories.ports import FarmerRecord
from app.repositories.scheme_ports import SchemeRecord
from app.repositories.unit_of_work import UnitOfWork
from app.services.access import require_page_within_limit, require_role
from app.services.farmer_access import FarmerAccessGuard
from app.services.notification_service import NotificationService

logger = logging.getLogger(__name__)

FARMER_PAGE_SIZE = 200
AGENT_LANGUAGE = Language.EN


@dataclass(frozen=True)
class PendingNotice:
    """A notification decided during matching and sent once the data is saved."""

    recipient_id: UUID
    type: NotificationType
    language: Language
    text: Text
    event_key: str


class SchemeMatchingService:
    """Runs the eligibility engine over farmers and schemes."""

    def __init__(
        self,
        unit_of_work_factory: Callable[[], UnitOfWork],
        notifications: NotificationService,
        templates: NotificationTemplates,
        guard: FarmerAccessGuard,
        today: Callable[[], dt.date],
        max_page_size: int,
    ) -> None:
        """Receive collaborators; none is created here."""
        self._unit_of_work_factory = unit_of_work_factory
        self._notifications = notifications
        self._templates = templates
        self._guard = guard
        self._today = today
        self._max_page_size = max_page_size

    async def match_scheme(self, scheme_id: UUID) -> None:
        """Check every farmer against one live scheme; schemes past their deadline are skipped."""
        pending: list[PendingNotice] = []
        async with self._unit_of_work_factory() as unit_of_work:
            scheme = await unit_of_work.schemes.find_by_id(scheme_id)
            rules = await unit_of_work.schemes.get_rules(scheme_id)
            if scheme is None or rules is None or not self._is_open(scheme):
                return
            offset = 0
            while True:
                farmers, total = await unit_of_work.farmers.list_farmers(
                    None, FARMER_PAGE_SIZE, offset
                )
                crops = await unit_of_work.cycles.crop_names_for_farmers([f.id for f in farmers])
                for farmer in farmers:
                    verdict_notices = await self._match(
                        unit_of_work, scheme, rules, farmer, crops.get(farmer.id, set())
                    )
                    pending.extend(verdict_notices)
                offset += FARMER_PAGE_SIZE
                if offset >= total:
                    break
        await self._send(pending)

    async def match_farmer(self, farmer_id: UUID) -> None:
        """Check one farmer against every live scheme, after a profile or crop change."""
        pending: list[PendingNotice] = []
        async with self._unit_of_work_factory() as unit_of_work:
            farmer = await unit_of_work.farmers.find_by_id(farmer_id)
            if farmer is None:
                return
            crops = (await unit_of_work.cycles.crop_names_for_farmers([farmer_id])).get(
                farmer_id, set()
            )
            for scheme in await unit_of_work.schemes.list_open_approved(self._today()):
                rules = await unit_of_work.schemes.get_rules(scheme.id)
                if rules is not None:
                    pending.extend(await self._match(unit_of_work, scheme, rules, farmer, crops))
        await self._send(pending)

    async def refresh_farmer(self, actor: Actor, farmer_id: UUID) -> None:
        """Check an assigned farmer again, for example after new crops or income were recorded."""
        async with self._unit_of_work_factory() as unit_of_work:
            await self._guard.load_for_edit(unit_of_work, actor, farmer_id)
        await self.match_farmer(farmer_id)

    async def list_matches(
        self, actor: Actor, scheme_id: UUID, page: PageRequest
    ) -> Page[MatchRead]:
        """List how farmers stand against a scheme; an agent sees only their own farmers."""
        require_role(actor, Role.ADMIN, Role.AGENT)
        require_page_within_limit(page, self._max_page_size)
        agent_id = actor.id if actor.role == Role.AGENT else None
        async with self._unit_of_work_factory() as unit_of_work:
            if await unit_of_work.schemes.find_by_id(scheme_id) is None:
                raise NotFoundError("Scheme not found")
            items, total = await unit_of_work.matches.list_for_scheme(
                scheme_id, agent_id, page.limit, page.offset
            )
        return Page[MatchRead](items=items, total=total, limit=page.limit, offset=page.offset)

    async def set_response(
        self, actor: Actor, scheme_id: UUID, farmer_id: UUID, response: MatchResponse
    ) -> None:
        """Record that the farmer applied or is not interested (SCH-8)."""
        async with self._unit_of_work_factory() as unit_of_work:
            await self._guard.load_for_edit(unit_of_work, actor, farmer_id)
            if not await unit_of_work.matches.set_response(scheme_id, farmer_id, response):
                raise NotFoundError("This farmer has no match for the scheme")

    def _is_open(self, scheme: SchemeRecord) -> bool:
        return scheme.status == SchemeStatus.APPROVED and (
            scheme.deadline is None or scheme.deadline >= self._today()
        )

    async def _match(
        self,
        unit_of_work: UnitOfWork,
        scheme: SchemeRecord,
        rules: SchemeRules,
        farmer: FarmerRecord,
        crops: set[str],
    ) -> list[PendingNotice]:
        facts = FarmerFacts(
            farmer.state,
            farmer.total_land_acres,
            frozenset(name.lower() for name in crops),
            farmer.social_category,
            farmer.gender,
            farmer.age,
            farmer.annual_income,
        )
        verdict = evaluate(rules, facts)
        await unit_of_work.matches.save_verdict(scheme.id, farmer.id, verdict)
        if verdict.result == MatchResult.ELIGIBLE:
            return [self._eligible_notice(scheme, rules, farmer)]
        if verdict.result == MatchResult.MAYBE:
            return [self._task_notice(scheme, farmer, verdict.missing_fields)]
        return []

    def _eligible_notice(
        self, scheme: SchemeRecord, rules: SchemeRules, farmer: FarmerRecord
    ) -> PendingNotice:
        deadline = scheme.deadline.isoformat() if scheme.deadline else None
        notice = SchemeNotice(
            farmer.name, scheme.name, rules.benefit, rules.documents, deadline, scheme.link
        )
        text = self._templates.scheme_match(farmer.language, notice)
        return PendingNotice(
            farmer.id,
            NotificationType.SCHEME_MATCH,
            farmer.language,
            text,
            f"scheme:{scheme.id}",
        )

    def _task_notice(
        self, scheme: SchemeRecord, farmer: FarmerRecord, missing: list[str]
    ) -> PendingNotice:
        text = self._templates.agent_task(AGENT_LANGUAGE, farmer.name, scheme.name, missing)
        return PendingNotice(
            farmer.agent_id,
            NotificationType.AGENT_TASK,
            AGENT_LANGUAGE,
            text,
            f"scheme-missing:{scheme.id}:{farmer.id}",
        )

    async def _send(self, pending: list[PendingNotice]) -> None:
        for notice in pending:
            await self._notifications.send(
                notice.recipient_id,
                notice.type,
                notice.language,
                notice.text.title,
                notice.text.body,
                notice.event_key,
            )
