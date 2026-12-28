"""The supervisor: classify a message, check the role, pick one agent (SUP-1, SUP-2, SUP-4)."""

from __future__ import annotations

import logging
from typing import Any

from khetsetu_shared.contracts.chat import ChatOutcome
from khetsetu_shared.errors import AppError

from app.agents.entry_draft import IntentResult
from app.agents.routing import IMPLEMENTED_AGENTS, INTENT_AGENT, ROLE_AGENTS
from app.agents.state import ChatState, Reply
from app.domain.enums import AgentName, Intent
from app.domain.thread import AgentCall
from app.llm.client import LlmClient
from app.llm.retry import structured_or_none
from app.prompts.library import PromptLibrary

logger = logging.getLogger(__name__)

LINE_SEPARATOR = "\n"
DATA_ENTRY_NODE = "extract"
REFUSE_NODE = "refuse"
END_NODE = "end"


class Supervisor:
    """Decides which agent handles a message, or politely refuses."""

    def __init__(self, llm: LlmClient, prompts: PromptLibrary) -> None:
        """Receive collaborators; none is created here."""
        self._llm = llm
        self._prompts = prompts

    async def classify(self, state: ChatState) -> dict[str, Any]:
        """Ask the model what the message is about."""
        system_prompt = self._prompts.prompt(state.language, "classify")
        try:
            result = await structured_or_none(
                self._llm, IntentResult, system_prompt, LINE_SEPARATOR.join(state.transcript)
            )
        except AppError as error:
            logger.warning("Classification failed: %s", error.code)
            return {"failure": error, "calls": [self._call(f"ERROR_{error.code}")]}
        intent = _parse_intent(result)
        agent = INTENT_AGENT[intent]
        return {"intent": intent, "agent": agent, "calls": [self._call(intent.value)]}

    def refuse(self, state: ChatState) -> dict[str, Any]:
        """Say why the message cannot be handled."""
        if state.agent is None:
            key, outcome = "no_fit", ChatOutcome.REFUSED
        elif state.agent not in ROLE_AGENTS[state.actor.role]:
            key, outcome = "refused_role", ChatOutcome.REFUSED
        else:
            key, outcome = "not_available", ChatOutcome.REPLY
        message = self._prompts.message(state.language, key)
        return {"reply": Reply(outcome=outcome, message=message)}

    @staticmethod
    def next_after_start(state: ChatState) -> str:
        """Continue an open question without classifying again; otherwise classify."""
        return DATA_ENTRY_NODE if state.is_continuing else "classify"

    @staticmethod
    def next_after_classify(state: ChatState) -> str:
        """Hand the message to the data entry agent, or refuse."""
        if state.failure is not None:
            return END_NODE
        allowed = state.agent in ROLE_AGENTS[state.actor.role]
        if allowed and state.agent in IMPLEMENTED_AGENTS:
            return DATA_ENTRY_NODE
        return REFUSE_NODE

    @staticmethod
    def _call(result: str) -> AgentCall:
        return AgentCall(agent=AgentName.SUPERVISOR.value, tools=[], result=result)


def _parse_intent(result: IntentResult | None) -> Intent:
    try:
        return Intent(result.intent.strip().upper()) if result else Intent.OTHER
    except ValueError:
        return Intent.OTHER
