"""What flows through the chat graph."""

from __future__ import annotations

import operator
from typing import Annotated, Any

from khetsetu_shared.contracts.chat import ChatOutcome
from khetsetu_shared.contracts.common import Actor, Language
from khetsetu_shared.errors import AppError
from pydantic import BaseModel, ConfigDict, Field

from app.agents.entry_draft import EntryDraft
from app.domain.enums import AgentName, Intent
from app.domain.thread import AgentCall


class Reply(BaseModel):
    """What to say back, and what it asks of the person."""

    outcome: ChatOutcome
    message: str


class ChatState(BaseModel):
    """The state of one chat message."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    actor: Actor
    language: Language
    transcript: list[str]
    is_continuing: bool = False
    history: list[str] = Field(default_factory=list)
    intent: Intent | None = None
    agent: AgentName | None = None
    entry: EntryDraft | None = None
    payload: dict[str, Any] | None = None
    reply: Reply | None = None
    failure: AppError | None = None
    calls: Annotated[list[AgentCall], operator.add] = Field(default_factory=list)

    @property
    def is_finished(self) -> bool:
        """Return True once a reply or a failure is set."""
        return self.reply is not None or self.failure is not None
