"""Login contracts."""

from __future__ import annotations

from pydantic import BaseModel, Field

from khetsetu_shared.contracts.common import Role

MIN_USERNAME_LENGTH = 3
MAX_USERNAME_LENGTH = 50
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128
PHONE_PATTERN = r"^\d{10}$"
PIN_PATTERN = r"^\d{4,6}$"


class StaffLoginRequest(BaseModel):
    """Username and password of an admin or field agent."""

    username: str = Field(min_length=1, max_length=MAX_USERNAME_LENGTH)
    password: str = Field(min_length=1, max_length=MAX_PASSWORD_LENGTH)


class FarmerLoginRequest(BaseModel):
    """Phone number and PIN of a farmer."""

    phone: str = Field(pattern=PHONE_PATTERN)
    pin: str = Field(pattern=PIN_PATTERN)


class TokenResponse(BaseModel):
    """Access token returned after a successful login."""

    access_token: str
    token_type: str = "bearer"  # noqa: S105
    expires_in: int
    role: Role
