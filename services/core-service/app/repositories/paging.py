"""One page of rows plus the total count, shared by every list query."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.ext.asyncio import AsyncSession


async def fetch_page(
    session: AsyncSession,
    model: Any,
    conditions: Sequence[ColumnElement[bool]],
    limit: int,
    offset: int,
) -> tuple[list[Any], int]:
    """Return active rows of a model matching the conditions, oldest first, with the total."""
    active = (model.voided_at.is_(None), *conditions)
    page = select(model).where(*active).order_by(model.created_at, model.id)
    count = select(func.count()).select_from(model).where(*active)
    rows = await session.scalars(page.limit(limit).offset(offset))
    return list(rows), await session.scalar(count) or 0
