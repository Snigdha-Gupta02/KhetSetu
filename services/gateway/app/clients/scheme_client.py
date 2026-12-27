"""Scheme and notification calls to the core service."""

from __future__ import annotations

from uuid import UUID

from khetsetu_shared.contracts.advice import AskAgentRequest
from khetsetu_shared.contracts.common import Actor, MatchResponse, Page, PageRequest, SchemeStatus
from khetsetu_shared.contracts.notification import NotificationRead, ReminderRead, UnreadCount
from khetsetu_shared.contracts.scheme import (
    MatchRead,
    MatchResponseUpdate,
    SchemeCreate,
    SchemeRead,
    SchemeRules,
)
from khetsetu_shared.service_http import ServiceHttp

SCHEMES = "/schemes"
NOTIFICATIONS = "/notifications"


class SchemeClient:
    """Reads and changes schemes, rules and matches on behalf of an actor."""

    def __init__(self, core_http: ServiceHttp) -> None:
        """Use the shared transport."""
        self._core_http = core_http

    async def create_scheme(self, actor: Actor, data: SchemeCreate) -> SchemeRead:
        """Add a draft scheme."""
        payload = await self._core_http.send("POST", SCHEMES, actor=actor, body=data)
        return SchemeRead.model_validate(payload)

    async def list_schemes(
        self, actor: Actor, status: SchemeStatus | None, page: PageRequest
    ) -> Page[SchemeRead]:
        """List schemes, optionally of one status."""
        params = {**page.model_dump(), **({"scheme_status": status.value} if status else {})}
        payload = await self._core_http.send("GET", SCHEMES, actor=actor, params=params)
        return Page[SchemeRead].model_validate(payload)

    async def get_rules(self, actor: Actor, scheme_id: UUID) -> SchemeRules | None:
        """Return the rules of a scheme, or None before any were saved."""
        payload = await self._core_http.send("GET", f"{SCHEMES}/{scheme_id}/rules", actor=actor)
        return None if payload is None else SchemeRules.model_validate(payload)

    async def save_rules(self, actor: Actor, scheme_id: UUID, rules: SchemeRules) -> SchemeRules:
        """Store the rules of a draft scheme."""
        path = f"{SCHEMES}/{scheme_id}/rules"
        payload = await self._core_http.send("PUT", path, actor=actor, body=rules)
        return SchemeRules.model_validate(payload)

    async def approve(self, actor: Actor, scheme_id: UUID) -> SchemeRead:
        """Put a draft scheme live."""
        payload = await self._core_http.send("POST", f"{SCHEMES}/{scheme_id}/approve", actor=actor)
        return SchemeRead.model_validate(payload)

    async def close(self, actor: Actor, scheme_id: UUID) -> SchemeRead:
        """Stop matching a scheme."""
        payload = await self._core_http.send("POST", f"{SCHEMES}/{scheme_id}/close", actor=actor)
        return SchemeRead.model_validate(payload)

    async def list_matches(
        self, actor: Actor, scheme_id: UUID, page: PageRequest
    ) -> Page[MatchRead]:
        """List how farmers stand against a scheme."""
        path = f"{SCHEMES}/{scheme_id}/matches"
        payload = await self._core_http.send("GET", path, actor=actor, params=page.model_dump())
        return Page[MatchRead].model_validate(payload)

    async def set_response(
        self, actor: Actor, scheme_id: UUID, farmer_id: UUID, response: MatchResponse
    ) -> None:
        """Mark a scheme Applied or Not interested for a farmer."""
        path = f"{SCHEMES}/{scheme_id}/matches/{farmer_id}/response"
        await self._core_http.send(
            "PUT", path, actor=actor, body=MatchResponseUpdate(response=response)
        )

    async def refresh_farmer(self, actor: Actor, farmer_id: UUID) -> None:
        """Check a farmer against live schemes again."""
        path = f"/farmers/{farmer_id}/scheme-matches/refresh"
        await self._core_http.send("POST", path, actor=actor)


class NotificationClient:
    """Reads a person's own notifications."""

    def __init__(self, core_http: ServiceHttp) -> None:
        """Use the shared transport."""
        self._core_http = core_http

    async def list_notifications(self, actor: Actor, page: PageRequest) -> Page[NotificationRead]:
        """List the actor's notifications."""
        payload = await self._core_http.send(
            "GET", NOTIFICATIONS, actor=actor, params=page.model_dump()
        )
        return Page[NotificationRead].model_validate(payload)

    async def unread_count(self, actor: Actor) -> UnreadCount:
        """Count the actor's unread notifications."""
        payload = await self._core_http.send("GET", f"{NOTIFICATIONS}/unread-count", actor=actor)
        return UnreadCount.model_validate(payload)

    async def open_notification(self, actor: Actor, notification_id: UUID) -> NotificationRead:
        """Open a notification; it becomes read."""
        path = f"{NOTIFICATIONS}/{notification_id}/read"
        return NotificationRead.model_validate(
            await self._core_http.send("POST", path, actor=actor)
        )

    async def list_reminders(self, actor: Actor, page: PageRequest) -> Page[ReminderRead]:
        """List the season reminders sent to the actor's farmers."""
        path = f"{NOTIFICATIONS}/reminders"
        payload = await self._core_http.send("GET", path, actor=actor, params=page.model_dump())
        return Page[ReminderRead].model_validate(payload)

    async def ask_agent(self, actor: Actor, request: AskAgentRequest) -> None:
        """Create a task for the farmer's field agent."""
        await self._core_http.send("POST", "/questions", actor=actor, body=request)
