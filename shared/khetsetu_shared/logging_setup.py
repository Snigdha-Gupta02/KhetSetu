"""One-time logging configuration with the request id on every line."""

from __future__ import annotations

import logging

from khetsetu_shared.request_context import get_request_id

LOG_FORMAT = "%(asctime)s %(levelname)s [%(request_id)s] %(name)s: %(message)s"


class RequestIdFilter(logging.Filter):
    """Adds the current request id to each log record."""

    def filter(self, record: logging.LogRecord) -> bool:
        """Attach the request id and keep the record."""
        record.request_id = get_request_id()
        return True


def configure_logging(level_name: str) -> None:
    """Configure the root logger once for a service."""
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter(LOG_FORMAT))
    handler.addFilter(RequestIdFilter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level_name.upper())
