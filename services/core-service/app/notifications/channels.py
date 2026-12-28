"""Delivery channels behind one interface (NTF-2, NTF-3)."""

from __future__ import annotations

import logging
import sys
from typing import Protocol

from khetsetu_shared.contracts.notification import NotificationRead

logger = logging.getLogger(__name__)


class NotificationChannel(Protocol):
    """Anything that can pass a stored notification on, such as the console, SMS or WhatsApp."""

    async def deliver(self, notification: NotificationRead) -> None:
        """Send the notification to the person."""
        ...


class ConsoleChannel:
    """Writes each notification to the console for development and demos."""

    async def deliver(self, notification: NotificationRead) -> None:
        """Write the notification as one block, replacing letters the console cannot show."""
        encoding = sys.stdout.encoding or "utf-8"
        block = f"[{notification.type}] {notification.title}\n{notification.body}\n"
        sys.stdout.write(block.encode(encoding, errors="replace").decode(encoding))
        sys.stdout.flush()
