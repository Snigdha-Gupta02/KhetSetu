"""One page of rows plus the total count, shared by every list query."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from khetsetu_shared.contracts.common import PageRequest
from sqlalchemy import ColumnElement, func, select
from sqlalchemy.ext.asyncio import AsyncSession


async def fetch_page(
    session: AsyncSession,
    model: Any,
    conditions: Sequence[ColumnElement[bool]],
    page: PageRequest,
) -> tuple[list[Any], int]:
    """Return active rows of a model matching the conditions, oldest first, with the total."""
    active = (model.voided_at.is_(None), *conditions)
    query = select(model).where(*active).order_by(model.created_at, model.id)
    count = select(func.count()).select_from(model).where(*active)
    rows = await session.scalars(query.limit(page.limit).offset(page.offset))
    return list(rows), await session.scalar(count) or 0
