"""The data entry agent: extract, resolve, summarise (ENT-1, ENT-6, ENT-7, ENT-8)."""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import date
from typing import Any

from khetsetu_shared.contracts.chat import ChatOutcome
from khetsetu_shared.errors import AppError
from pydantic import ValidationError

from app.agents.entry_draft import EntryDraft
from app.agents.entry_kinds import EntryHandler
from app.agents.name_resolver import NeedsAnswer
from app.agents.state import ChatState, Reply
from app.domain.enums import AgentName, EntryKind
from app.domain.thread import AgentCall
from app.llm.client import LlmClient
from app.llm.retry import structured_or_none
from app.prompts.library import PromptLibrary

logger = logging.getLogger(__name__)

LINE_SEPARATOR = "\n"
RESULT_SUMMARY_SHOWN = "SUMMARY_SHOWN"
RESULT_QUESTION = "QUESTION"
RESULT_INVALID_OUTPUT = "INVALID_OUTPUT"


class DataEntryAgent:
    """Turns chat text into a validated entry that waits for Yes or No."""

    def __init__(
        self,
        llm: LlmClient,
        handlers: dict[EntryKind, EntryHandler],
        prompts: PromptLibrary,
        today: Callable[[], date],
    ) -> None:
        """Receive collaborators; none is created here."""
        self._llm = llm
        self._handlers = handlers
        self._prompts = prompts
        self._today = today

    async def extract(self, state: ChatState) -> dict[str, Any]:
        """Read the conversation and ask one question if something is missing."""
        system_prompt = self._prompts.prompt(
            state.language, "extract", today=self._today().isoformat()
        )
        try:
            draft = await structured_or_none(
                self._llm, EntryDraft, system_prompt, LINE_SEPARATOR.join(state.transcript)
            )
        except AppError as error:
            return self._failed(error, [])
        if draft is None:
            return self._question(state, "ask_rephrase", {}, RESULT_INVALID_OUTPUT, [])
        handler = self._handler_for(draft)
        if handler is None:
            return self._question(state, "ask_rephrase", {}, RESULT_QUESTION, [])
        missing = next((name for name in handler.required if not getattr(draft, name)), None)
        if missing is not None:
            label = self._prompts.field_label(state.language, missing)
            return self._question(state, "ask_missing", {"field": label}, RESULT_QUESTION, [])
        return {"entry": draft}

    async def resolve(self, state: ChatState) -> dict[str, Any]:
        """Find the named records, validate the values and build the summary."""
        draft = state.entry
        handler = self._handlers[EntryKind(draft.kind)]
        used_tools: list[str] = []
        try:
            resolved = await handler.resolve(state.actor, draft, used_tools)
        except NeedsAnswer as needed:
            values = self._answer_values(state, needed)
            return self._question(state, needed.key, values, RESULT_QUESTION, used_tools)
        except ValidationError as error:
            fields = self._invalid_fields(state, error)
            key, values = ("ask_invalid", {"fields": fields}) if fields else ("ask_rephrase", {})
            return self._question(state, key, values, RESULT_QUESTION, used_tools)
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

    def _answer_values(self, state: ChatState, needed: NeedsAnswer) -> dict[str, str]:
        values = dict(needed.values)
        values["kind"] = self._prompts.kind_label(state.language, values["kind"])
        return values

    def _invalid_fields(self, state: ChatState, error: ValidationError) -> str:
        names = dict.fromkeys(str(item["loc"][0]) for item in error.errors() if item["loc"])
        labels = [self._prompts.field_label(state.language, name) for name in names]
        return ", ".join(labels)

    def _question(
        self,
        state: ChatState,
        key: str,
        values: dict[str, str],
        result: str,
        tools: list[str],
    ) -> dict[str, Any]:
        message = self._prompts.message(state.language, key, **values)
        return {
            "reply": Reply(outcome=ChatOutcome.QUESTION, message=message),
            "calls": [self._call(result, tools)],
        }

    def _failed(self, error: AppError, tools: list[str]) -> dict[str, Any]:
        logger.warning("Data entry stopped: %s", error.code)
        return {"failure": error, "calls": [self._call(f"ERROR_{error.code}", tools)]}

    @staticmethod
    def _call(result: str, tools: list[str]) -> AgentCall:
        return AgentCall(agent=AgentName.DATA_ENTRY.value, tools=tools, result=result)
