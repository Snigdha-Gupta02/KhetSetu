"""Contracts for the farmer chatbot's context and the Ask my field agent button (ADV-2, ADV-4)."""

from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, Field

from khetsetu_shared.contracts.common import CycleStatus, IrrigationSource, Season, SoilType

MAX_QUESTION_LENGTH = 500


class CropUse(BaseModel):
    """A crop grown on a field in a season."""

    crop: str
    season: Season
    year: int
    status: CycleStatus


class FieldContext(BaseModel):
    """A field with what grew on it."""

    name: str
    area_acres: Decimal
    soil: SoilType
    irrigation: IrrigationSource
    cycles: list[CropUse]


class FarmContext(BaseModel):
    """What the chatbot may know about a farmer's own land."""

    farmer_name: str
    state: str
    district: str
    fields: list[FieldContext]


class AskAgentRequest(BaseModel):
    """A question the farmer wants their field agent to answer."""

    question: str = Field(min_length=1, max_length=MAX_QUESTION_LENGTH)
