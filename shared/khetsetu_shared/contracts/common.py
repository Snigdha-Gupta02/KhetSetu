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


class Source(StrEnum):
    """How a record or action entered the system."""

    CHAT = "CHAT"
    FORM = "FORM"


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


class Season(StrEnum):
    """Indian farming seasons."""

    KHARIF = "KHARIF"
    RABI = "RABI"
    ZAID = "ZAID"


class SoilType(StrEnum):
    """Soil types a field can have."""

    SANDY = "SANDY"
    LOAMY = "LOAMY"
    CLAY = "CLAY"
    SILT = "SILT"
    BLACK = "BLACK"
    RED = "RED"
    ALLUVIAL = "ALLUVIAL"
    OTHER = "OTHER"


class IrrigationSource(StrEnum):
    """Where a field gets its water."""

    RAINFED = "RAINFED"
    CANAL = "CANAL"
    BOREWELL = "BOREWELL"
    WELL = "WELL"
    TANK = "TANK"
    DRIP = "DRIP"
    OTHER = "OTHER"


class WaterNeed(StrEnum):
    """How much water a crop needs."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class ExpenseCategory(StrEnum):
    """Kinds of cost a farmer records (ENT-5)."""

    SEED = "SEED"
    FERTILISER = "FERTILISER"
    PESTICIDE = "PESTICIDE"
    LABOUR = "LABOUR"
    MACHINERY = "MACHINERY"
    IRRIGATION = "IRRIGATION"
    OTHER = "OTHER"


class IncomeType(StrEnum):
    """Where money received came from."""

    SALE = "SALE"
    SUBSIDY = "SUBSIDY"
    OTHER = "OTHER"


class GeneralCostMode(StrEnum):
    """How expenses that belong to no field are shown (BAL-5)."""

    GENERAL = "GENERAL"
    SPLIT_BY_AREA = "SPLIT_BY_AREA"


class ProfitResult(StrEnum):
    """Whether money was made, lost or neither."""

    PROFIT = "PROFIT"
    LOSS = "LOSS"
    BREAK_EVEN = "BREAK_EVEN"


class CycleStatus(StrEnum):
    """State of a crop cycle."""

    ACTIVE = "ACTIVE"
    COMPLETED = "COMPLETED"


class SchemeLevel(StrEnum):
    """Who runs a scheme."""

    CENTRAL = "CENTRAL"
    STATE = "STATE"


class SchemeStatus(StrEnum):
    """Where a scheme is in its life (SCH-3)."""

    DRAFT = "DRAFT"
    APPROVED = "APPROVED"
    CLOSED = "CLOSED"


class MatchResult(StrEnum):
    """Whether a farmer qualifies for a scheme (SCH-4)."""

    ELIGIBLE = "ELIGIBLE"
    MAYBE = "MAYBE"
    NOT_ELIGIBLE = "NOT_ELIGIBLE"


class MatchResponse(StrEnum):
    """What came of a match for a farmer (SCH-8)."""

    APPLIED = "APPLIED"
    NOT_INTERESTED = "NOT_INTERESTED"


class NotificationType(StrEnum):
    """Kinds of notification (NTF-4)."""

    SEASON_REMINDER = "SEASON_REMINDER"
    SCHEME_MATCH = "SCHEME_MATCH"
    AGENT_TASK = "AGENT_TASK"


class NotificationStatus(StrEnum):
    """Whether a notification was opened (NTF-7)."""

    UNREAD = "UNREAD"
    READ = "READ"


class Actor(BaseModel):
    """The verified person behind a request."""

    model_config = ConfigDict(frozen=True)

    id: UUID
    role: Role
    source: Source = Source.FORM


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
