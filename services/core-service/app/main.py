"""Application factory of the core service."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, Depends, FastAPI
from khetsetu_shared.error_responses import register_exception_handlers
from khetsetu_shared.logging_setup import configure_logging
from khetsetu_shared.middleware import RequestIdMiddleware

from app.api.dependencies import require_internal_key
from app.api.routers import (
    advice_router,
    agent_router,
    auth_router,
    cycle_router,
    expense_router,
    farmer_router,
    field_router,
    income_router,
    master_router,
    notification_router,
    report_router,
    scheme_router,
)
from app.container import ServiceContainer, build_container
from app.core.config import CoreSettings
from app.core.database import build_database

logger = logging.getLogger(__name__)

INTERNAL_PREFIX = "/internal/v1"


def create_app(
    settings: CoreSettings | None = None, container: ServiceContainer | None = None
) -> FastAPI:
    """Create the core service app.

    Args:
        settings: Settings to use; read from the environment when omitted.
        container: Ready-made services, used by tests instead of a database.

    """
    settings = settings or CoreSettings()
    configure_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        database = build_database(settings)
        app.state.container = build_container(settings, database)
        logger.info("Core service started")
        yield
        await database.dispose()

    app = FastAPI(title="KhetSetu core service", lifespan=None if container else lifespan)
    if container is not None:
        app.state.container = container
    app.state.internal_api_key = settings.internal_api_key.get_secret_value()
    internal = APIRouter(prefix=INTERNAL_PREFIX, dependencies=[Depends(require_internal_key)])
    internal.include_router(auth_router.router)
    internal.include_router(agent_router.router)
    for router in (
        farmer_router,
        field_router,
        cycle_router,
        expense_router,
        master_router,
        income_router,
        report_router,
        notification_router,
        scheme_router,
        advice_router,
    ):
        internal.include_router(router.router)
    app.include_router(internal)
    register_exception_handlers(app)
    app.add_middleware(RequestIdMiddleware)
    return app
