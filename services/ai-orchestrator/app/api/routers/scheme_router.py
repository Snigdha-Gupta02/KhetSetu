"""Scheme routes of the orchestrator."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter
from khetsetu_shared.contracts.scheme import SchemeRules

from app.api.dependencies import ActorDep, ContainerDep

router = APIRouter(prefix="/schemes", tags=["schemes"])


@router.post(
    "/{scheme_id}/propose-rules",
    response_model=SchemeRules,
    summary="Propose eligibility rules from the scheme text",
)
async def propose_rules(scheme_id: UUID, actor: ActorDep, container: ContainerDep) -> SchemeRules:
    """Read the scheme text and propose rules; nothing is saved."""
    return await container.scheme_rules.propose(actor, scheme_id)
