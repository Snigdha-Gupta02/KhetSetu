"""What the model extracts from a data entry conversation."""

from __future__ import annotations

from pydantic import BaseModel, Field


class EntryDraft(BaseModel):
    """Every value the person stated; anything not stated stays empty."""

    kind: str | None = Field(default=None, description="EXPENSE, FIELD or CROP_CYCLE")
    farmer_name: str | None = None
    field_name: str | None = None
    crop_name: str | None = None
    category: str | None = None
    item: str | None = None
    quantity: float | None = None
    unit: str | None = None
    amount: float | None = None
    date: str | None = Field(default=None, description="YYYY-MM-DD")
    area_acres: float | None = None
    soil: str | None = None
    irrigation: str | None = None
    season: str | None = None
    year: int | None = None
    sowing_date: str | None = Field(default=None, description="YYYY-MM-DD")


class IntentResult(BaseModel):
    """The supervisor's reading of a message."""

    intent: str
