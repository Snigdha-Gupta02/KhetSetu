"""Domain exceptions raised by routes, services, repositories and clients."""

from __future__ import annotations

GENERIC_MESSAGE = "Something went wrong. Please try again."


class AppError(Exception):
    """Base class of every application error."""

    code = "INTERNAL_ERROR"
    is_message_public = False

    def __init__(self, message: str = GENERIC_MESSAGE) -> None:
        """Store the message that may be shown to the caller."""
        super().__init__(message)
        self.message = message

    @property
    def public_message(self) -> str:
        """Return a message that is safe to send to the client."""
        return self.message if self.is_message_public else GENERIC_MESSAGE


class PublicAppError(AppError):
    """Base class of errors whose message is safe to show to the user."""

    is_message_public = True


class ValidationAppError(PublicAppError):
    """The request content is not acceptable."""

    code = "VALIDATION_ERROR"


class AuthenticationError(PublicAppError):
    """The caller could not be identified."""

    code = "AUTHENTICATION_FAILED"


class AccountLockedError(PublicAppError):
    """Too many failed logins; the account is locked for a short time."""

    code = "ACCOUNT_LOCKED"


class PermissionDeniedError(PublicAppError):
    """The caller is known but not allowed to do this."""

    code = "PERMISSION_DENIED"


class NotFoundError(PublicAppError):
    """The record does not exist or is not visible to the caller."""

    code = "NOT_FOUND"


class ConflictError(PublicAppError):
    """The request clashes with existing data."""

    code = "CONFLICT"


class ConfirmationRequiredError(PublicAppError):
    """The request is allowed but has warnings the user must confirm first."""

    code = "CONFIRMATION_REQUIRED"


class PayloadTooLargeError(PublicAppError):
    """The request body is bigger than the allowed size."""

    code = "PAYLOAD_TOO_LARGE"


class RateLimitError(PublicAppError):
    """The client sent too many requests."""

    code = "RATE_LIMITED"


class CapacityError(PublicAppError):
    """The service is busy and cannot take more work right now."""

    code = "CAPACITY_REACHED"


class RequestTimeoutError(PublicAppError):
    """The request took too long."""

    code = "REQUEST_TIMEOUT"


class DatabaseError(AppError):
    """A database operation failed."""

    code = "DATABASE_ERROR"


class LlmError(AppError):
    """The language model failed or returned unusable output."""

    code = "LLM_ERROR"


class AssistantUnavailableError(LlmError):
    """The assistant cannot answer now; the message tells the person why."""

    code = "ASSISTANT_UNAVAILABLE"
    is_message_public = True


class UpstreamServiceError(AppError):
    """Another service could not be reached or failed."""

    code = "UPSTREAM_ERROR"


def _all_subclasses(base: type[AppError]) -> list[type[AppError]]:
    found: list[type[AppError]] = []
    for subclass in base.__subclasses__():
        found.append(subclass)
        found.extend(_all_subclasses(subclass))
    return found


def error_from_code(code: str, message: str) -> AppError:
    """Rebuild an error from the code another service sent.

    Args:
        code: The ``code`` field of an error body.
        message: The public message of that body.

    Returns:
        The matching error, or ``UpstreamServiceError`` for an unknown code.

    """
    for error_class in _all_subclasses(AppError):
        if error_class.code == code and error_class.is_message_public:
            return error_class(message)
    return UpstreamServiceError()
