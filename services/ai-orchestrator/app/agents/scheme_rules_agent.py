"""Reads a scheme's text and proposes its eligibility rules; a person reviews them (SCH-2)."""

from __future__ import annotations

from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from khetsetu_shared.contracts.common import Actor, Gender, Language, SocialCategory
from khetsetu_shared.contracts.scheme import (
    MAX_BENEFIT_LENGTH,
    MAX_ITEM_LENGTH,
    MAX_LIST_ITEMS,
    SchemeRules,
)
from khetsetu_shared.states import INDIAN_STATES
from pydantic import BaseModel, ValidationError

from app.llm.client import InvalidOutputError, LlmClient
from app.llm.retry import structured_or_none
from app.prompts.library import PromptLibrary
from app.tools.core_tools import CoreTools

PROMPT_NAME = "scheme_rules"
STATES_BY_LOWER_NAME = {state.lower(): state for state in INDIAN_STATES}


class SchemeRulesDraft(BaseModel):
    """What the model extracts from the scheme text; code checks every value."""

    states: list[str] = []
    min_land: float | None = None
    max_land: float | None = None
    crops: list[str] = []
    categories: list[str] = []
    genders: list[str] = []
    min_age: int | None = None
    max_age: int | None = None
    max_income: float | None = None
    documents: list[str] = []
    benefit: str = ""


class SchemeRulesAgent:
    """Turns scheme text into proposed rules, keeping only values that are valid."""

    def __init__(self, llm: LlmClient, tools: CoreTools, prompts: PromptLibrary) -> None:
        """Receive collaborators; none is created here."""
        self._llm = llm
        self._tools = tools
        self._prompts = prompts

    async def propose(self, actor: Actor, scheme_id: UUID) -> SchemeRules:
        """Return proposed rules for a scheme; nothing is saved.

        Raises:
            InvalidOutputError: If the model's answer is unusable twice.
            LlmError: If the model fails.

        """
        scheme = await self._tools.get_scheme(actor, scheme_id)
        prompt = self._prompts.prompt(Language.EN, PROMPT_NAME)
        draft = await structured_or_none(self._llm, SchemeRulesDraft, prompt, scheme.source_text)
        if draft is None:
            raise InvalidOutputError("The model could not read the scheme")
        return self._clean(draft)

    @staticmethod
    def _clean(draft: SchemeRulesDraft) -> SchemeRules:
        known = (STATES_BY_LOWER_NAME.get(state.strip().lower()) for state in draft.states)
        states = [state for state in known if state]
        values = {
            "states": states,
            "min_land": _decimal(draft.min_land),
            "max_land": _decimal(draft.max_land),
            "crops": _short_items(draft.crops),
            "categories": _members(draft.categories, SocialCategory),
            "genders": _members(draft.genders, Gender),
            "min_age": draft.min_age,
            "max_age": draft.max_age,
            "max_income": _decimal(draft.max_income),
            "documents": _short_items(draft.documents),
            "benefit": draft.benefit.strip()[:MAX_BENEFIT_LENGTH],
        }
        try:
            return SchemeRules(**values)
        except ValidationError:
            return SchemeRules(states=states, benefit=values["benefit"])


def _decimal(value: float | None) -> Decimal | None:
    return None if value is None else Decimal(str(value))


def _short_items(values: list[str]) -> list[str]:
    items = (value.strip()[:MAX_ITEM_LENGTH] for value in values)
    return [item for item in items if item][:MAX_LIST_ITEMS]


def _members(values: list[str], enum_class: type[StrEnum]) -> list[StrEnum]:
    allowed = {member.value for member in enum_class}
    names = dict.fromkeys(value.strip().upper() for value in values)
    return [enum_class(name) for name in names if name in allowed]
