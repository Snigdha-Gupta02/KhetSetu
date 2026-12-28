"""The supervisor: classify a message, check the role, pick one agent (SUP-1, SUP-2, SUP-4)."""

from __future__ import annotations

import logging
from typing import Any

from khetsetu_shared.contracts.chat import ChatOutcome
from khetsetu_shared.contracts.common import Role
from khetsetu_shared.errors import AppError

from app.agents.entry_draft import IntentResult
from app.agents.routing import AGENT_NODES, CHATBOT_NODE, DATA_ENTRY_NODE, INTENT_AGENT, ROLE_AGENTS
from app.agents.state import ChatState, Reply
from app.domain.enums import AgentName, Intent
from app.domain.thread import AgentCall
from app.llm.client import InvalidOutputError, LlmClient
from app.llm.retry import structured_with_retry
from app.prompts.library import PromptLibrary

logger = logging.getLogger(__name__)

LINE_SEPARATOR = "\n"
CLASSIFY_NODE = "classify"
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
            result = await structured_with_retry(
                self._llm, IntentResult, system_prompt, LINE_SEPARATOR.join(state.transcript)
            )
            intent = _parse_intent(result)
        except InvalidOutputError:
            intent = Intent.OTHER
        except AppError as error:
            logger.warning("Classification failed: %s", error.code)
            return {"failure": error, "calls": [self._call(f"ERROR_{error.code}")]}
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
        """Send farmers straight to the chatbot, continue an open question, or classify."""
        if state.actor.role == Role.FARMER:
            return CHATBOT_NODE
        if state.is_continuing:
            return AGENT_NODES.get(state.agent, DATA_ENTRY_NODE)
        return CLASSIFY_NODE

    @staticmethod
    def next_after_classify(state: ChatState) -> str:
        """Hand the message to the data entry agent, or refuse."""
        if state.failure is not None:
            return END_NODE
        if state.agent in ROLE_AGENTS[state.actor.role] and state.agent in AGENT_NODES:
            return AGENT_NODES[state.agent]
        return REFUSE_NODE

    @staticmethod
    def _call(result: str) -> AgentCall:
        return AgentCall(agent=AgentName.SUPERVISOR.value, tools=[], result=result)


def _parse_intent(result: IntentResult) -> Intent:
    try:
        return Intent(result.intent.strip().upper())
    except ValueError:
        return Intent.OTHER
