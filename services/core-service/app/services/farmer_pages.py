"""Walks through every active farmer one page at a time, for jobs that look at all of them."""

from __future__ import annotations

from collections.abc import AsyncIterator

from khetsetu_shared.contracts.common import PageRequest

from app.repositories.ports import FarmerRecord
from app.repositories.unit_of_work import UnitOfWork

FARMER_PAGE_SIZE = 200


async def farmer_pages(unit_of_work: UnitOfWork) -> AsyncIterator[list[FarmerRecord]]:
    """Yield each page of farmers until all have been seen."""
    offset = 0
    while True:
        page = PageRequest(limit=FARMER_PAGE_SIZE, offset=offset)
        farmers, total = await unit_of_work.farmers.list_farmers(None, page)
        yield farmers
        offset += FARMER_PAGE_SIZE
        if offset >= total:
            return
