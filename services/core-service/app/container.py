"""Builds the services once and holds them for the application."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

from app.core.config import CoreSettings
from app.core.database import DatabaseManager
from app.core.hasher import PasswordHasher
from app.repositories.unit_of_work import DatabaseUnitOfWork
from app.services.auth_service import AuthService
from app.services.farmer_access import FarmerAccessPolicy
from app.services.farmer_service import FarmerService
from app.services.lockout_policy import LockoutPolicy
from app.services.user_service import UserService


@dataclass(frozen=True)
class ServiceContainer:
    """The services the API routes use."""

    auth: AuthService
    users: UserService
    farmers: FarmerService


def build_container(settings: CoreSettings, database: DatabaseManager) -> ServiceContainer:
    """Wire the real services from settings and a database manager."""
    hasher = PasswordHasher()

    def unit_of_work_factory() -> DatabaseUnitOfWork:
        return DatabaseUnitOfWork(database)

    policy = LockoutPolicy(settings.max_failed_logins, timedelta(minutes=settings.lockout_minutes))
    return ServiceContainer(
        auth=AuthService(unit_of_work_factory, hasher, policy),
        users=UserService(unit_of_work_factory, hasher, settings.max_page_size),
        farmers=FarmerService(
            unit_of_work_factory, hasher, FarmerAccessPolicy(), settings.max_page_size
        ),
    )
