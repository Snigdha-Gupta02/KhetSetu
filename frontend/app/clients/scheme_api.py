"""Typed calls for schemes, matches and the notification inbox."""

from __future__ import annotations

from uuid import UUID

from khetsetu_shared.contracts.advice import AskAgentRequest
from khetsetu_shared.contracts.common import MatchResponse, Page, SchemeStatus
from khetsetu_shared.contracts.notification import NotificationRead, ReminderRead, UnreadCount
from khetsetu_shared.contracts.scheme import (
    MatchRead,
    MatchResponseUpdate,
    SchemeCreate,
    SchemeRead,
    SchemeRules,
)

from app.clients.api_client import ApiClient
from app.clients.farm_api import PAGE_LIMIT

SCHEMES = "/api/v1/schemes"
NOTIFICATIONS = "/api/v1/notifications"


class SchemeApi:
    """Gateway resources about schemes."""

    def __init__(self, api_client: ApiClient) -> None:
        """Use the shared gateway client."""
        self._api = api_client

    def create_scheme(self, token: str, data: SchemeCreate) -> SchemeRead:
        """Add a draft scheme."""
        body = data.model_dump(mode="json", exclude_none=True)
        return SchemeRead.model_validate(
            self._api.call("POST", SCHEMES, body=body, access_token=token)
        )

    def list_schemes(self, token: str, status: SchemeStatus | None) -> Page[SchemeRead]:
        """List schemes, optionally of one status."""
        params = {"limit": PAGE_LIMIT, **({"scheme_status": status.value} if status else {})}
        payload = self._api.call("GET", SCHEMES, params=params, access_token=token)
        return Page[SchemeRead].model_validate(payload)

    def get_rules(self, token: str, scheme_id: UUID) -> SchemeRules | None:
        """Return the saved rules, or None."""
        payload = self._api.call("GET", f"{SCHEMES}/{scheme_id}/rules", access_token=token)
        return None if payload is None else SchemeRules.model_validate(payload)

    def propose_rules(self, token: str, scheme_id: UUID) -> SchemeRules:
        """Ask the AI to propose rules from the scheme text."""
        payload = self._api.call("POST", f"{SCHEMES}/{scheme_id}/propose-rules", access_token=token)
        return SchemeRules.model_validate(payload)

    def save_rules(self, token: str, scheme_id: UUID, rules: SchemeRules) -> SchemeRules:
        """Save the reviewed rules."""
        payload = self._api.call(
            "PUT",
            f"{SCHEMES}/{scheme_id}/rules",
            body=rules.model_dump(mode="json"),
            access_token=token,
        )
        return SchemeRules.model_validate(payload)

    def approve(self, token: str, scheme_id: UUID) -> SchemeRead:
        """Put a draft scheme live."""
        payload = self._api.call("POST", f"{SCHEMES}/{scheme_id}/approve", access_token=token)
        return SchemeRead.model_validate(payload)

    def close(self, token: str, scheme_id: UUID) -> SchemeRead:
        """Stop matching a scheme."""
        payload = self._api.call("POST", f"{SCHEMES}/{scheme_id}/close", access_token=token)
        return SchemeRead.model_validate(payload)

    def list_matches(self, token: str, scheme_id: UUID) -> Page[MatchRead]:
        """List how farmers stand against a scheme."""
        payload = self._api.call(
            "GET",
            f"{SCHEMES}/{scheme_id}/matches",
            params={"limit": PAGE_LIMIT},
            access_token=token,
        )
        return Page[MatchRead].model_validate(payload)

    def set_response(
        self, token: str, scheme_id: UUID, farmer_id: UUID, response: MatchResponse
    ) -> None:
        """Mark a scheme Applied or Not interested for a farmer."""
        self._api.call(
            "PUT",
            f"{SCHEMES}/{scheme_id}/matches/{farmer_id}/response",
            body=MatchResponseUpdate(response=response).model_dump(mode="json"),
            access_token=token,
        )

    def refresh_farmer(self, token: str, farmer_id: UUID) -> None:
        """Check a farmer against live schemes again."""
        self._api.call(
            "POST", f"/api/v1/farmers/{farmer_id}/scheme-matches/refresh", access_token=token
        )


class NotificationApi:
    """Gateway resources about the inbox."""

    def __init__(self, api_client: ApiClient) -> None:
        """Use the shared gateway client."""
        self._api = api_client

    def list_notifications(self, token: str) -> Page[NotificationRead]:
        """List the person's notifications, newest first."""
        payload = self._api.call(
            "GET", NOTIFICATIONS, params={"limit": PAGE_LIMIT}, access_token=token
        )
        return Page[NotificationRead].model_validate(payload)

    def unread_count(self, token: str) -> int:
        """Count the person's unread notifications."""
        payload = self._api.call("GET", f"{NOTIFICATIONS}/unread-count", access_token=token)
        return UnreadCount.model_validate(payload).count

    def open_notification(self, token: str, notification_id: UUID) -> NotificationRead:
        """Open a notification; it becomes read."""
        payload = self._api.call(
            "POST", f"{NOTIFICATIONS}/{notification_id}/read", access_token=token
        )
        return NotificationRead.model_validate(payload)

    def list_reminders(self, token: str) -> Page[ReminderRead]:
        """List the season reminders sent to the agent's farmers."""
        payload = self._api.call(
            "GET", f"{NOTIFICATIONS}/reminders", params={"limit": PAGE_LIMIT}, access_token=token
        )
        return Page[ReminderRead].model_validate(payload)

    def ask_agent(self, token: str, question: str) -> None:
        """Ask the farmer's field agent a question."""
        body = AskAgentRequest(question=question).model_dump()
        self._api.call("POST", f"{NOTIFICATIONS}/ask-agent", body=body, access_token=token)
