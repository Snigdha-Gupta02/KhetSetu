"""The farmer chatbot: answers farming questions from the farmer's own land, read only."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from typing import Any, Protocol
from uuid import UUID

from khetsetu_shared.contracts.advice import FarmContext
from khetsetu_shared.contracts.chat import ChatOutcome
from khetsetu_shared.contracts.common import Actor, Language, Role
from khetsetu_shared.errors import AppError

from app.agents.chat_agent import ChatAgent
from app.agents.entry_draft import FarmAnswer
from app.agents.language import detect_language
from app.agents.state import ChatState, Reply
from app.domain.enums import AgentName
from app.domain.thread import AgentCall
from app.llm.client import InvalidOutputError, LlmClient
from app.llm.retry import structured_with_retry
from app.prompts.library import PromptLibrary
from app.tools import core_tools

LINE_SEPARATOR = "\n"
RESULT_ANSWERED = "ANSWERED"
RESULT_OFF_TOPIC = "OFF_TOPIC"
RESULT_INVALID_OUTPUT = "INVALID_OUTPUT"
NO_FIELDS = "No fields are recorded for this farmer."


class FarmContextSource(Protocol):
    """The only thing the chatbot may read from the core service."""

    async def get_farm_context(self, actor: Actor, farmer_id: UUID) -> FarmContext:
        """Return the farmer's fields and crops."""
        ...


class ChatbotAgent(ChatAgent):
    """Answers a farmer in the language they wrote in; it has no way to change any data."""

    agent_name = AgentName.CHATBOT

    def __init__(
        self,
        llm: LlmClient,
        context_source: FarmContextSource,
        prompts: PromptLibrary,
        today: Callable[[], date],
    ) -> None:
        """Receive collaborators; none is created here."""
        super().__init__(prompts)
        self._llm = llm
        self._context_source = context_source
        self._today = today

    async def answer(self, state: ChatState) -> dict[str, Any]:
        """Answer the latest question, or decline it politely when it is not about farming."""
        question = state.transcript[-1]
        language = detect_language(question, state.language)
        tools: list[str] = []
        try:
            context = await self._context(state.actor, tools)
            farm_answer = await structured_with_retry(
                self._llm,
                FarmAnswer,
                self._prompts.prompt(language, "chatbot"),
                self._user_text(state, question, context),
            )
        except InvalidOutputError:
            return self._reply(language, "chatbot_failed", self._call(RESULT_INVALID_OUTPUT, tools))
        except AppError as error:
            return self._failed(error, tools)
        if farm_answer.on_topic and not farm_answer.answer.strip():
            return self._reply(language, "chatbot_failed", self._call(RESULT_INVALID_OUTPUT, tools))
        if not farm_answer.on_topic:
            call = self._call(RESULT_OFF_TOPIC, tools)
            return self._reply(language, "off_topic", call, ChatOutcome.REFUSED)
        text = self._with_safety_note(language, question, farm_answer)
        return {
            "language": language,
            "agent": self.agent_name,
            "reply": Reply(outcome=ChatOutcome.REPLY, message=text),
            "calls": [self._call(RESULT_ANSWERED, tools)],
        }

    async def _context(self, actor: Actor, tools: list[str]) -> FarmContext | None:
        if actor.role != Role.FARMER:
            return None
        tools.append(core_tools.GET_FARM_CONTEXT)
        return await self._context_source.get_farm_context(actor, actor.id)

    def _user_text(self, state: ChatState, question: str, context: FarmContext | None) -> str:
        parts = [f"Today: {self._today().isoformat()}", self._land_text(context)]
        if state.history:
            parts.append("Earlier conversation:\n" + LINE_SEPARATOR.join(state.history))
        parts.append(f"New question: {question}")
        return LINE_SEPARATOR.join(parts)

    @staticmethod
    def _land_text(context: FarmContext | None) -> str:
        if context is None:
            return "No farmer land details are available."
        lines = [f"Farmer: {context.farmer_name}, {context.district}, {context.state}"]
        for field in context.fields:
            crops = ", ".join(
                f"{use.crop} ({use.season} {use.year}, {use.status})" for use in field.cycles
            )
            lines.append(
                f"Field {field.name}: {field.area_acres} acres, {field.soil} soil, "
                f"{field.irrigation}; crops: {crops or 'none recorded'}"
            )
        return LINE_SEPARATOR.join(lines if context.fields else [*lines, NO_FIELDS])

    def _with_safety_note(self, language: Language, question: str, answer: FarmAnswer) -> str:
        text = answer.answer.strip()
        if answer.needs_agent_check or self._mentions_risky_topic(question):
            note = self._prompts.message(language, "confirm_with_agent")
            return f"{text}{LINE_SEPARATOR}{note}"
        return text

    def _mentions_risky_topic(self, question: str) -> bool:
        lowered = question.lower()
        return any(
            word in lowered
            for language in Language
            for word in self._prompts.words(language, "safety_words")
        )

    def _reply(
        self,
        language: Language,
        key: str,
        call: AgentCall,
        outcome: ChatOutcome = ChatOutcome.REPLY,
    ) -> dict[str, Any]:
        message = self._prompts.message(language, key)
        return {
            "language": language,
            "agent": self.agent_name,
            "reply": Reply(outcome=outcome, message=message),
            "calls": [call],
        }
