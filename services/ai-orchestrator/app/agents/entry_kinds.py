"""One handler per kind of record the chat can create (ENT-1, ENT-3, ENT-4, ENT-5)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal
from typing import Any
from uuid import UUID

from khetsetu_shared.contracts.common import Actor
from khetsetu_shared.contracts.farm import CycleCreate, ExpenseCreate, FieldCreate
from pydantic import BaseModel

from app.agents.entry_draft import EntryDraft
from app.agents.name_resolver import pick_by_name
from app.domain.enums import EntryKind
from app.tools import core_tools
from app.tools.core_tools import CoreTools

FARMER_KIND = "farmer"
FIELD_KIND = "field"
CROP_KIND = "crop"
NOT_GIVEN = "no_quantity"


@dataclass(frozen=True)
class ResolvedEntry:
    """A validated entry, ready to summarise and later save."""

    payload: dict[str, Any]
    summary_values: dict[str, str]


class EntryHandler(ABC):
    """Turns a draft into a validated entry and saves it once confirmed."""

    kind: EntryKind
    required: tuple[str, ...]
    summary_key: str
    save_tool: str

    def __init__(self, tools: CoreTools) -> None:
        """Use the listed core tools."""
        self._tools = tools

    @abstractmethod
    async def resolve(
        self, actor: Actor, draft: EntryDraft, used_tools: list[str]
    ) -> ResolvedEntry:
        """Find the records the draft names and validate the entry; note each tool called.

        Raises:
            NeedsAnswer: If a name is unknown or ambiguous.
            ValidationError: If a value is not acceptable.

        """

    @abstractmethod
    async def save(self, actor: Actor, payload: dict[str, Any]) -> None:
        """Create the record through the core service."""

    async def _farmer(
        self, actor: Actor, draft: EntryDraft, used_tools: list[str]
    ) -> tuple[UUID, str]:
        used_tools.append(core_tools.LIST_FARMERS)
        farmers = await self._tools.list_farmers(actor)
        farmer_id = pick_by_name(
            FARMER_KIND, draft.farmer_name or "", [(farmer.id, farmer.name) for farmer in farmers]
        )
        return farmer_id, next(farmer.name for farmer in farmers if farmer.id == farmer_id)

    async def _field(
        self, actor: Actor, farmer_id: UUID, draft: EntryDraft, used_tools: list[str]
    ) -> tuple[UUID, str]:
        used_tools.append(core_tools.LIST_FIELDS)
        fields = await self._tools.list_fields(actor, farmer_id)
        field_id = pick_by_name(
            FIELD_KIND, draft.field_name or "", [(item.id, item.name) for item in fields]
        )
        return field_id, next(item.name for item in fields if item.id == field_id)


class ExpenseHandler(EntryHandler):
    """Records an expense line."""

    kind = EntryKind.EXPENSE
    required = ("farmer_name", "field_name", "category", "item", "amount", "date")
    summary_key = "summary_expense"
    save_tool = core_tools.CREATE_EXPENSE

    async def resolve(
        self, actor: Actor, draft: EntryDraft, used_tools: list[str]
    ) -> ResolvedEntry:
        """Find the farmer and field, then validate the expense."""
        farmer_id, farmer_name = await self._farmer(actor, draft, used_tools)
        field_id, field_name = await self._field(actor, farmer_id, draft, used_tools)
        body = ExpenseCreate(
            category=draft.category,
            item=draft.item,
            quantity=draft.quantity,
            unit=draft.unit,
            amount=draft.amount,
            date=draft.date,
            field_id=field_id,
        )
        quantity = f"{_plain(body.quantity)} {body.unit}" if body.quantity else None
        values = {
            "farmer": farmer_name,
            "field": field_name,
            "category": body.category.value,
            "item": body.item,
            "quantity": quantity or NOT_GIVEN,
            "amount": f"{body.amount:.2f}",
            "date": body.date.isoformat(),
        }
        return ResolvedEntry(_payload(self.kind, farmer_id, body), values)

    async def save(self, actor: Actor, payload: dict[str, Any]) -> None:
        """Create the expense."""
        body = ExpenseCreate.model_validate(payload["body"])
        await self._tools.create_expense(actor, UUID(payload["farmer_id"]), body)


class FieldHandler(EntryHandler):
    """Records a new field."""

    kind = EntryKind.FIELD
    required = ("farmer_name", "field_name", "area_acres", "soil", "irrigation")
    summary_key = "summary_field"
    save_tool = core_tools.CREATE_FIELD

    async def resolve(
        self, actor: Actor, draft: EntryDraft, used_tools: list[str]
    ) -> ResolvedEntry:
        """Find the farmer, then validate the field."""
        farmer_id, farmer_name = await self._farmer(actor, draft, used_tools)
        body = FieldCreate(
            name=draft.field_name,
            area_acres=draft.area_acres,
            soil=draft.soil,
            irrigation=draft.irrigation,
        )
        values = {
            "farmer": farmer_name,
            "field": body.name,
            "area": _plain(body.area_acres),
            "soil": body.soil.value,
            "irrigation": body.irrigation.value,
        }
        return ResolvedEntry(_payload(self.kind, farmer_id, body), values)

    async def save(self, actor: Actor, payload: dict[str, Any]) -> None:
        """Create the field."""
        body = FieldCreate.model_validate(payload["body"])
        await self._tools.create_field(actor, UUID(payload["farmer_id"]), body)


class CropCycleHandler(EntryHandler):
    """Records a crop cycle on a field."""

    kind = EntryKind.CROP_CYCLE
    required = (
        "farmer_name",
        "field_name",
        "crop_name",
        "season",
        "year",
        "sowing_date",
        "area_acres",
    )
    summary_key = "summary_crop_cycle"
    save_tool = core_tools.CREATE_CROP_CYCLE

    async def resolve(
        self, actor: Actor, draft: EntryDraft, used_tools: list[str]
    ) -> ResolvedEntry:
        """Find the farmer, field and crop, then validate the cycle."""
        farmer_id, farmer_name = await self._farmer(actor, draft, used_tools)
        field_id, field_name = await self._field(actor, farmer_id, draft, used_tools)
        used_tools.append(core_tools.LIST_CROPS)
        crops = await self._tools.list_crops(actor)
        crop_id = pick_by_name(
            CROP_KIND, draft.crop_name or "", [(crop.id, crop.name) for crop in crops]
        )
        body = CycleCreate(
            crop_id=crop_id,
            season=draft.season,
            year=draft.year,
            sowing_date=draft.sowing_date,
            area_acres=draft.area_acres,
        )
        values = {
            "farmer": farmer_name,
            "field": field_name,
            "crop": next(crop.name for crop in crops if crop.id == crop_id),
            "season": body.season.value,
            "year": str(body.year),
            "date": body.sowing_date.isoformat(),
            "area": _plain(body.area_acres),
        }
        payload = _payload(self.kind, farmer_id, body) | {"field_id": str(field_id)}
        return ResolvedEntry(payload, values)

    async def save(self, actor: Actor, payload: dict[str, Any]) -> None:
        """Create the crop cycle."""
        body = CycleCreate.model_validate(payload["body"])
        await self._tools.create_crop_cycle(actor, UUID(payload["field_id"]), body)


def _plain(number: Decimal) -> str:
    return format(number.normalize(), "f")


def _payload(kind: EntryKind, farmer_id: UUID, body: BaseModel) -> dict[str, Any]:
    return {"kind": kind.value, "farmer_id": str(farmer_id), "body": body.model_dump(mode="json")}


def build_entry_handlers(tools: CoreTools) -> dict[EntryKind, EntryHandler]:
    """Create one handler per kind of entry."""
    handlers = (ExpenseHandler(tools), FieldHandler(tools), CropCycleHandler(tools))
    return {handler.kind: handler for handler in handlers}
