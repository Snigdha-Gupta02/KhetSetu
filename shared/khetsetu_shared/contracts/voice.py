"""Contracts for talking to the assistant by voice."""

from __future__ import annotations

import base64
import binascii
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

from khetsetu_shared.contracts.chat import ChatResponse
from khetsetu_shared.contracts.common import Language

MAX_AUDIO_CHARS = 900_000
MAX_CONTEXT_LENGTH = 150
WAV_TYPES = ("audio/wav", "audio/x-wav")
SPEECH_TYPE = "audio/wav"


class AudioClip(BaseModel):
    """Recorded or spoken audio, base64 encoded so it travels inside JSON."""

    data: str = Field(min_length=1)
    mime_type: str

    @field_validator("data")
    @classmethod
    def validate_encoding(cls, value: str) -> str:
        """Reject text that is not base64."""
        try:
            base64.b64decode(value, validate=True)
        except binascii.Error as error:
            raise ValueError("audio must be base64 text") from error
        return value

    @classmethod
    def from_bytes(cls, audio: bytes, mime_type: str) -> AudioClip:
        """Wrap raw audio bytes."""
        return cls(data=base64.b64encode(audio).decode("ascii"), mime_type=mime_type)

    def to_bytes(self) -> bytes:
        """Return the raw audio bytes."""
        return base64.b64decode(self.data)


class VoiceRequest(BaseModel):
    """What a person said, with any words the screen adds in front of it, such as the farmer."""

    audio: AudioClip
    thread_id: UUID | None = None
    language: Language = Language.EN
    context: str = Field(default="", max_length=MAX_CONTEXT_LENGTH)

    @model_validator(mode="after")
    def validate_recording(self) -> VoiceRequest:
        """Accept only short WAV recordings."""
        if self.audio.mime_type not in WAV_TYPES:
            raise ValueError("the recording must be a WAV file")
        if len(self.audio.data) > MAX_AUDIO_CHARS:
            raise ValueError("the recording is too long")
        return self


class VoiceResponse(BaseModel):
    """What was heard, the written reply, and the reply spoken when speech is available."""

    transcript: str
    reply: ChatResponse
    speech: AudioClip | None = None
