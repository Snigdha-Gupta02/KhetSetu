"""One retry when the model's answer does not fit the schema (NFR-3)."""

from __future__ import annotations

from app.llm.client import InvalidOutputError, LlmClient, SchemaT

INVALID_OUTPUT_ATTEMPTS = 2


async def structured_with_retry(
    llm: LlmClient, schema: type[SchemaT], system_prompt: str, user_text: str
) -> SchemaT:
    """Ask twice at most when the answer does not fit the schema.

    Raises:
        InvalidOutputError: If both answers are unusable.
        LlmError: If the provider fails.

    """
    for _ in range(INVALID_OUTPUT_ATTEMPTS - 1):
        try:
            return await llm.structured(schema, system_prompt, user_text)
        except InvalidOutputError:
            continue
    return await llm.structured(schema, system_prompt, user_text)
