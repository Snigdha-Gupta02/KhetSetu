"""Builds the database manager of the AI orchestrator."""

from __future__ import annotations

from khetsetu_shared.database import DatabaseManager

from app.core.config import AiSettings
from app.core.constants import SCHEMA_NAME

APPLICATION_NAME = "khetsetu-ai"


def build_database(settings: AiSettings) -> DatabaseManager:
    """Create the manager that serves the ai schema."""
    return DatabaseManager(settings, SCHEMA_NAME, APPLICATION_NAME)
