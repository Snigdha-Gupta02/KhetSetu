"""Enums and models used by many contracts."""

from __future__ import annotations

from enum import StrEnum
from typing import Generic, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

ItemT = TypeVar("ItemT")
DEFAULT_PAGE_SIZE = 20


class Role(StrEnum):
    """What a logged-in person is allowed to do."""

    ADMIN = "ADMIN"
    AGENT = "AGENT"
    FARMER = "FARMER"


class Language(StrEnum):
    """Languages a farmer can receive messages in."""

    EN = "EN"
    HI = "HI"


class Gender(StrEnum):
    """Gender values recorded on a farmer profile."""

    MALE = "MALE"
    FEMALE = "FEMALE"
    OTHER = "OTHER"


class SocialCategory(StrEnum):
    """Social category values used by scheme rules."""

    GENERAL = "GENERAL"
    OBC = "OBC"
    SC = "SC"
    ST = "ST"


class LandOwnership(StrEnum):
    """How the farmer holds the land."""

    OWNED = "OWNED"
    LEASED = "LEASED"
    SHARECROPPER = "SHARECROPPER"


class Actor(BaseModel):
    """The verified person behind a request."""

    model_config = ConfigDict(frozen=True)

    id: UUID
    role: Role


class PageRequest(BaseModel):
    """Paging values of a list request."""

    limit: int = Field(default=DEFAULT_PAGE_SIZE, ge=1)
    offset: int = Field(default=0, ge=0)


class Page(BaseModel, Generic[ItemT]):
    """One page of a list response."""

    items: list[ItemT]
    total: int
    limit: int
    offset: int
