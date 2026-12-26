"""Scheme actions for field agents and admins."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from khetsetu_shared.contracts.common import MatchResponse, Page, SchemeStatus
from khetsetu_shared.contracts.scheme import MatchRead, SchemeCreate, SchemeRead, SchemeRules

from app.clients.api_client import ApiError
from app.clients.scheme_api import SchemeApi
from app.controllers.base_controller import SessionController
from app.controllers.outcome import Outcome, run_save


@dataclass(frozen=True)
class Proposal:
    """Rules the AI proposed, or why it could not."""

    rules: SchemeRules | None = None
    error: str | None = None


class SchemeController(SessionController[SchemeApi]):
    """Adds schemes, reviews their rules and shows who matches."""

    def list_schemes(self, status: SchemeStatus | None = None) -> Page[SchemeRead]:
        """List schemes, optionally of one status."""
        return self._api.list_schemes(self._token(), status)

    def create_scheme(self, values: dict) -> Outcome:
        """Add a draft scheme."""
        return run_save(lambda: self._api.create_scheme(self._token(), SchemeCreate(**values)))

    def saved_rules(self, scheme_id: UUID) -> SchemeRules | None:
        """Return the rules saved so far, or None."""
        return self._api.get_rules(self._token(), scheme_id)

    def propose_rules(self, scheme_id: UUID) -> Proposal:
        """Ask the AI to propose rules; nothing is saved."""
        try:
            return Proposal(rules=self._api.propose_rules(self._token(), scheme_id))
        except ApiError as error:
            return Proposal(error=error.message)

    def save_rules(self, scheme_id: UUID, values: dict) -> Outcome:
        """Save the reviewed rules."""
        return run_save(
            lambda: self._api.save_rules(self._token(), scheme_id, SchemeRules(**values))
        )

    def approve(self, scheme_id: UUID) -> Outcome:
        """Put a draft scheme live and match farmers."""
        return run_save(lambda: self._api.approve(self._token(), scheme_id))

    def close(self, scheme_id: UUID) -> Outcome:
        """Stop matching a scheme."""
        return run_save(lambda: self._api.close(self._token(), scheme_id))

    def matches(self, scheme_id: UUID) -> Page[MatchRead]:
        """List how farmers stand against a scheme."""
        return self._api.list_matches(self._token(), scheme_id)

    def set_response(self, scheme_id: UUID, farmer_id: UUID, response: MatchResponse) -> Outcome:
        """Mark a scheme Applied or Not interested for a farmer."""
        return run_save(
            lambda: self._api.set_response(self._token(), scheme_id, farmer_id, response)
        )

    def refresh_farmer(self, farmer_id: UUID) -> Outcome:
        """Check a farmer against live schemes again."""
        return run_save(lambda: self._api.refresh_farmer(self._token(), farmer_id))
