"""Internal routes for fields."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, status
from khetsetu_shared.contracts.common import Page
from khetsetu_shared.contracts.farm import FieldCreate, FieldRead, VoidRequest

from app.api.dependencies import ActorDep, ContainerDep, PageDep

router = APIRouter(tags=["fields"])


@router.post(
    "/farmers/{farmer_id}/fields",
    response_model=FieldRead,
    status_code=status.HTTP_201_CREATED,
    summary="Record a field",
)
async def create_field(
    farmer_id: UUID, data: FieldCreate, actor: ActorDep, container: ContainerDep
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
    field_id: UUID, request: VoidRequest, actor: ActorDep, container: ContainerDep
) -> None:
    """Void a field with a reason."""
    await container.fields.void_field(actor, field_id, request)
