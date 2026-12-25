"""Caps how many calls run at once; extra callers wait briefly, then are turned away."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from khetsetu_shared.errors import CapacityError


class ConcurrencyLimiter:
    """A semaphore with a bounded wait."""

    def __init__(self, limit: int, wait_seconds: float) -> None:
        """Allow ``limit`` callers at once and make others wait at most ``wait_seconds``."""
        self._semaphore = asyncio.Semaphore(limit)
        self._wait_seconds = wait_seconds

    @asynccontextmanager
    async def slot(self) -> AsyncIterator[None]:
        """Hold one slot for the duration of the block.

        Raises:
            CapacityError: If no slot frees up in time.

        """
        try:
            await asyncio.wait_for(self._semaphore.acquire(), self._wait_seconds)
        except TimeoutError as error:
            raise CapacityError("The assistant is busy, please try again shortly") from error
        try:
            yield
        finally:
            self._semaphore.release()
