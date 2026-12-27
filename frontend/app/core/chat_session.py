"""Typed access to the conversation kept for one logged-in browser session."""

from __future__ import annotations

from collections.abc import MutableMapping
from typing import Any
from uuid import UUID

from khetsetu_shared.contracts.chat import ChatMessageRead, ChatOutcome, ChatResponse, MessageRole
from khetsetu_shared.contracts.voice import AudioClip

from app.core.session_manager import CHAT_PREFIX

HISTORY_KEY = f"{CHAT_PREFIX}history"
THREAD_KEY = f"{CHAT_PREFIX}thread_id"
WAITING_KEY = f"{CHAT_PREFIX}waiting"
LOADED_KEY = f"{CHAT_PREFIX}history_loaded"
SPEECH_KEY = f"{CHAT_PREFIX}speech"
VOICE_RECORDER_KEY = f"{CHAT_PREFIX}voice_recorder"
USER = "user"
ASSISTANT = "assistant"
_SPEAKERS = {MessageRole.USER: USER, MessageRole.ASSISTANT: ASSISTANT}


class ChatSession:
    """Reads and writes the chat state in Streamlit's session state."""

    def __init__(self, storage: MutableMapping[str, Any]) -> None:
        """Use the given mapping as storage (``st.session_state`` in the app)."""
        self._storage = storage

    def history(self) -> list[tuple[str, str]]:
        """Return the messages shown so far as (speaker, text)."""
        return self._storage.setdefault(HISTORY_KEY, [])

    def thread_id(self) -> UUID | None:
        """Return the open conversation, if any."""
        return self._storage.get(THREAD_KEY)

    def is_waiting_for_answer(self) -> bool:
        """Return True while a summary waits for Yes or No."""
        return bool(self._storage.get(WAITING_KEY))

    def add_user_message(self, text: str) -> None:
        """Show what the person typed."""
        self.history().append((USER, text))

    def apply(self, response: ChatResponse) -> None:
        """Show the reply and remember where the conversation stands."""
        self.history().append((ASSISTANT, response.message))
        self._storage[THREAD_KEY] = response.thread_id
        self._storage[WAITING_KEY] = response.outcome == ChatOutcome.CONFIRMATION

    def set_speech(self, speech: AudioClip | None) -> None:
        """Keep the spoken reply until it has been played."""
        self._storage[SPEECH_KEY] = speech

    def take_speech(self) -> AudioClip | None:
        """Return the spoken reply once; it is not returned again."""
        return self._storage.pop(SPEECH_KEY, None)

    def recorder_key(self) -> str:
        """Return the key of the current recorder; a new key gives an empty recorder."""
        return f"{VOICE_RECORDER_KEY}_{self._storage.get(VOICE_RECORDER_KEY, 0)}"

    def reset_recorder(self) -> None:
        """Clear the recording that was just sent."""
        self._storage[VOICE_RECORDER_KEY] = self._storage.get(VOICE_RECORDER_KEY, 0) + 1

    def stop_waiting(self) -> None:
        """Forget a summary that can no longer be answered."""
        self._storage[WAITING_KEY] = False

    def is_history_loaded(self) -> bool:
        """Return True once earlier messages were fetched in this browser session."""
        return bool(self._storage.get(LOADED_KEY))

    def load_history(self, messages: list[ChatMessageRead]) -> None:
        """Show the earlier messages before anything typed in this session."""
        earlier = [(_SPEAKERS[message.role], message.text) for message in messages]
        self.history()[:0] = earlier
        self._storage[LOADED_KEY] = True

    def last_question(self) -> str | None:
        """Return the latest thing the person typed, if any."""
        typed = [text for speaker, text in self.history() if speaker == USER]
        return typed[-1] if typed else None
