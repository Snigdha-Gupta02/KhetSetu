"""Field agent actions: farmers and their farm records."""

from __future__ import annotations

from uuid import UUID

from khetsetu_shared.contracts.common import Page
from khetsetu_shared.contracts.farm import (
    CycleCreate,
    CycleRead,
    ExpenseCreate,
    ExpenseRead,
    FieldCreate,
    FieldRead,
)
from khetsetu_shared.contracts.master import CropRead
from khetsetu_shared.contracts.people import FarmerCreate, FarmerRead

from app.controllers.base_controller import SessionController
from app.controllers.outcome import Outcome, run_save


class AgentController(SessionController):
    """Records farmers, fields, crop cycles and expenses."""

    def list_farmers(self) -> Page[FarmerRead]:
        """List the agent's farmers."""
        return self._farm_api.list_farmers(self._token())

    def list_crops(self) -> Page[CropRead]:
        """List crops to choose from."""
        return self._farm_api.list_crops(self._token())

    def list_fields(self, farmer_id: UUID) -> Page[FieldRead]:
        """List a farmer's fields."""
        return self._farm_api.list_fields(self._token(), farmer_id)

    def list_cycles(self, field_id: UUID) -> Page[CycleRead]:
        """List a field's crop cycles."""
        return self._farm_api.list_cycles(self._token(), field_id)

    def list_expenses(self, farmer_id: UUID) -> Page[ExpenseRead]:
        """List a farmer's expenses."""
        return self._farm_api.list_expenses(self._token(), farmer_id)

    def create_farmer(self, values: dict) -> Outcome:
        """Create a farmer profile."""
        return run_save(lambda: self._farm_api.create_farmer(self._token(), FarmerCreate(**values)))

    def create_field(self, farmer_id: UUID, values: dict) -> Outcome:
        """Record a field."""
        return run_save(
            lambda: self._farm_api.create_field(self._token(), farmer_id, FieldCreate(**values))
        )

    def create_cycle(self, field_id: UUID, values: dict) -> Outcome:
        """Record a crop cycle."""
        return run_save(
            lambda: self._farm_api.create_cycle(self._token(), field_id, CycleCreate(**values))
        )

    def create_expense(self, farmer_id: UUID, values: dict) -> Outcome:
        """Record an expense."""
        return run_save(
            lambda: self._farm_api.create_expense(self._token(), farmer_id, ExpenseCreate(**values))
        )

    def void_field(self, field_id: UUID, reason: str) -> Outcome:
        """Void a field."""
        return run_save(lambda: self._farm_api.void_field(self._token(), field_id, reason))

    def void_cycle(self, cycle_id: UUID, reason: str) -> Outcome:
        """Void a crop cycle."""
        return run_save(lambda: self._farm_api.void_cycle(self._token(), cycle_id, reason))

    def void_expense(self, expense_id: UUID, reason: str) -> Outcome:
        """Void an expense."""
        return run_save(lambda: self._farm_api.void_expense(self._token(), expense_id, reason))
