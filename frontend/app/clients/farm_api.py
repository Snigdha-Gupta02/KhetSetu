"""Typed calls for people, farm records and master data."""

from __future__ import annotations

from typing import TypeVar
from uuid import UUID

from khetsetu_shared.contracts.common import Page
from khetsetu_shared.contracts.farm import (
    CycleCreate,
    CycleRead,
    ExpenseCreate,
    ExpenseRead,
    FieldCreate,
    FieldRead,
    VoidRequest,
)
from khetsetu_shared.contracts.master import CropCreate, CropRead, SeasonCreate, SeasonRead
from khetsetu_shared.contracts.people import (
    AgentCreate,
    AgentRead,
    FarmerAssign,
    FarmerCreate,
    FarmerRead,
)
from pydantic import BaseModel

from app.clients.api_client import ApiClient

PAGE_LIMIT = 100
ModelT = TypeVar("ModelT", bound=BaseModel)

AGENTS = "/api/v1/agents"
FARMERS = "/api/v1/farmers"
CROPS = "/api/v1/crops"
SEASONS = "/api/v1/season-calendar"
FIELDS = "/api/v1/fields"
CYCLES = "/api/v1/cycles"
EXPENSES = "/api/v1/expenses"


class FarmApi:
    """Gateway resources that need a logged-in token."""

    def __init__(self, api_client: ApiClient) -> None:
        """Use the shared gateway client."""
        self._api = api_client

    def create_agent(self, token: str, data: AgentCreate) -> AgentRead:
        """Create a field agent."""
        return self._create(AGENTS, AgentRead, data, token)

    def list_agents(self, token: str) -> Page[AgentRead]:
        """List field agents."""
        return self._list(AGENTS, AgentRead, token)

    def create_farmer(self, token: str, data: FarmerCreate) -> FarmerRead:
        """Create a farmer profile."""
        return self._create(FARMERS, FarmerRead, data, token)

    def list_farmers(self, token: str) -> Page[FarmerRead]:
        """List the farmers the caller may see."""
        return self._list(FARMERS, FarmerRead, token)

    def assign_farmer(self, token: str, farmer_id: UUID, data: FarmerAssign) -> FarmerRead:
        """Assign a farmer to a field agent."""
        payload = self._api.call(
            "PUT",
            f"{FARMERS}/{farmer_id}/agent",
            body=data.model_dump(mode="json"),
            access_token=token,
        )
        return FarmerRead.model_validate(payload)

    def create_field(self, token: str, farmer_id: UUID, data: FieldCreate) -> FieldRead:
        """Record a field."""
        return self._create(f"{FARMERS}/{farmer_id}/fields", FieldRead, data, token)

    def list_fields(self, token: str, farmer_id: UUID) -> Page[FieldRead]:
        """List a farmer's fields."""
        return self._list(f"{FARMERS}/{farmer_id}/fields", FieldRead, token)

    def create_cycle(self, token: str, field_id: UUID, data: CycleCreate) -> CycleRead:
        """Record a crop cycle."""
        return self._create(f"{FIELDS}/{field_id}/cycles", CycleRead, data, token)

    def list_cycles(self, token: str, field_id: UUID) -> Page[CycleRead]:
        """List a field's crop cycles."""
        return self._list(f"{FIELDS}/{field_id}/cycles", CycleRead, token)

    def create_expense(self, token: str, farmer_id: UUID, data: ExpenseCreate) -> ExpenseRead:
        """Record an expense."""
        return self._create(f"{FARMERS}/{farmer_id}/expenses", ExpenseRead, data, token)

    def list_expenses(self, token: str, farmer_id: UUID) -> Page[ExpenseRead]:
        """List a farmer's expenses."""
        return self._list(f"{FARMERS}/{farmer_id}/expenses", ExpenseRead, token)

    def create_crop(self, token: str, data: CropCreate) -> CropRead:
        """Add a crop."""
        return self._create(CROPS, CropRead, data, token)

    def list_crops(self, token: str) -> Page[CropRead]:
        """List crops."""
        return self._list(CROPS, CropRead, token)

    def create_season(self, token: str, data: SeasonCreate) -> SeasonRead:
        """Add a season."""
        return self._create(SEASONS, SeasonRead, data, token)

    def list_seasons(self, token: str) -> Page[SeasonRead]:
        """List the season calendar."""
        return self._list(SEASONS, SeasonRead, token)

    def void_field(self, token: str, record_id: UUID, reason: str) -> None:
        """Void a field."""
        self._void(FIELDS, record_id, reason, token)

    def void_cycle(self, token: str, record_id: UUID, reason: str) -> None:
        """Void a crop cycle."""
        self._void(CYCLES, record_id, reason, token)

    def void_expense(self, token: str, record_id: UUID, reason: str) -> None:
        """Void an expense."""
        self._void(EXPENSES, record_id, reason, token)

    def void_crop(self, token: str, record_id: UUID, reason: str) -> None:
        """Void a crop."""
        self._void(CROPS, record_id, reason, token)

    def void_season(self, token: str, record_id: UUID, reason: str) -> None:
        """Void a season."""
        self._void(SEASONS, record_id, reason, token)

    def _create(self, path: str, model: type[ModelT], data: BaseModel, token: str) -> ModelT:
        payload = self._api.call(
            "POST", path, body=data.model_dump(mode="json"), access_token=token
        )
        return model.model_validate(payload)

    def _list(self, path: str, model: type[ModelT], token: str) -> Page[ModelT]:
        payload = self._api.call("GET", path, params={"limit": PAGE_LIMIT}, access_token=token)
        return Page[model].model_validate(payload)

    def _void(self, collection: str, record_id: UUID, reason: str, token: str) -> None:
        body = VoidRequest(reason=reason).model_dump()
        self._api.call("POST", f"{collection}/{record_id}/void", body=body, access_token=token)
