"""Maps domain errors to HTTP responses in one place."""

from __future__ import annotations

import logging
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from khetsetu_shared import errors
from khetsetu_shared.request_context import get_request_id

logger = logging.getLogger(__name__)

STATUS_BY_ERROR: dict[type[errors.AppError], HTTPStatus] = {
    errors.ValidationAppError: HTTPStatus.UNPROCESSABLE_ENTITY,
    errors.AuthenticationError: HTTPStatus.UNAUTHORIZED,
    errors.AccountLockedError: HTTPStatus.LOCKED,
    errors.PermissionDeniedError: HTTPStatus.FORBIDDEN,
    errors.NotFoundError: HTTPStatus.NOT_FOUND,
    errors.ConflictError: HTTPStatus.CONFLICT,
    errors.ConfirmationRequiredError: HTTPStatus.CONFLICT,
    errors.PayloadTooLargeError: HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
    errors.RateLimitError: HTTPStatus.TOO_MANY_REQUESTS,
    errors.CapacityError: HTTPStatus.SERVICE_UNAVAILABLE,
    errors.RequestTimeoutError: HTTPStatus.GATEWAY_TIMEOUT,
    errors.AssistantUnavailableError: HTTPStatus.SERVICE_UNAVAILABLE,
    errors.LlmError: HTTPStatus.BAD_GATEWAY,
    errors.UpstreamServiceError: HTTPStatus.BAD_GATEWAY,
    errors.DatabaseError: HTTPStatus.INTERNAL_SERVER_ERROR,
    errors.AppError: HTTPStatus.INTERNAL_SERVER_ERROR,
}
VALIDATION_FIELD_LIMIT = 5


def status_for(error: errors.AppError) -> HTTPStatus:
    """Return the HTTP status for an error, using the closest known parent class."""
    for error_class in type(error).__mro__:
        if error_class in STATUS_BY_ERROR:
            return STATUS_BY_ERROR[error_class]
    return HTTPStatus.INTERNAL_SERVER_ERROR


def build_error_body(error: errors.AppError) -> dict[str, dict[str, str]]:
    """Build the standard error body for a response."""
    return {
        "error": {
            "code": error.code,
            "message": error.public_message,
            "request_id": get_request_id(),
        }
    }


def build_error_response(error: errors.AppError) -> JSONResponse:
    """Build the JSON response for an error and log it."""
    status = status_for(error)
    if status >= HTTPStatus.INTERNAL_SERVER_ERROR:
        logger.error("Request failed: %s", error.code, exc_info=error)
    else:
        logger.warning("Request rejected: %s: %s", error.code, error.message)
    return JSONResponse(status_code=status, content=build_error_body(error))


def _describe_validation_error(error: RequestValidationError) -> str:
    fields = [".".join(str(part) for part in item["loc"][1:]) for item in error.errors()]
    shown = ", ".join(field for field in fields[:VALIDATION_FIELD_LIMIT] if field)
    return f"Invalid input: {shown}" if shown else "Invalid input"


async def _handle_app_error(_: Request, error: errors.AppError) -> JSONResponse:
    return build_error_response(error)


async def _handle_validation_error(_: Request, error: RequestValidationError) -> JSONResponse:
    return build_error_response(errors.ValidationAppError(_describe_validation_error(error)))


async def _handle_unexpected_error(_: Request, error: Exception) -> JSONResponse:
    wrapped = errors.AppError()
    wrapped.__cause__ = error
    return build_error_response(wrapped)


def register_exception_handlers(app: FastAPI) -> None:
    """Install the single set of exception handlers on a service."""
    app.add_exception_handler(errors.AppError, _handle_app_error)
    app.add_exception_handler(RequestValidationError, _handle_validation_error)
    app.add_exception_handler(Exception, _handle_unexpected_error)
