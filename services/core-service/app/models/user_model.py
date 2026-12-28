"""ORM model of admins and field agents."""

from __future__ import annotations

from khetsetu_shared.contracts.common import Role
from sqlalchemy import Enum, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, LoginGuardMixin, RecordMixin

ROLE_COLUMN_LENGTH = 16
USERNAME_LENGTH = 50
HASH_LENGTH = 255


class User(RecordMixin, LoginGuardMixin, Base):
    """A person who logs in with a username and password."""

    __tablename__ = "users"

    username: Mapped[str] = mapped_column(String(USERNAME_LENGTH), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(HASH_LENGTH), nullable=False)
    role: Mapped[Role] = mapped_column(
        Enum(Role, native_enum=False, length=ROLE_COLUMN_LENGTH), nullable=False
    )
