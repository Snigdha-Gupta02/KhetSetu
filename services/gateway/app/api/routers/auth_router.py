"""Login and identity routes."""

from __future__ import annotations

from fastapi import APIRouter
from khetsetu_shared.contracts.auth import FarmerLoginRequest, StaffLoginRequest, TokenResponse
from khetsetu_shared.contracts.common import Actor

from app.api.dependencies import ActorDep, ContainerDep

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse, summary="Log in as admin or field agent")
async def login_staff(request: StaffLoginRequest, container: ContainerDep) -> TokenResponse:
    """Exchange username and password for an access token."""
    return await container.auth.login_staff(request)


@router.post("/farmer-login", response_model=TokenResponse, summary="Log in as a farmer")
async def login_farmer(request: FarmerLoginRequest, container: ContainerDep) -> TokenResponse:
    """Exchange phone number and PIN for an access token."""
    return await container.auth.login_farmer(request)


@router.get("/me", response_model=Actor, summary="Show the logged-in person")
async def read_current_actor(actor: ActorDep) -> Actor:
    """Return the identity in the access token."""
    return actor
