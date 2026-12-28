"""Lets a person talk to the assistant: listen, answer like a typed message, then speak."""

from __future__ import annotations

import logging

from khetsetu_shared.contracts.chat import MAX_MESSAGE_LENGTH, ChatRequest
from khetsetu_shared.contracts.common import Actor
from khetsetu_shared.contracts.voice import AudioClip, VoiceRequest, VoiceResponse
from khetsetu_shared.errors import LlmError, ValidationAppError

from app.llm.voice import SpeechToText, TextToSpeech
from app.services.chat_service import ChatService

logger = logging.getLogger(__name__)

NOTHING_HEARD = "I could not hear anything. Please try again."
TOO_LONG = "That was too long to follow. Please say it in a shorter message."


class VoiceChatService:
    """Turns speech into a chat message and the written reply back into speech."""

    def __init__(self, chat: ChatService, listener: SpeechToText, speaker: TextToSpeech) -> None:
        """Receive collaborators; none is created here."""
        self._chat = chat
        self._listener = listener
        self._speaker = speaker

    async def talk(self, actor: Actor, request: VoiceRequest) -> VoiceResponse:
        """Answer a spoken message; the reply is spoken too when speech is available.

        Raises:
            ValidationAppError: If nothing was heard or the message is too long.
            LlmError: If the recording could not be read, or the chat itself failed.

        """
        transcript = (await self._listener.transcribe(request.audio)).strip()
        if not transcript:
            raise ValidationAppError(NOTHING_HEARD)
        text = f"{request.context} {transcript}".strip()
        if len(text) > MAX_MESSAGE_LENGTH:
            raise ValidationAppError(TOO_LONG)
        message = ChatRequest(message=text, thread_id=request.thread_id, language=request.language)
        reply = await self._chat.chat(actor, message)
        return VoiceResponse(
            transcript=transcript, reply=reply, speech=await self._speech_for(reply.message)
        )

    async def _speech_for(self, text: str) -> AudioClip | None:
        try:
            return await self._speaker.speak(text)
        except LlmError as error:
            logger.warning("The reply was sent as text only: %s", error.code)
            return None
