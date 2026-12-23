"""Farmer routes."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, status
from khetsetu_shared.contracts.common import Page
from khetsetu_shared.contracts.people import FarmerAssign, FarmerCreate, FarmerRead

from app.api.dependencies import ActorDep, AdminDep, AgentDep, ContainerDep, PageDep, StaffDep

router = APIRouter(prefix="/farmers", tags=["farmers"])


@router.post(
    "",
    response_model=FarmerRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a farmer",
)
async def create_farmer(
    profile: FarmerCreate, actor: AgentDep, container: ContainerDep
) -> FarmerRead:
    """Record a farmer for the logged-in field agent."""
    return await container.farmers.create_farmer(actor, profile)


@router.get("", response_model=Page[FarmerRead], summary="List farmers")
async def list_farmers(actor: StaffDep, page: PageDep, container: ContainerDep) -> Page[FarmerRead]:
    """List farmers: all for an admin, assigned ones for an agent."""
    return await container.farmers.list_farmers(actor, page)


@router.get("/{farmer_id}", response_model=FarmerRead, summary="Get a farmer")
async def get_farmer(farmer_id: UUID, actor: ActorDep, container: ContainerDep) -> FarmerRead:
    """Return one farmer the caller may see."""
    return await container.farmers.get_farmer(actor, farmer_id)


@router.put("/{farmer_id}/agent", response_model=FarmerRead, summary="Assign a farmer to an agent")
async def assign_agent(
    farmer_id: UUID, assignment: FarmerAssign, actor: AdminDep, container: ContainerDep
) -> FarmerRead:
    """Assign or reassign a farmer to a field agent."""
    return await container.farmers.assign_agent(actor, farmer_id, assignment)
