"""Plain values used by the login flow."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from khetsetu_shared.contracts.common import Role


@dataclass(frozen=True)
class LoginState:
    """Failed-login counter and lock expiry of one account."""

    failed_login_count: int
    locked_until: datetime | None


@dataclass(frozen=True)
class LoginRecord:
    """What the login flow needs to know about one account."""

    subject_id: UUID
    role: Role
    secret_hash: str
    state: LoginState
