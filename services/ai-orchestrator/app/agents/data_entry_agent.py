"""The data entry agent: extract, resolve, summarise (ENT-1, ENT-6, ENT-7, ENT-8)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from typing import Any

from khetsetu_shared.contracts.chat import ChatOutcome
from khetsetu_shared.errors import AppError
from pydantic import ValidationError

from app.agents.chat_agent import RESULT_INVALID_OUTPUT, RESULT_QUESTION, ChatAgent
from app.agents.entry_draft import EntryDraft
from app.agents.entry_kinds import EntryHandler
from app.agents.name_resolver import NeedsAnswer
from app.agents.state import ChatState, Reply
from app.domain.enums import AgentName, EntryKind
from app.llm.client import InvalidOutputError, LlmClient
from app.llm.retry import structured_with_retry
from app.prompts.library import PromptLibrary

LINE_SEPARATOR = "\n"
RESULT_SUMMARY_SHOWN = "SUMMARY_SHOWN"


class DataEntryAgent(ChatAgent):
    """Turns chat text into a validated entry that waits for Yes or No."""

    agent_name = AgentName.DATA_ENTRY

    def __init__(
        self,
        llm: LlmClient,
        handlers: dict[EntryKind, EntryHandler],
        prompts: PromptLibrary,
        today: Callable[[], date],
    ) -> None:
        """Receive collaborators; none is created here."""
        super().__init__(prompts)
        self._llm = llm
        self._handlers = handlers
        self._today = today

    async def extract(self, state: ChatState) -> dict[str, Any]:
        """Read the conversation and ask one question if something is missing."""
        system_prompt = self._prompts.prompt(
            state.language, "extract", today=self._today().isoformat()
        )
        try:
            draft = await structured_with_retry(
                self._llm, EntryDraft, system_prompt, LINE_SEPARATOR.join(state.transcript)
            )
        except InvalidOutputError:
            return self._question(state, "ask_rephrase", {}, self._call(RESULT_INVALID_OUTPUT, []))
        except AppError as error:
            return self._failed(error, [])
        handler = self._handler_for(draft)
        if handler is None:
            return self._question(state, "ask_rephrase", {}, self._call(RESULT_QUESTION, []))
        missing = next((name for name in handler.required if not getattr(draft, name)), None)
        if missing is not None:
            label = self._prompts.field_label(state.language, missing)
            return self._question(
                state, "ask_missing", {"field": label}, self._call(RESULT_QUESTION, [])
            )
        return {"entry": draft}

    async def resolve(self, state: ChatState) -> dict[str, Any]:
        """Find the named records, validate the values and build the summary."""
        draft = state.entry
        handler = self._handlers[EntryKind(draft.kind)]
        used_tools: list[str] = []
        try:
            resolved = await handler.resolve(state.actor, draft, used_tools)
        except NeedsAnswer as needed:
            return self._needs_answer(state, needed, used_tools)
        except ValidationError as error:
            fields = self._invalid_fields(state, error)
            key, values = ("ask_invalid", {"fields": fields}) if fields else ("ask_rephrase", {})
            return self._question(state, key, values, self._call(RESULT_QUESTION, used_tools))
        except AppError as error:
            return self._failed(error, used_tools)
        message = self._prompts.message(
            state.language, handler.summary_key, **resolved.summary_values
        )
        return {
            "payload": resolved.payload,
            "reply": Reply(outcome=ChatOutcome.CONFIRMATION, message=message),
            "calls": [self._call(RESULT_SUMMARY_SHOWN, used_tools)],
        }

    def _handler_for(self, draft: EntryDraft) -> EntryHandler | None:
        try:
            return self._handlers[EntryKind(draft.kind)]
        except (ValueError, KeyError):
            return None

    def _invalid_fields(self, state: ChatState, error: ValidationError) -> str:
        names = dict.fromkeys(str(item["loc"][0]) for item in error.errors() if item["loc"])
        labels = [self._prompts.field_label(state.language, name) for name in names]
        return ", ".join(labels)
