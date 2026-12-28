"""The one interface every language model sits behind (NFR-4)."""

from __future__ import annotations

from typing import Protocol, TypeVar

from khetsetu_shared.errors import LlmError
from pydantic import BaseModel

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class InvalidOutputError(LlmError):
    """The model answered, but not in the requested shape."""


class LlmClient(Protocol):
    """Asks a language model for output that fits a schema."""

    async def structured(
        self, schema: type[SchemaT], system_prompt: str, user_text: str
    ) -> SchemaT:
        """Return the model's answer as an instance of the schema.

        Raises:
            InvalidOutputError: If the answer does not fit the schema.
            LlmError: If the provider fails, times out or is not configured.

        """
        ...
