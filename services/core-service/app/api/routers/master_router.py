"""Internal routes for the crop list and season calendar."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, status
from khetsetu_shared.contracts.common import Page
from khetsetu_shared.contracts.farm import VoidRequest
from khetsetu_shared.contracts.master import CropCreate, CropRead, SeasonCreate, SeasonRead

from app.api.dependencies import ActorDep, ContainerDep, PageDep

router = APIRouter(tags=["master data"])


@router.post(
    "/crops", response_model=CropRead, status_code=status.HTTP_201_CREATED, summary="Add a crop"
)
async def create_crop(data: CropCreate, actor: ActorDep, container: ContainerDep) -> CropRead:
    """Add a crop to the master list (admin only)."""
    return await container.crops.create_crop(actor, data)


@router.get("/crops", response_model=Page[CropRead], summary="List crops")
async def list_crops(actor: ActorDep, page: PageDep, container: ContainerDep) -> Page[CropRead]:
    """List the crop master list."""
    return await container.crops.list_crops(actor, page)


@router.post("/crops/{crop_id}/void", status_code=status.HTTP_204_NO_CONTENT, summary="Void a crop")
async def void_crop(
    crop_id: UUID, request: VoidRequest, actor: ActorDep, container: ContainerDep
) -> None:
    """Void a crop (admin only)."""
    await container.crops.void_crop(actor, crop_id, request)


@router.post(
    "/season-calendar",
    response_model=SeasonRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add a season",
)
async def create_season(data: SeasonCreate, actor: ActorDep, container: ContainerDep) -> SeasonRead:
    """Add a season to the calendar (admin only)."""
    return await container.seasons.create_season(actor, data)


@router.get("/season-calendar", response_model=Page[SeasonRead], summary="List seasons")
async def list_seasons(actor: ActorDep, page: PageDep, container: ContainerDep) -> Page[SeasonRead]:
    """List the season calendar."""
    return await container.seasons.list_seasons(actor, page)


@router.post(
    "/season-calendar/{season_id}/void",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Void a season",
)
async def void_season(
    season_id: UUID, request: VoidRequest, actor: ActorDep, container: ContainerDep
) -> None:
    """Void a calendar entry (admin only)."""
    await container.seasons.void_season(actor, season_id, request)
