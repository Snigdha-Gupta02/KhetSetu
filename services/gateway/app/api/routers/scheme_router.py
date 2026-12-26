"""Scheme routes."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, status
from khetsetu_shared.contracts.common import Page, SchemeStatus
from khetsetu_shared.contracts.scheme import (
    MatchRead,
    MatchResponseUpdate,
    SchemeCreate,
    SchemeRead,
    SchemeRules,
)

from app.api.dependencies import AdminDep, AgentDep, ContainerDep, PageDep, StaffDep

router = APIRouter(tags=["schemes"])


@router.post(
    "/schemes",
    response_model=SchemeRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add a scheme",
)
async def create_scheme(data: SchemeCreate, actor: StaffDep, container: ContainerDep) -> SchemeRead:
    """Add a draft scheme from its text."""
    return await container.schemes.create_scheme(actor, data)


@router.get("/schemes", response_model=Page[SchemeRead], summary="List schemes")
async def list_schemes(
    actor: StaffDep,
    page: PageDep,
    container: ContainerDep,
    scheme_status: SchemeStatus | None = None,
) -> Page[SchemeRead]:
    """List schemes, optionally of one status."""
    return await container.schemes.list_schemes(actor, scheme_status, page)


@router.get(
    "/schemes/{scheme_id}/rules", response_model=SchemeRules | None, summary="Get a scheme's rules"
)
async def get_rules(
    scheme_id: UUID, actor: StaffDep, container: ContainerDep
) -> SchemeRules | None:
    """Return the saved rules, or null."""
    return await container.schemes.get_rules(actor, scheme_id)


@router.put("/schemes/{scheme_id}/rules", response_model=SchemeRules, summary="Save the rules")
async def save_rules(
    scheme_id: UUID, rules: SchemeRules, actor: StaffDep, container: ContainerDep
) -> SchemeRules:
    """Store the reviewed rules of a draft scheme."""
    return await container.schemes.save_rules(actor, scheme_id, rules)


@router.post(
    "/schemes/{scheme_id}/propose-rules",
    response_model=SchemeRules,
    summary="Ask the AI to propose rules",
)
async def propose_rules(scheme_id: UUID, actor: StaffDep, container: ContainerDep) -> SchemeRules:
    """Read the scheme text and propose rules; nothing is saved until a person reviews them."""
    return await container.scheme_proposals.propose(actor, scheme_id)


@router.post("/schemes/{scheme_id}/approve", response_model=SchemeRead, summary="Approve a scheme")
async def approve_scheme(scheme_id: UUID, actor: AdminDep, container: ContainerDep) -> SchemeRead:
    """Put a draft scheme live and match farmers."""
    return await container.schemes.approve(actor, scheme_id)


@router.post("/schemes/{scheme_id}/close", response_model=SchemeRead, summary="Close a scheme")
async def close_scheme(scheme_id: UUID, actor: AdminDep, container: ContainerDep) -> SchemeRead:
    """Stop matching a scheme."""
    return await container.schemes.close(actor, scheme_id)


@router.get(
    "/schemes/{scheme_id}/matches", response_model=Page[MatchRead], summary="List scheme matches"
)
async def list_matches(
    scheme_id: UUID, actor: StaffDep, page: PageDep, container: ContainerDep
) -> Page[MatchRead]:
    """List how farmers stand against a scheme."""
    return await container.schemes.list_matches(actor, scheme_id, page)


@router.put(
    "/schemes/{scheme_id}/matches/{farmer_id}/response",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Mark Applied or Not interested",
)
async def set_response(
    scheme_id: UUID,
    farmer_id: UUID,
    update: MatchResponseUpdate,
    actor: AgentDep,
    container: ContainerDep,
) -> None:
    """Record what the farmer did about the scheme."""
    await container.schemes.set_response(actor, scheme_id, farmer_id, update.response)


@router.post(
    "/farmers/{farmer_id}/scheme-matches/refresh",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Check a farmer against live schemes again",
)
async def refresh_farmer(farmer_id: UUID, actor: AgentDep, container: ContainerDep) -> None:
    """Match an assigned farmer against every live scheme."""
    await container.schemes.refresh_farmer(actor, farmer_id)
