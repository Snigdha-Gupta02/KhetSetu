"""Asks the AI to propose scheme rules, within the model concurrency cap."""

from __future__ import annotations

from uuid import UUID

from khetsetu_shared.contracts.common import Actor
from khetsetu_shared.contracts.scheme import SchemeRules

from app.clients.ai_client import AiClient
from app.core.concurrency_limiter import ConcurrencyLimiter


class SchemeProposalService:
    """Passes a scheme to the orchestrator and returns the rules it proposes."""

    def __init__(self, ai_client: AiClient, limiter: ConcurrencyLimiter) -> None:
        """Receive collaborators; none is created here."""
        self._ai_client = ai_client
        self._limiter = limiter

    async def propose(self, actor: Actor, scheme_id: UUID) -> SchemeRules:
        """Propose rules; this calls the model, so it takes a slot."""
        async with self._limiter.slot():
            return await self._ai_client.propose_rules(actor, scheme_id)
