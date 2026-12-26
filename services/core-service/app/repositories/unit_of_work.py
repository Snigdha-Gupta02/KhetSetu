"""One database transaction exposing the repositories that share it."""

from __future__ import annotations

from contextlib import AsyncExitStack
from types import TracebackType
from typing import Protocol

from khetsetu_shared.database import DatabaseManager

from app.repositories.audit_repository import AuditRepository
from app.repositories.cycle_repository import CycleRepository
from app.repositories.expense_repository import ExpenseRepository
from app.repositories.farm_ports import (
    AuditStore,
    CycleStore,
    ExpenseStore,
    FieldStore,
    IncomeStore,
    SettingStore,
)
from app.repositories.farmer_repository import FarmerRepository
from app.repositories.field_repository import FieldRepository
from app.repositories.income_repository import IncomeRepository
from app.repositories.master_ports import CropStore, SeasonStore
from app.repositories.master_repositories import CropRepository, SeasonRepository
from app.repositories.match_repository import MatchRepository
from app.repositories.notification_repository import NotificationRepository
from app.repositories.ports import FarmerStore, UserStore
from app.repositories.scheme_ports import MatchStore, NotificationStore, SchemeStore
from app.repositories.scheme_repository import SchemeRepository
from app.repositories.setting_repository import SettingRepository
from app.repositories.user_repository import UserRepository


class UnitOfWork(Protocol):
    """What services need from a transaction."""

    users: UserStore
    farmers: FarmerStore
    fields: FieldStore
    cycles: CycleStore
    expenses: ExpenseStore
    crops: CropStore
    seasons: SeasonStore
    audit: AuditStore
    incomes: IncomeStore
    settings: SettingStore
    notifications: NotificationStore
    schemes: SchemeStore
    matches: MatchStore

    async def __aenter__(self) -> UnitOfWork:
        """Begin the transaction."""
        ...

    async def __aexit__(
        self,
        error_type: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool | None:
        """Commit on success, roll back on error."""
        ...


class DatabaseUnitOfWork:
    """Unit of work backed by the database manager."""

    users: UserRepository
    farmers: FarmerRepository
    fields: FieldRepository
    cycles: CycleRepository
    expenses: ExpenseRepository
    crops: CropRepository
    seasons: SeasonRepository
    audit: AuditRepository
    incomes: IncomeRepository
    settings: SettingRepository
    notifications: NotificationRepository
    schemes: SchemeRepository
    matches: MatchRepository

    def __init__(self, database: DatabaseManager) -> None:
        """Remember the manager that opens sessions."""
        self._database = database
        self._stack = AsyncExitStack()

    async def __aenter__(self) -> DatabaseUnitOfWork:
        """Open a session and build the repositories on it."""
        session = await self._stack.enter_async_context(self._database.session())
        self.users = UserRepository(session)
        self.farmers = FarmerRepository(session)
        self.fields = FieldRepository(session)
        self.cycles = CycleRepository(session)
        self.expenses = ExpenseRepository(session)
        self.crops = CropRepository(session)
        self.seasons = SeasonRepository(session)
        self.audit = AuditRepository(session)
        self.incomes = IncomeRepository(session)
        self.settings = SettingRepository(session)
        self.notifications = NotificationRepository(session)
        self.schemes = SchemeRepository(session)
        self.matches = MatchRepository(session)
        return self

    async def __aexit__(
        self,
        error_type: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool | None:
        """Close the session, committing or rolling back."""
        return await self._stack.__aexit__(error_type, error, traceback)
