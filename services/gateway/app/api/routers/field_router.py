"""Field and crop cycle routes."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, status
from khetsetu_shared.contracts.common import Page
from khetsetu_shared.contracts.farm import (
    CycleCreate,
    CycleRead,
    FieldCreate,
    FieldRead,
    VoidRequest,
)

from app.api.dependencies import ActorDep, AgentDep, ContainerDep, PageDep

router = APIRouter(tags=["fields and crop cycles"])


@router.post(
    "/farmers/{farmer_id}/fields",
    response_model=FieldRead,
    status_code=status.HTTP_201_CREATED,
    summary="Record a field",
)
async def create_field(
    farmer_id: UUID, data: FieldCreate, actor: AgentDep, container: ContainerDep
) -> FieldRead:
    """Record a field for an assigned farmer."""
    return await container.fields.create_field(actor, farmer_id, data)


@router.get(
    "/farmers/{farmer_id}/fields", response_model=Page[FieldRead], summary="List a farmer's fields"
)
async def list_fields(
    farmer_id: UUID, actor: ActorDep, page: PageDep, container: ContainerDep
) -> Page[FieldRead]:
    """List the fields of a farmer the caller may see."""
    return await container.fields.list_fields(actor, farmer_id, page)


@router.post(
    "/fields/{field_id}/void", status_code=status.HTTP_204_NO_CONTENT, summary="Void a field"
)
async def void_field(
    field_id: UUID, request: VoidRequest, actor: AgentDep, container: ContainerDep
) -> None:
    """Void a field with a reason."""
    await container.fields.void_field(actor, field_id, request)


@router.post(
    "/fields/{field_id}/cycles",
    response_model=CycleRead,
    status_code=status.HTTP_201_CREATED,
    summary="Record a crop cycle",
)
async def create_cycle(
    field_id: UUID, data: CycleCreate, actor: AgentDep, container: ContainerDep
) -> CycleRead:
    """Record a crop cycle on a field."""
    return await container.cycles.create_cycle(actor, field_id, data)


@router.get(
    "/fields/{field_id}/cycles", response_model=Page[CycleRead], summary="List a field's cycles"
)
async def list_cycles(
    field_id: UUID, actor: ActorDep, page: PageDep, container: ContainerDep
) -> Page[CycleRead]:
    """List the crop cycles of a field the caller may see."""
    return await container.cycles.list_cycles(actor, field_id, page)


@router.post(
    "/cycles/{cycle_id}/void", status_code=status.HTTP_204_NO_CONTENT, summary="Void a crop cycle"
)
async def void_cycle(
    cycle_id: UUID, request: VoidRequest, actor: AgentDep, container: ContainerDep
) -> None:
    """Void a crop cycle with a reason."""
    await container.cycles.void_cycle(actor, cycle_id, request)
