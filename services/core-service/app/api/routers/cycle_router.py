"""Internal routes for crop cycles."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, status
from khetsetu_shared.contracts.common import Page
from khetsetu_shared.contracts.farm import CycleCreate, CycleRead, VoidRequest

from app.api.dependencies import ActorDep, ContainerDep, PageDep

router = APIRouter(tags=["crop cycles"])


@router.post(
    "/fields/{field_id}/cycles",
    response_model=CycleRead,
    status_code=status.HTTP_201_CREATED,
    summary="Record a crop cycle",
)
async def create_cycle(
    field_id: UUID, data: CycleCreate, actor: ActorDep, container: ContainerDep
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
    cycle_id: UUID, request: VoidRequest, actor: ActorDep, container: ContainerDep
) -> None:
    """Void a crop cycle with a reason."""
    await container.cycles.void_cycle(actor, cycle_id, request)
