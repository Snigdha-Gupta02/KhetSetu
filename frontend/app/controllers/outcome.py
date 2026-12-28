"""The result of a save, as the views need to see it."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from pydantic import ValidationError

from app.clients.api_client import ApiError

CONFIRMATION_CODE = "CONFIRMATION_REQUIRED"
INVALID_INPUT_MESSAGE = "Please check the details you entered"
MAX_PROBLEMS_SHOWN = 3


@dataclass(frozen=True)
class Outcome:
    """Success, a warning that needs confirming, or an error."""

    error: str | None = None
    warning: str | None = None

    @property
    def is_saved(self) -> bool:
        """Return True when nothing went wrong and nothing needs confirming."""
        return self.error is None and self.warning is None


def run_save(save: Callable[[], object]) -> Outcome:
    """Run a save and turn its failures into an ``Outcome``."""
    try:
        save()
    except ApiError as error:
        if error.code == CONFIRMATION_CODE:
            return Outcome(warning=error.message)
        return Outcome(error=error.message)
    except ValidationError as error:
        return Outcome(error=describe_invalid(error))
    return Outcome()


def describe_invalid(error: ValidationError) -> str:
    """Name the fields that failed and why, so the person knows what to fix."""
    problems = [
        f"{' '.join(str(part) for part in item['loc']).replace('_', ' ')}: {item['msg']}"
        for item in error.errors()[:MAX_PROBLEMS_SHOWN]
    ]
    return f"{INVALID_INPUT_MESSAGE} ({'; '.join(problems)})"
