"""Gemini behind the ``LlmClient`` interface."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import httpx
from google.genai.errors import APIError
from khetsetu_shared.errors import AssistantUnavailableError
from langchain_core.exceptions import OutputParserException
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_google_genai.chat_models import ChatGoogleGenerativeAIError
from pydantic import ValidationError

from app.llm.client import InvalidOutputError, SchemaT

logger = logging.getLogger(__name__)

NOT_CONFIGURED_MESSAGE = "The assistant is not set up yet. Please contact your administrator."
BUSY_MESSAGE = "The assistant is busy right now. Please try again in a moment."

PROVIDER_ERRORS = (TimeoutError, httpx.HTTPError, APIError, ChatGoogleGenerativeAIError)
INVALID_OUTPUT_ERRORS = (OutputParserException, ValidationError)


class GeminiClient:
    """Calls Gemini with a timeout and one retry on transient failures."""

    def __init__(self, api_key: str, model_name: str, timeout_seconds: float, retries: int) -> None:
        """Keep the settings; the provider client is built on first use."""
        self._api_key = api_key
        self._model_name = model_name
        self._timeout_seconds = timeout_seconds
        self._retries = retries
        self._model: ChatGoogleGenerativeAI | None = None

    async def structured(
        self, schema: type[SchemaT], system_prompt: str, user_text: str
    ) -> SchemaT:
        """Return Gemini's answer as an instance of the schema.

        Raises:
            InvalidOutputError: If the answer does not fit the schema.
            AssistantUnavailableError: If Gemini fails after the retry, or is not configured.

        """
        runnable = self._provider().with_structured_output(schema)
        messages = [("system", system_prompt), ("human", user_text)]
        for attempt in range(self._retries + 1):
            try:
                return await self._ask(runnable, messages, schema)
            except PROVIDER_ERRORS as error:
                logger.warning(
                    "Gemini call failed (attempt %s): %s", attempt + 1, type(error).__name__
                )
                if attempt == self._retries:
                    raise AssistantUnavailableError(BUSY_MESSAGE) from error
        raise AssistantUnavailableError(BUSY_MESSAGE)

    async def _ask(
        self, runnable: Any, messages: list[tuple[str, str]], schema: type[SchemaT]
    ) -> SchemaT:
        try:
            result = await asyncio.wait_for(runnable.ainvoke(messages), self._timeout_seconds)
        except INVALID_OUTPUT_ERRORS as error:
            raise InvalidOutputError("Model output did not fit the schema") from error
        if not isinstance(result, schema):
            raise InvalidOutputError("Model output did not fit the schema")
        return result

    def _provider(self) -> ChatGoogleGenerativeAI:
        if not self._api_key or not self._model_name:
            raise AssistantUnavailableError(NOT_CONFIGURED_MESSAGE)
        if self._model is None:
            self._model = ChatGoogleGenerativeAI(
                model=self._model_name,
                google_api_key=self._api_key,
                timeout=self._timeout_seconds,
                max_retries=0,
            )
        return self._model
