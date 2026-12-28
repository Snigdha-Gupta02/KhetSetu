"""Crop list and season calendar calls to the core service."""

from __future__ import annotations

from uuid import UUID

from khetsetu_shared.contracts.common import Actor, Page, PageRequest
from khetsetu_shared.contracts.farm import VoidRequest
from khetsetu_shared.contracts.master import CropCreate, CropRead, SeasonCreate, SeasonRead
from khetsetu_shared.service_http import ServiceHttp


class CropClient:
    """Maintains the crop list on behalf of an actor."""

    def __init__(self, core_http: ServiceHttp) -> None:
        """Use the shared transport."""
        self._core_http = core_http

    async def create_crop(self, actor: Actor, data: CropCreate) -> CropRead:
        """Add a crop."""
        return CropRead.model_validate(await self._core_http.post("/crops", actor=actor, body=data))

    async def list_crops(self, actor: Actor, page: PageRequest) -> Page[CropRead]:
        """List crops."""
        payload = await self._core_http.get("/crops", actor=actor, params=page.model_dump())
        return Page[CropRead].model_validate(payload)

    async def void_crop(self, actor: Actor, crop_id: UUID, request: VoidRequest) -> None:
        """Void a crop."""
        await self._core_http.post(f"/crops/{crop_id}/void", actor=actor, body=request)


class SeasonClient:
    """Maintains the season calendar on behalf of an actor."""

    def __init__(self, core_http: ServiceHttp) -> None:
        """Use the shared transport."""
        self._core_http = core_http

    async def create_season(self, actor: Actor, data: SeasonCreate) -> SeasonRead:
        """Add a season."""
        return SeasonRead.model_validate(
            await self._core_http.post("/season-calendar", actor=actor, body=data)
        )

    async def list_seasons(self, actor: Actor, page: PageRequest) -> Page[SeasonRead]:
        """List the season calendar."""
        payload = await self._core_http.get(
            "/season-calendar", actor=actor, params=page.model_dump()
        )
        return Page[SeasonRead].model_validate(payload)

    async def void_season(self, actor: Actor, season_id: UUID, request: VoidRequest) -> None:
        """Void a calendar entry."""
        path = f"/season-calendar/{season_id}/void"
        await self._core_http.post(path, actor=actor, body=request)
