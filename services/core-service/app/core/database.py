"""Builds the database manager of the core service."""

from __future__ import annotations

from khetsetu_shared.database import DatabaseManager

from app.core.config import CoreSettings
from app.core.constants import SCHEMA_NAME

APPLICATION_NAME = "khetsetu-core"


def build_database(settings: CoreSettings) -> DatabaseManager:
    """Create the manager that serves the core schema."""
    return DatabaseManager(settings, SCHEMA_NAME, APPLICATION_NAME)
