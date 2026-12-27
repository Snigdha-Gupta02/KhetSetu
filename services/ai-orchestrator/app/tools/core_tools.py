"""The only operations the AI agents may perform on farm data (NFR-2)."""

from __future__ import annotations

from typing import TypeVar
from uuid import UUID

from khetsetu_shared.contracts.advice import FarmContext
from khetsetu_shared.contracts.common import Actor, Page, Season, Source
from khetsetu_shared.contracts.farm import (
    CycleCreate,
    CycleRead,
    ExpenseCreate,
    ExpenseRead,
    FieldCreate,
    FieldRead,
)
from khetsetu_shared.contracts.master import CropRead
from khetsetu_shared.contracts.people import FarmerRead
from khetsetu_shared.contracts.report import BalanceReport
from khetsetu_shared.contracts.scheme import SchemeRead
from khetsetu_shared.service_http import ServiceHttp
from pydantic import BaseModel

PAGE_SIZE = 100
MAX_PAGES = 10
ModelT = TypeVar("ModelT", bound=BaseModel)

LIST_FARMERS = "list_farmers"
LIST_FIELDS = "list_fields"
LIST_CROPS = "list_crops"
CREATE_EXPENSE = "create_expense"
CREATE_FIELD = "create_field"
CREATE_CROP_CYCLE = "create_crop_cycle"
GET_BALANCE_SHEET = "get_balance_sheet"
GET_FARM_CONTEXT = "get_farm_context"


class CoreTools:
    """Calls the core service as the person who is chatting, marked as CHAT."""

    def __init__(self, service_http: ServiceHttp) -> None:
        """Use the shared transport to the core service."""
        self._http = service_http

    async def list_farmers(self, actor: Actor) -> list[FarmerRead]:
        """List the farmers the person may see."""
        return await self._fetch_all("/farmers", FarmerRead, actor)

    async def list_fields(self, actor: Actor, farmer_id: UUID) -> list[FieldRead]:
        """List a farmer's fields."""
        return await self._fetch_all(f"/farmers/{farmer_id}/fields", FieldRead, actor)

    async def list_crops(self, actor: Actor) -> list[CropRead]:
        """List the crop master list."""
        return await self._fetch_all("/crops", CropRead, actor)

    async def get_balance_sheet(
        self, actor: Actor, farmer_id: UUID, season: Season | None, year: int | None
    ) -> BalanceReport:
        """Fetch the profit and loss that the calculator worked out."""
        params = {
            key: value
            for key, value in {"season": season and season.value, "year": year}.items()
            if value is not None
        }
        path = f"/farmers/{farmer_id}/balance-sheet"
        payload = await self._http.send("GET", path, actor=_as_chat(actor), params=params)
        return BalanceReport.model_validate(payload)

    async def get_farm_context(self, actor: Actor, farmer_id: UUID) -> FarmContext:
        """Fetch a farmer's fields, soil, irrigation and crops, read only."""
        payload = await self._http.send("GET", f"/farmers/{farmer_id}/farm-context", actor=actor)
        return FarmContext.model_validate(payload)

    async def get_scheme(self, actor: Actor, scheme_id: UUID) -> SchemeRead:
        """Fetch a scheme with the text it was read from."""
        payload = await self._http.send("GET", f"/schemes/{scheme_id}", actor=actor)
        return SchemeRead.model_validate(payload)

    async def create_expense(
        self, actor: Actor, farmer_id: UUID, data: ExpenseCreate
    ) -> ExpenseRead:
        """Record an expense."""
        return await self._create(f"/farmers/{farmer_id}/expenses", ExpenseRead, data, actor)

    async def create_field(self, actor: Actor, farmer_id: UUID, data: FieldCreate) -> FieldRead:
        """Record a field."""
        return await self._create(f"/farmers/{farmer_id}/fields", FieldRead, data, actor)

    async def create_crop_cycle(self, actor: Actor, field_id: UUID, data: CycleCreate) -> CycleRead:
        """Record a crop cycle."""
        return await self._create(f"/fields/{field_id}/cycles", CycleRead, data, actor)

    async def _create(
        self, path: str, model: type[ModelT], data: BaseModel, actor: Actor
    ) -> ModelT:
        payload = await self._http.send("POST", path, actor=_as_chat(actor), body=data)
        return model.model_validate(payload)

    async def _fetch_all(self, path: str, model: type[ModelT], actor: Actor) -> list[ModelT]:
        items: list[ModelT] = []
        for page_number in range(MAX_PAGES):
            params = {"limit": PAGE_SIZE, "offset": page_number * PAGE_SIZE}
            payload = await self._http.send("GET", path, actor=_as_chat(actor), params=params)
            page = Page[model].model_validate(payload)
            items.extend(page.items)
            if len(items) >= page.total or not page.items:
                break
        return items


def _as_chat(actor: Actor) -> Actor:
    return actor.model_copy(update={"source": Source.CHAT})
