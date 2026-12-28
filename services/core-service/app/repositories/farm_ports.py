"""What services may rely on from the fields, cycles and expenses data layer."""

from __future__ import annotations

from decimal import Decimal
from typing import Protocol
from uuid import UUID

from khetsetu_shared.contracts.common import Actor
from khetsetu_shared.contracts.farm import CycleCreate, ExpenseCreate, FieldCreate


class FieldRecord(Protocol):
    """A stored field."""

    id: UUID
    farmer_id: UUID
    area_acres: Decimal


class CycleRecord(Protocol):
    """A stored crop cycle."""

    id: UUID
    field_id: UUID
    area_acres: Decimal


class ExpenseRecord(Protocol):
    """A stored expense."""

    id: UUID
    farmer_id: UUID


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
        self, farmer_id: UUID, limit: int, offset: int
    ) -> tuple[list[FieldRecord], int]:
        """Return one page of the farmer's fields and the total."""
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
        self, field_id: UUID, limit: int, offset: int
    ) -> tuple[list[CycleRecord], int]:
        """Return one page of the field's crop cycles and the total."""
        ...

    async def count_active_for_field(self, field_id: UUID) -> int:
        """Count the field's active crop cycles."""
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
        self, farmer_id: UUID, limit: int, offset: int
    ) -> tuple[list[ExpenseRecord], int]:
        """Return one page of the farmer's expenses and the total."""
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
