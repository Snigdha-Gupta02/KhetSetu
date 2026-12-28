"""Matches farmers to schemes with the rules engine and sends the alerts (SCH-4 to SCH-8)."""

from __future__ import annotations

import datetime as dt
import logging
from collections.abc import Callable
from dataclasses import dataclass
from uuid import UUID

from khetsetu_shared.contracts.common import (
    Actor,
    MatchResponse,
    MatchResult,
    Page,
    PageRequest,
    Role,
    SchemeStatus,
)
from khetsetu_shared.contracts.scheme import MatchRead, SchemeRules
from khetsetu_shared.errors import NotFoundError

from app.domain.eligibility import FarmerFacts, evaluate
from app.notifications.pending import PendingNotice
from app.notifications.scheme_notices import SchemeNoticeWriter
from app.repositories.ports import FarmerRecord
from app.repositories.scheme_ports import SchemeRecord
from app.repositories.unit_of_work import UnitOfWork
from app.services.access import require_page_within_limit, require_role
from app.services.farmer_access import FarmerAccessGuard
from app.services.farmer_pages import farmer_pages
from app.services.notification_service import NotificationService

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class _Live:
    scheme: SchemeRecord
    rules: SchemeRules


@dataclass(frozen=True)
class _Candidate:
    farmer: FarmerRecord
    crops: set[str]


class SchemeMatchingService:
    """Runs the eligibility engine over farmers and schemes."""

    def __init__(
        self,
        unit_of_work_factory: Callable[[], UnitOfWork],
        notifications: NotificationService,
        notices: SchemeNoticeWriter,
        guard: FarmerAccessGuard,
        today: Callable[[], dt.date],
        max_page_size: int,
    ) -> None:
        """Receive collaborators; none is created here."""
        self._unit_of_work_factory = unit_of_work_factory
        self._notifications = notifications
        self._notices = notices
        self._guard = guard
        self._today = today
        self._max_page_size = max_page_size

    async def match_scheme(self, scheme_id: UUID) -> None:
        """Check every farmer against one live scheme; schemes past their deadline are skipped."""
        async with self._unit_of_work_factory() as unit_of_work:
            scheme = await unit_of_work.schemes.find_by_id(scheme_id)
            rules = await unit_of_work.schemes.get_rules(scheme_id)
            if scheme is None or rules is None or not self._is_open(scheme):
                return
            pending = await self._match_all_farmers(unit_of_work, _Live(scheme, rules))
        await self._send(pending)

    async def match_farmer(self, farmer_id: UUID) -> None:
        """Check one farmer against every live scheme, after a profile or crop change."""
        async with self._unit_of_work_factory() as unit_of_work:
            farmer = await unit_of_work.farmers.find_by_id(farmer_id)
            if farmer is None:
                return
            crops = await unit_of_work.cycles.crop_names_for_farmers([farmer_id])
            candidate = _Candidate(farmer, crops.get(farmer_id, set()))
            pending = await self._match_live_schemes(unit_of_work, candidate)
        await self._send(pending)

    async def rematch_live(self) -> int:
        """Check every farmer against every live scheme again; return how many schemes ran."""
        async with self._unit_of_work_factory() as unit_of_work:
            schemes = await unit_of_work.schemes.list_open_approved(self._today())
        for scheme in schemes:
            await self.match_scheme(scheme.id)
        return len(schemes)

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
            items, total = await unit_of_work.matches.list_for_scheme(scheme_id, agent_id, page)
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

    async def _match_all_farmers(
        self, unit_of_work: UnitOfWork, live: _Live
    ) -> list[PendingNotice]:
        pending: list[PendingNotice] = []
        async for farmers in farmer_pages(unit_of_work):
            crops = await unit_of_work.cycles.crop_names_for_farmers([f.id for f in farmers])
            for farmer in farmers:
                candidate = _Candidate(farmer, crops.get(farmer.id, set()))
                pending.extend(await self._match(unit_of_work, live, candidate))
        return pending

    async def _match_live_schemes(
        self, unit_of_work: UnitOfWork, candidate: _Candidate
    ) -> list[PendingNotice]:
        pending: list[PendingNotice] = []
        for scheme in await unit_of_work.schemes.list_open_approved(self._today()):
            rules = await unit_of_work.schemes.get_rules(scheme.id)
            if rules is not None:
                pending.extend(await self._match(unit_of_work, _Live(scheme, rules), candidate))
        return pending

    async def _match(
        self, unit_of_work: UnitOfWork, live: _Live, candidate: _Candidate
    ) -> list[PendingNotice]:
        farmer = candidate.farmer
        facts = FarmerFacts(
            farmer.state,
            farmer.total_land_acres,
            frozenset(name.lower() for name in candidate.crops),
            farmer.social_category,
            farmer.gender,
            farmer.age,
            farmer.annual_income,
        )
        verdict = evaluate(live.rules, facts)
        await unit_of_work.matches.save_verdict(live.scheme.id, farmer.id, verdict)
        if verdict.result == MatchResult.ELIGIBLE:
            return [self._notices.eligible(live.scheme, live.rules, farmer)]
        if verdict.result == MatchResult.MAYBE:
            return [self._notices.task(live.scheme, farmer, verdict.missing_fields)]
        return []

    async def _send(self, pending: list[PendingNotice]) -> None:
        for notice in pending:
            await self._notifications.send(notice)
