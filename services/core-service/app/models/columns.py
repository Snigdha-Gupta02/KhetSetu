"""Column helpers shared by the models."""

from __future__ import annotations

from enum import Enum as PythonEnum

from sqlalchemy import Enum

ENUM_LENGTH = 16
HASH_LENGTH = 255


def enum_column(enum_class: type[PythonEnum]) -> Enum:
    """Store an enum as a short string with a check on allowed values."""
    return Enum(enum_class, native_enum=False, length=ENUM_LENGTH)
