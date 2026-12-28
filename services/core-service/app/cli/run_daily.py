"""Command that runs the daily jobs once: python -m app.cli.run_daily."""

from __future__ import annotations

import asyncio

from khetsetu_shared.logging_setup import configure_logging

from app.container import build_container
from app.core.config import CoreSettings
from app.core.database import build_database


async def run() -> None:
    """Send due season reminders and re-check farmers against live schemes."""
    settings = CoreSettings()
    configure_logging(settings.log_level)
    database = build_database(settings)
    try:
        await build_container(settings, database).daily.run()
    finally:
        await database.dispose()


if __name__ == "__main__":
    asyncio.run(run())
