"""Application factory of the AI orchestrator."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import APIRouter, Depends, FastAPI
from khetsetu_shared.error_responses import register_exception_handlers
from khetsetu_shared.logging_setup import configure_logging
from khetsetu_shared.middleware import RequestIdMiddleware

from app.api.dependencies import require_internal_key
from app.api.routers import chat_router, scheme_router
from app.container import ServiceContainer, build_container
from app.core.config import AiSettings
from app.core.database import build_database

logger = logging.getLogger(__name__)

INTERNAL_PREFIX = "/internal/v1"


def create_app(
    settings: AiSettings | None = None, container: ServiceContainer | None = None
) -> FastAPI:
    """Create the orchestrator app.

    Args:
        settings: Settings to use; read from the environment when omitted.
        container: Ready-made services, used by tests instead of a database and a model.

    """
    settings = settings or AiSettings()
    configure_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        database = build_database(settings)
        async with httpx.AsyncClient(
            base_url=settings.core_service_url, timeout=settings.upstream_timeout_seconds
        ) as http_client:
            app.state.container = build_container(settings, database, http_client)
            logger.info("AI orchestrator started")
            yield
        await database.dispose()

    app = FastAPI(title="KhetSetu AI orchestrator", lifespan=None if container else lifespan)
    if container is not None:
        app.state.container = container
    app.state.internal_api_key = settings.internal_api_key.get_secret_value()
    internal = APIRouter(prefix=INTERNAL_PREFIX, dependencies=[Depends(require_internal_key)])
    internal.include_router(chat_router.router)
    internal.include_router(scheme_router.router)
    app.include_router(internal)
    register_exception_handlers(app)
    app.add_middleware(RequestIdMiddleware)
    return app
