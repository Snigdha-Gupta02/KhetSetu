"""Internal routes for schemes, their rules and their matches."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Response, status
from khetsetu_shared.contracts.common import Page, SchemeStatus
from khetsetu_shared.contracts.scheme import (
    MatchRead,
    MatchResponseUpdate,
    SchemeCreate,
    SchemeRead,
    SchemeRules,
)

from app.api.dependencies import ActorDep, ContainerDep, PageDep

router = APIRouter(tags=["schemes"])


@router.post(
    "/schemes",
    response_model=SchemeRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add a scheme",
)
async def create_scheme(data: SchemeCreate, actor: ActorDep, container: ContainerDep) -> SchemeRead:
    """Add a draft scheme."""
    return await container.schemes.create_scheme(actor, data)


@router.get("/schemes", response_model=Page[SchemeRead], summary="List schemes")
async def list_schemes(
    actor: ActorDep,
    page: PageDep,
    container: ContainerDep,
    scheme_status: SchemeStatus | None = None,
) -> Page[SchemeRead]:
    """List schemes, optionally of one status."""
    return await container.schemes.list_schemes(actor, scheme_status, page)


@router.get("/schemes/{scheme_id}", response_model=SchemeRead, summary="Get a scheme")
async def get_scheme(scheme_id: UUID, actor: ActorDep, container: ContainerDep) -> SchemeRead:
    """Return one scheme with its text."""
    return await container.schemes.get_scheme(actor, scheme_id)


@router.get(
    "/schemes/{scheme_id}/rules", response_model=SchemeRules | None, summary="Get a scheme's rules"
)
async def get_rules(
    scheme_id: UUID, actor: ActorDep, container: ContainerDep
) -> SchemeRules | None:
    """Return the rules of a scheme, or null before any were saved."""
    return await container.schemes.get_rules(actor, scheme_id)


@router.put("/schemes/{scheme_id}/rules", response_model=SchemeRules, summary="Save the rules")
async def save_rules(
    scheme_id: UUID, rules: SchemeRules, actor: ActorDep, container: ContainerDep
) -> SchemeRules:
    """Store the rules of a draft scheme."""
    return await container.schemes.save_rules(actor, scheme_id, rules)


@router.post("/schemes/{scheme_id}/approve", response_model=SchemeRead, summary="Approve a scheme")
async def approve_scheme(scheme_id: UUID, actor: ActorDep, container: ContainerDep) -> SchemeRead:
    """Put a draft scheme live and match farmers."""
    return await container.schemes.approve(actor, scheme_id)


@router.post("/schemes/{scheme_id}/close", response_model=SchemeRead, summary="Close a scheme")
async def close_scheme(scheme_id: UUID, actor: ActorDep, container: ContainerDep) -> SchemeRead:
    """Stop matching a scheme."""
    return await container.schemes.close(actor, scheme_id)


@router.get(
    "/schemes/{scheme_id}/matches", response_model=Page[MatchRead], summary="List scheme matches"
)
async def list_matches(
    scheme_id: UUID, actor: ActorDep, page: PageDep, container: ContainerDep
) -> Page[MatchRead]:
    """List how farmers stand against a scheme."""
    return await container.matching.list_matches(actor, scheme_id, page)


@router.put(
    "/schemes/{scheme_id}/matches/{farmer_id}/response",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Mark Applied or Not interested",
)
async def set_response(
    scheme_id: UUID,
    farmer_id: UUID,
    update: MatchResponseUpdate,
    actor: ActorDep,
    container: ContainerDep,
) -> Response:
    """Record what the farmer did about the scheme."""
    await container.matching.set_response(actor, scheme_id, farmer_id, update.response)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/farmers/{farmer_id}/scheme-matches/refresh",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Check a farmer against live schemes again",
)
async def refresh_farmer(farmer_id: UUID, actor: ActorDep, container: ContainerDep) -> Response:
    """Match an assigned farmer against every live scheme."""
    await container.matching.refresh_farmer(actor, farmer_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
