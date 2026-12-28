"""What every chat agent shares: asking one question, failing safely, logging a call."""

from __future__ import annotations

import logging
from typing import Any

from khetsetu_shared.contracts.chat import ChatOutcome
from khetsetu_shared.errors import AppError

from app.agents.name_resolver import NeedsAnswer
from app.agents.state import ChatState, Reply
from app.domain.enums import AgentName
from app.domain.thread import AgentCall
from app.prompts.library import PromptLibrary

logger = logging.getLogger(__name__)

RESULT_QUESTION = "QUESTION"
RESULT_INVALID_OUTPUT = "INVALID_OUTPUT"


class ChatAgent:
    """Base of the agents that answer chat messages."""

    agent_name: AgentName

    def __init__(self, prompts: PromptLibrary) -> None:
        """Use the prompt and message files."""
        self._prompts = prompts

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

    def _needs_answer(
        self, state: ChatState, needed: NeedsAnswer, tools: list[str]
    ) -> dict[str, Any]:
        values = dict(needed.values)
        values["kind"] = self._prompts.kind_label(state.language, values["kind"])
        return self._question(state, needed.key, values, RESULT_QUESTION, tools)

    def _failed(self, error: AppError, tools: list[str]) -> dict[str, Any]:
        logger.warning("%s stopped: %s", self.agent_name.value, error.code)
        return {"failure": error, "calls": [self._call(f"ERROR_{error.code}", tools)]}

    def _call(self, result: str, tools: list[str]) -> AgentCall:
        return AgentCall(agent=self.agent_name.value, tools=tools, result=result)
