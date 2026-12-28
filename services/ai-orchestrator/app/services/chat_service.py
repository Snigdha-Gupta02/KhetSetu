"""Runs one chat message through the graph and stores the conversation."""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import timedelta
from uuid import UUID, uuid4

from khetsetu_shared.contracts.chat import (
    ChatMessageRead,
    ChatOutcome,
    ChatRequest,
    ChatResponse,
    MessageRole,
)
from khetsetu_shared.contracts.common import Actor, Role
from khetsetu_shared.errors import NotFoundError
from langgraph.graph.state import CompiledStateGraph

from app.agents.state import ChatState
from app.core.clock import Clock
from app.domain.enums import AgentName, ThreadStatus
from app.domain.thread import ChatThread
from app.prompts.library import PromptLibrary
from app.repositories.ports import Exchange, UnitOfWork

logger = logging.getLogger(__name__)

PROMPT_HISTORY_LIMIT = 6
HISTORY_LIMIT = 50
SPEAKERS = {MessageRole.USER: "Farmer", MessageRole.ASSISTANT: "Assistant"}


class ChatService:
    """Receives a message, runs the agents, and keeps the conversation."""

    def __init__(
        self,
        unit_of_work_factory: Callable[[], UnitOfWork],
        graph: CompiledStateGraph,
        prompts: PromptLibrary,
        clock: Clock,
        thread_ttl: timedelta,
    ) -> None:
        """Receive collaborators; none is created here."""
        self._unit_of_work_factory = unit_of_work_factory
        self._graph = graph
        self._prompts = prompts
        self._clock = clock
        self._thread_ttl = thread_ttl

    async def chat(self, actor: Actor, request: ChatRequest) -> ChatResponse:
        """Answer one message.

        Raises:
            NotFoundError: If the thread belongs to someone else.
            LlmError: If the model failed; nothing was saved.
            UpstreamServiceError: If the core service failed while looking things up.

        """
        thread, is_continuing = await self._open_thread(actor, request)
        if thread.status == ThreadStatus.AWAITING_CONFIRMATION:
            return self._reminder(thread, request)
        state = ChatState(
            actor=actor,
            language=request.language,
            transcript=[*thread.transcript, request.message],
            is_continuing=is_continuing,
            history=await self._history_lines(actor),
            agent=thread.agent if is_continuing else None,
        )
        result = ChatState.model_validate(await self._graph.ainvoke(state))
        await self._store(thread, result)
        if result.failure is not None:
            raise result.failure
        return ChatResponse(
            thread_id=thread.id, outcome=result.reply.outcome, message=result.reply.message
        )

    async def history(self, actor: Actor) -> list[ChatMessageRead]:
        """Return the person's latest chatbot messages, oldest first (ADV-7)."""
        async with self._unit_of_work_factory() as unit_of_work:
            return await unit_of_work.messages.recent(actor.id, HISTORY_LIMIT)

    async def _history_lines(self, actor: Actor) -> list[str]:
        if actor.role != Role.FARMER:
            return []
        async with self._unit_of_work_factory() as unit_of_work:
            recent = await unit_of_work.messages.recent(actor.id, PROMPT_HISTORY_LIMIT)
        return [f"{SPEAKERS[message.role]}: {message.text}" for message in recent]

    async def _open_thread(self, actor: Actor, request: ChatRequest) -> tuple[ChatThread, bool]:
        existing = await self._find_thread(actor, request.thread_id)
        if existing is not None and self._is_open(existing):
            return existing, existing.status == ThreadStatus.ASKING
        fresh = ChatThread(
            id=uuid4(), actor_id=actor.id, status=ThreadStatus.CLOSED, language=request.language
        )
        return fresh, False

    async def _find_thread(self, actor: Actor, thread_id: UUID | None) -> ChatThread | None:
        if thread_id is None:
            return None
        async with self._unit_of_work_factory() as unit_of_work:
            thread = await unit_of_work.threads.find(thread_id)
        if thread is not None and thread.actor_id != actor.id:
            raise NotFoundError("Conversation not found")
        return thread

    def _is_open(self, thread: ChatThread) -> bool:
        is_waiting = thread.status in (ThreadStatus.ASKING, ThreadStatus.AWAITING_CONFIRMATION)
        return is_waiting and thread.updated_at >= self._clock() - self._thread_ttl

    def _reminder(self, thread: ChatThread, request: ChatRequest) -> ChatResponse:
        message = self._prompts.message(request.language, "awaiting_answer")
        return ChatResponse(thread_id=thread.id, outcome=ChatOutcome.REPLY, message=message)

    async def _store(self, thread: ChatThread, result: ChatState) -> None:
        async with self._unit_of_work_factory() as unit_of_work:
            if result.failure is None or thread.updated_at is None:
                await unit_of_work.threads.save(self._updated(thread, result))
            await unit_of_work.logs.add_calls(thread.id, result.actor, result.calls)
            if result.failure is None and result.agent == AgentName.CHATBOT:
                exchange = Exchange(
                    result.actor.id,
                    thread.id,
                    result.transcript[-1],
                    result.reply.message,
                    result.agent.value,
                )
                await unit_of_work.messages.add_exchange(exchange)

    @staticmethod
    def _updated(thread: ChatThread, result: ChatState) -> ChatThread:
        update = {
            "language": result.language,
            "transcript": result.transcript,
            "agent": result.agent,
        }
        if result.failure is not None:
            return thread.model_copy(update={**update, "status": ThreadStatus.FAILED})
        if result.reply.outcome == ChatOutcome.QUESTION:
            return thread.model_copy(update={**update, "status": ThreadStatus.ASKING})
        if result.reply.outcome == ChatOutcome.CONFIRMATION:
            return thread.model_copy(
                update={
                    **update,
                    "status": ThreadStatus.AWAITING_CONFIRMATION,
                    "draft": result.payload,
                    "summary": result.reply.message,
                }
            )
        return thread.model_copy(update={**update, "status": ThreadStatus.CLOSED})
