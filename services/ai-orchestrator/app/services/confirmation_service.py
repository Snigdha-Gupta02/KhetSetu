"""Handles the Yes or No that follows a summary (ENT-6, NFR-2)."""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import timedelta

from khetsetu_shared.contracts.chat import ChatOutcome, ChatResponse, ConfirmRequest
from khetsetu_shared.contracts.common import Actor
from khetsetu_shared.errors import AppError, ConfirmationRequiredError, NotFoundError

from app.agents.entry_kinds import EntryHandler
from app.core.clock import Clock
from app.domain.enums import AgentName, EntryKind, ThreadStatus
from app.domain.thread import AgentCall, ChatThread
from app.prompts.library import PromptLibrary
from app.repositories.ports import UnitOfWork

logger = logging.getLogger(__name__)

NOTHING_WAITING = "There is nothing waiting for your answer"
ACKNOWLEDGE_KEY = "acknowledge_warnings"


class ConfirmationService:
    """Saves a drafted entry on Yes, and drops it on No."""

    def __init__(
        self,
        unit_of_work_factory: Callable[[], UnitOfWork],
        handlers: dict[EntryKind, EntryHandler],
        prompts: PromptLibrary,
        clock: Clock,
        thread_ttl: timedelta,
    ) -> None:
        """Receive collaborators; none is created here."""
        self._unit_of_work_factory = unit_of_work_factory
        self._handlers = handlers
        self._prompts = prompts
        self._clock = clock
        self._thread_ttl = thread_ttl

    async def confirm(self, actor: Actor, request: ConfirmRequest) -> ChatResponse:
        """Apply the answer to the waiting entry.

        Raises:
            NotFoundError: If nothing of this person is waiting, or it has expired.
            AppError: The error of the core service if the save failed; nothing is retried.

        """
        thread = await self._claim(actor, request)
        if not request.confirmed:
            await self._record(thread, actor, ThreadStatus.CLOSED, _call("DISCARDED", []))
            return self._reply(thread, ChatOutcome.DISCARDED, "discarded")
        handler = self._handlers[EntryKind(thread.draft["kind"])]
        tools = [handler.save_tool]
        try:
            await handler.save(actor, thread.draft)
        except ConfirmationRequiredError as warning:
            return await self._ask_again(thread, actor, warning.message, tools)
        except AppError as error:
            call = _call(f"ERROR_{error.code}", tools)
            await self._record(thread, actor, ThreadStatus.FAILED, call)
            raise
        await self._record(thread, actor, ThreadStatus.CLOSED, _call("SAVED", tools))
        return self._reply(thread, ChatOutcome.SAVED, "saved")

    async def _claim(self, actor: Actor, request: ConfirmRequest) -> ChatThread:
        not_before = self._clock() - self._thread_ttl
        async with self._unit_of_work_factory() as unit_of_work:
            thread = await unit_of_work.threads.claim_for_confirmation(
                request.thread_id, actor.id, not_before
            )
        if thread is None:
            raise NotFoundError(NOTHING_WAITING)
        return thread

    def _reply(self, thread: ChatThread, outcome: ChatOutcome, key: str) -> ChatResponse:
        message = self._prompts.message(thread.language, key)
        return ChatResponse(thread_id=thread.id, outcome=outcome, message=message)

    async def _ask_again(
        self, thread: ChatThread, actor: Actor, warning: str, tools: list[str]
    ) -> ChatResponse:
        draft = {**thread.draft, "body": {**thread.draft["body"], ACKNOWLEDGE_KEY: True}}
        message = self._prompts.message(thread.language, "warning_confirm", warning=warning)
        waiting = thread.model_copy(
            update={
                "status": ThreadStatus.AWAITING_CONFIRMATION,
                "draft": draft,
                "summary": message,
            }
        )
        call = _call("WARNING_SHOWN", tools)
        await self._record(waiting, actor, ThreadStatus.AWAITING_CONFIRMATION, call)
        return ChatResponse(thread_id=thread.id, outcome=ChatOutcome.CONFIRMATION, message=message)

    async def _record(
        self, thread: ChatThread, actor: Actor, status: ThreadStatus, call: AgentCall
    ) -> None:
        async with self._unit_of_work_factory() as unit_of_work:
            await unit_of_work.threads.save(thread.model_copy(update={"status": status}))
            await unit_of_work.logs.add_calls(thread.id, actor, [call])


def _call(result: str, tools: list[str]) -> AgentCall:
    return AgentCall(agent=AgentName.DATA_ENTRY.value, tools=tools, result=result)
