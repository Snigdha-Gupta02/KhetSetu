from decimal import Decimal
from uuid import uuid4

import pytest
from app.llm.client import InvalidOutputError
from khetsetu_shared.contracts.scheme import SchemeRead
from khetsetu_shared.errors import LlmError

from tests.conftest import make_flow
from tests.fakes import AGENT, START, FakeTools, ScriptedLlm


def build(*answers):
    tools = FakeTools()
    tools.scheme = SchemeRead(
        id=uuid4(),
        name="PM Kisan",
        level="CENTRAL",
        state=None,
        description="",
        deadline=None,
        link=None,
        source_text="Small farmers with up to 2 hectares in Bihar get Rs 6000.",
        status="DRAFT",
        created_at=START,
    )
    flow = make_flow(ScriptedLlm(SchemeRulesDraft=list(answers)), tools)
    return flow, tools


async def propose(flow, tools):
    return await flow.container.scheme_rules.propose(AGENT, tools.scheme.id)


MESSY_DRAFT = {
    "states": ["bihar", "Atlantis"],
    "max_land": 4.94,
    "crops": [" Wheat ", ""],
    "categories": ["sc", "royal"],
    "genders": ["female"],
    "documents": ["Aadhaar"],
    "benefit": "Rs 6000 a year",
}


async def test_the_model_is_given_the_scheme_text():
    flow, tools = build(MESSY_DRAFT)
    await propose(flow, tools)
    assert flow.llm.calls[0][1] == tools.scheme.source_text


async def test_code_drops_unknown_states_categories_and_blank_crops():
    flow, tools = build(MESSY_DRAFT)
    rules = await propose(flow, tools)
    assert rules.states == ["Bihar"]
    assert rules.crops == ["Wheat"]
    assert [str(c) for c in rules.categories] == ["SC"]


async def test_valid_values_are_kept():
    flow, tools = build(MESSY_DRAFT)
    rules = await propose(flow, tools)
    assert rules.max_land == Decimal("4.94")
    assert [str(g) for g in rules.genders] == ["FEMALE"]
    assert rules.benefit == "Rs 6000 a year"


async def test_contradicting_limits_fall_back_to_the_safe_parts():
    flow, tools = build({"states": ["Bihar"], "min_age": 60, "max_age": 18, "benefit": "Help"})
    rules = await propose(flow, tools)
    assert (rules.states, rules.min_age, rules.max_age, rules.benefit) == (
        ["Bihar"],
        None,
        None,
        "Help",
    )


async def test_an_unusable_answer_twice_is_an_error_not_a_guess():
    flow, tools = build(InvalidOutputError("bad"), InvalidOutputError("bad"))
    with pytest.raises(InvalidOutputError):
        await propose(flow, tools)
    assert flow.llm.count("SchemeRulesDraft") == 2


async def test_a_model_failure_is_passed_on():
    flow, tools = build(LlmError("down"))
    with pytest.raises(LlmError):
        await propose(flow, tools)
