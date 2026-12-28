"""What services may rely on from the fields, cycles and expenses data layer."""

from __future__ import annotations

from decimal import Decimal
from typing import Protocol
from uuid import UUID

from khetsetu_shared.contracts.common import (
    Actor,
    CycleStatus,
    IrrigationSource,
    PageRequest,
    Season,
    SoilType,
)
from khetsetu_shared.contracts.farm import CycleCreate, ExpenseCreate, FieldCreate
from khetsetu_shared.contracts.income import IncomeCreate


class FieldRecord(Protocol):
    """A stored field."""

    id: UUID
    farmer_id: UUID
    name: str
    area_acres: Decimal
    soil: SoilType
    irrigation: IrrigationSource


class CycleRecord(Protocol):
    """A stored crop cycle."""

    id: UUID
    field_id: UUID
    crop_id: UUID
    season: Season
    year: int
    area_acres: Decimal
    status: CycleStatus


class ExpenseRecord(Protocol):
    """A stored expense."""

    id: UUID
    farmer_id: UUID
    field_id: UUID | None
    cycle_id: UUID | None
    amount: Decimal


class IncomeRecord(Protocol):
    """A stored income."""

    id: UUID
    farmer_id: UUID
    cycle_id: UUID | None
    crop_id: UUID | None
    amount: Decimal


class AuditStore(Protocol):
    """Storage of the audit log."""

    async def record_creation(self, actor: Actor, entity: str, entity_id: UUID) -> None:
        """Log that the actor created a record."""
        ...


class FieldStore(Protocol):
    """Storage of fields."""

    async def add_field(self, farmer_id: UUID, data: FieldCreate, created_by: UUID) -> FieldRecord:
        """Insert a field."""
        ...

    async def find_by_id(self, field_id: UUID) -> FieldRecord | None:
        """Return the active field with this id."""
        ...

    async def find_by_name(self, farmer_id: UUID, name: str) -> FieldRecord | None:
        """Return the farmer's active field with this name."""
        ...

    async def list_for_farmer(
        self, farmer_id: UUID, page: PageRequest
    ) -> tuple[list[FieldRecord], int]:
        """Return one page of the farmer's fields and the total."""
        ...

    async def all_for_farmer(self, farmer_id: UUID) -> list[FieldRecord]:
        """Return every active field of the farmer."""
        ...

    async def total_area(self, farmer_id: UUID) -> Decimal:
        """Return the summed area of the farmer's active fields."""
        ...

    async def void(self, field_id: UUID, reason: str) -> None:
        """Void the field."""
        ...


class CycleStore(Protocol):
    """Storage of crop cycles."""

    async def add_cycle(self, field_id: UUID, data: CycleCreate, created_by: UUID) -> CycleRecord:
        """Insert a crop cycle."""
        ...

    async def find_by_id(self, cycle_id: UUID) -> CycleRecord | None:
        """Return the active crop cycle with this id."""
        ...

    async def list_for_field(
        self, field_id: UUID, page: PageRequest
    ) -> tuple[list[CycleRecord], int]:
        """Return one page of the field's crop cycles and the total."""
        ...

    async def all_for_farmer(self, farmer_id: UUID) -> list[CycleRecord]:
        """Return every active crop cycle of the farmer."""
        ...

    async def count_active_for_field(self, field_id: UUID) -> int:
        """Count the field's active crop cycles."""
        ...

    async def crop_names_for_farmers(self, farmer_ids: list[UUID]) -> dict[UUID, set[str]]:
        """Return the names of the crops on each farmer's active crop cycles."""
        ...

    async def void(self, cycle_id: UUID, reason: str) -> None:
        """Void the crop cycle."""
        ...


class ExpenseStore(Protocol):
    """Storage of expenses."""

    async def add_expense(
        self, farmer_id: UUID, data: ExpenseCreate, created_by: UUID
    ) -> ExpenseRecord:
        """Insert an expense."""
        ...

    async def find_by_id(self, expense_id: UUID) -> ExpenseRecord | None:
        """Return the active expense with this id."""
        ...

    async def list_for_farmer(
        self, farmer_id: UUID, page: PageRequest
    ) -> tuple[list[ExpenseRecord], int]:
        """Return one page of the farmer's expenses and the total."""
        ...

    async def all_for_farmer(self, farmer_id: UUID) -> list[ExpenseRecord]:
        """Return every active expense of the farmer."""
        ...

    async def has_duplicate(self, farmer_id: UUID, data: ExpenseCreate) -> bool:
        """Return True if the same farmer, category, amount and date already exist."""
        ...

    async def count_active_for_field(self, field_id: UUID) -> int:
        """Count active expenses recorded against the field."""
        ...

    async def count_active_for_cycle(self, cycle_id: UUID) -> int:
        """Count active expenses recorded against the crop cycle."""
        ...

    async def void(self, expense_id: UUID, reason: str) -> None:
        """Void the expense."""
        ...


class IncomeStore(Protocol):
    """Storage of incomes."""

    async def add_income(
        self, farmer_id: UUID, data: IncomeCreate, amount: Decimal, created_by: UUID
    ) -> IncomeRecord:
        """Insert an income with its calculated amount."""
        ...

    async def find_by_id(self, income_id: UUID) -> IncomeRecord | None:
        """Return the active income with this id."""
        ...

    async def list_for_farmer(
        self, farmer_id: UUID, page: PageRequest
    ) -> tuple[list[IncomeRecord], int]:
        """Return one page of the farmer's incomes and the total."""
        ...

    async def all_for_farmer(self, farmer_id: UUID) -> list[IncomeRecord]:
        """Return every active income of the farmer."""
        ...

    async def count_active_for_cycle(self, cycle_id: UUID) -> int:
        """Count active incomes recorded against the crop cycle."""
        ...

    async def void(self, income_id: UUID, reason: str) -> None:
        """Void the income."""
        ...


class SettingStore(Protocol):
    """Storage of application settings."""

    async def get(self, key: str) -> str | None:
        """Return the value of a setting, or None."""
        ...

    async def set(self, key: str, value: str, updated_by: UUID) -> None:
        """Create or change a setting."""
        ...
