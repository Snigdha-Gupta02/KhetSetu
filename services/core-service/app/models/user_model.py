"""ORM model of admins and field agents."""

from __future__ import annotations

from khetsetu_shared.contracts.common import Role
from khetsetu_shared.database import enum_column
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, LoginGuardMixin, RecordMixin
from app.models.columns import HASH_LENGTH

USERNAME_LENGTH = 50


class User(RecordMixin, LoginGuardMixin, Base):
    """A person who logs in with a username and password."""

    __tablename__ = "users"

    username: Mapped[str] = mapped_column(String(USERNAME_LENGTH), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(HASH_LENGTH), nullable=False)
    role: Mapped[Role] = mapped_column(enum_column(Role), nullable=False)
