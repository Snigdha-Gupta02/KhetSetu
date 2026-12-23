"""Command that creates the first admin: python -m app.cli.seed_admin."""

from __future__ import annotations

import asyncio
import logging

from khetsetu_shared.env import ENV_FILE
from khetsetu_shared.logging_setup import configure_logging
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.config import CoreSettings
from app.core.database import DatabaseManager
from app.core.hasher import PasswordHasher
from app.repositories.unit_of_work import DatabaseUnitOfWork
from app.services.admin_seeder import AdminSeeder

logger = logging.getLogger(__name__)


class SeedSettings(BaseSettings):
    """Credentials of the first admin."""

    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    admin_username: str
    admin_password: SecretStr


async def run() -> None:
    """Create the admin named in the environment."""
    settings = CoreSettings()
    seed = SeedSettings()
    configure_logging(settings.log_level)
    database = DatabaseManager(settings)
    try:
        seeder = AdminSeeder(lambda: DatabaseUnitOfWork(database), PasswordHasher())
        created = await seeder.seed_admin(
            seed.admin_username, seed.admin_password.get_secret_value()
        )
    finally:
        await database.dispose()
    logger.info("Admin created" if created else "Admin already exists")


if __name__ == "__main__":
    asyncio.run(run())
