"""Speech in and speech out, behind two small interfaces."""

from __future__ import annotations

import asyncio
import logging
from typing import Protocol

from khetsetu_shared.contracts.voice import SPEECH_TYPE, AudioClip
from khetsetu_shared.errors import AssistantUnavailableError
from langchain_core.messages import BaseMessage, HumanMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from app.llm.gemini_client import BUSY_MESSAGE, NOT_CONFIGURED_MESSAGE, PROVIDER_ERRORS

logger = logging.getLogger(__name__)

MAX_SPOKEN_CHARS = 800
TRANSCRIBE_PROMPT = (
    "Write down exactly what is said in this audio, in the language that is spoken. "
    "Reply with the spoken words only. If nobody speaks, reply with nothing."
)


class SpeechToText(Protocol):
    """Turns a recording into the words that were said."""

    async def transcribe(self, clip: AudioClip) -> str:
        """Return the spoken words, or an empty string when nobody spoke."""
        ...


class TextToSpeech(Protocol):
    """Turns a written reply into spoken audio."""

    async def speak(self, text: str) -> AudioClip:
        """Return the text read aloud."""
        ...


class Voice(SpeechToText, TextToSpeech, Protocol):
    """Both directions of speech."""


class GeminiVoice:
    """Listens and speaks with Gemini models."""

    def __init__(
        self, api_key: str, listen_model: str, speak_model: str, timeout_seconds: float
    ) -> None:
        """Keep the settings; the provider clients are built on first use."""
        self._api_key = api_key
        self._listen_model = listen_model
        self._speak_model = speak_model
        self._timeout_seconds = timeout_seconds
        self._models: dict[str, ChatGoogleGenerativeAI] = {}

    async def transcribe(self, clip: AudioClip) -> str:
        """Return the words in a recording.

        Raises:
            AssistantUnavailableError: If Gemini fails or is not configured.

        """
        media = {"type": "media", "data": clip.data, "mime_type": clip.mime_type}
        message = HumanMessage(content=[{"type": "text", "text": TRANSCRIBE_PROMPT}, media])
        reply = await self._ask(self._listen_model, [message])
        return reply.text.strip()

    async def speak(self, text: str) -> AudioClip:
        """Return the text read aloud.

        Raises:
            AssistantUnavailableError: If Gemini fails or is not configured.

        """
        reply = await self._ask(self._speak_model, text[:MAX_SPOKEN_CHARS])
        audio = reply.additional_kwargs.get("audio")
        if not audio:
            raise AssistantUnavailableError(BUSY_MESSAGE)
        return AudioClip.from_bytes(audio, SPEECH_TYPE)

    async def _ask(self, model_name: str, prompt: str | list[HumanMessage]) -> BaseMessage:
        model = self._provider(model_name)
        try:
            return await asyncio.wait_for(model.ainvoke(prompt), self._timeout_seconds)
        except PROVIDER_ERRORS as error:
            logger.warning("Gemini voice call failed: %s", type(error).__name__)
            raise AssistantUnavailableError(BUSY_MESSAGE) from error

    def _provider(self, model_name: str) -> ChatGoogleGenerativeAI:
        if not self._api_key or not model_name:
            raise AssistantUnavailableError(NOT_CONFIGURED_MESSAGE)
        if model_name not in self._models:
            self._models[model_name] = ChatGoogleGenerativeAI(
                model=model_name,
                google_api_key=self._api_key,
                timeout=self._timeout_seconds,
                max_retries=0,
            )
        return self._models[model_name]
