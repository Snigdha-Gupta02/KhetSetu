"""What services may rely on from the data layer, without naming ORM classes."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Protocol
from uuid import UUID

from khetsetu_shared.contracts.common import Gender, Language, PageRequest, Role, SocialCategory
from khetsetu_shared.contracts.people import FarmerCreate

from app.domain.login import LoginRecord, LoginState


class UserRecord(Protocol):
    """A stored admin or field agent."""

    id: UUID
    username: str
    role: Role
    created_at: datetime


class FarmerRecord(Protocol):
    """A stored farmer."""

    id: UUID
    agent_id: UUID
    name: str
    district: str
    state: str
    language: Language
    age: int
    gender: Gender
    social_category: SocialCategory
    total_land_acres: Decimal
    annual_income: Decimal | None


class LoginStore(Protocol):
    """Reads and updates the login counters of one kind of account."""

    async def find_login_record(self, identifier: str) -> LoginRecord | None:
        """Return the login data of an active account."""
        ...

    async def lock_login_state(self, subject_id: UUID) -> LoginState:
        """Read the counters and lock the row until the transaction ends."""
        ...

    async def update_login_state(self, subject_id: UUID, state: LoginState) -> None:
        """Store the counters."""
        ...


class UserStore(LoginStore, Protocol):
    """Storage of admins and field agents."""

    async def add_user(
        self, username: str, password_hash: str, role: Role, created_by: UUID | None
    ) -> UserRecord:
        """Insert a user."""
        ...

    async def find_by_id(self, user_id: UUID) -> UserRecord | None:
        """Return the active user with this id."""
        ...

    async def find_by_username(self, username: str) -> UserRecord | None:
        """Return the active user with this username."""
        ...

    async def list_agents(self, page: PageRequest) -> tuple[list[UserRecord], int]:
        """Return one page of field agents and the total."""
        ...


class FarmerStore(LoginStore, Protocol):
    """Storage of farmers."""

    async def add_farmer(
        self, profile: FarmerCreate, pin_hash: str, agent_id: UUID, created_by: UUID
    ) -> FarmerRecord:
        """Insert a farmer."""
        ...

    async def find_by_id(self, farmer_id: UUID) -> FarmerRecord | None:
        """Return the active farmer with this id."""
        ...

    async def find_by_phone(self, phone: str) -> FarmerRecord | None:
        """Return the active farmer with this phone number."""
        ...

    async def list_farmers(
        self, agent_id: UUID | None, page: PageRequest
    ) -> tuple[list[FarmerRecord], int]:
        """Return one page of farmers, optionally only one agent's, and the total."""
        ...

    async def update_agent(self, farmer_id: UUID, agent_id: UUID) -> None:
        """Assign the farmer to a field agent."""
        ...
