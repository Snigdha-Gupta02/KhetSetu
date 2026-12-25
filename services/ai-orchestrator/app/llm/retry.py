"""One retry when the model's answer does not fit the schema (NFR-3)."""

from __future__ import annotations

from app.llm.client import InvalidOutputError, LlmClient, SchemaT

INVALID_OUTPUT_ATTEMPTS = 2


async def structured_or_none(
    llm: LlmClient, schema: type[SchemaT], system_prompt: str, user_text: str
) -> SchemaT | None:
    """Ask twice at most; return None if both answers are unusable.

    Raises:
        LlmError: If the provider fails.

    """
    for _ in range(INVALID_OUTPUT_ATTEMPTS):
        try:
            return await llm.structured(schema, system_prompt, user_text)
        except InvalidOutputError:
            continue
    return None
