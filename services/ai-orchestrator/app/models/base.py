"""Base ORM class placing every table in the ai schema."""

from __future__ import annotations

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

from app.core.constants import SCHEMA_NAME


class Base(DeclarativeBase):
    """Declarative base of the ai schema."""

    metadata = MetaData(schema=SCHEMA_NAME)
