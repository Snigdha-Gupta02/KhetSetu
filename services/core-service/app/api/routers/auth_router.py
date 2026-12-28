"""Internal login verification routes."""

from __future__ import annotations

from fastapi import APIRouter
from khetsetu_shared.contracts.auth import FarmerLoginRequest, StaffLoginRequest
from khetsetu_shared.contracts.common import Actor

from app.api.dependencies import ContainerDep

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/staff", response_model=Actor, summary="Verify an admin or field agent")
async def verify_staff(request: StaffLoginRequest, container: ContainerDep) -> Actor:
    """Check username and password."""
    return await container.auth.authenticate_staff(request.username, request.password)


@router.post("/farmer", response_model=Actor, summary="Verify a farmer")
async def verify_farmer(request: FarmerLoginRequest, container: ContainerDep) -> Actor:
    """Check phone number and PIN."""
    return await container.auth.authenticate_farmer(request.phone, request.pin)
