import time

import pytest
from app.agents.language import detect_language
from khetsetu_shared.contracts.advice import CropUse, FarmContext, FieldContext
from khetsetu_shared.contracts.chat import ChatOutcome, ChatRequest, MessageRole
from khetsetu_shared.contracts.common import Language
from khetsetu_shared.errors import LlmError

from tests.conftest import make_flow
from tests.fakes import AGENT, FARMER, FakeTools, ScriptedLlm

CONTEXT = FarmContext(
    farmer_name="Ramesh",
    state="Uttar Pradesh",
    district="Meerut",
    fields=[
        FieldContext(
            name="North Field",
            area_acres="1.50",
            soil="LOAMY",
            irrigation="CANAL",
            cycles=[CropUse(crop="Wheat", season="RABI", year=2026, status="ACTIVE")],
        )
    ],
)
GOOD = {"on_topic": True, "answer": "Sow wheat in November.", "needs_agent_check": False}


def build(*answers):
    tools = FakeTools()
    tools.context = CONTEXT
    return make_flow(ScriptedLlm(FarmAnswer=list(answers)), tools)


async def ask(flow, text, actor=FARMER, **values):
    return await flow.container.chat.chat(actor, ChatRequest(message=text, **values))


async def test_a_farmer_goes_straight_to_the_chatbot_without_classification():
    flow = build(GOOD)
    reply = await ask(flow, "When should I sow wheat?")
    assert (reply.outcome, reply.message) == (ChatOutcome.REPLY, "Sow wheat in November.")
    assert flow.llm.count("IntentResult") == 0


async def test_the_answer_uses_the_farmers_own_land():
    flow = build(GOOD)
    await ask(flow, "When should I sow wheat?")
    prompt_text = flow.llm.calls[0][1]
    assert (
        "North Field: 1.50 acres, LOAMY soil, CANAL" in prompt_text
        and "Wheat (RABI 2026" in prompt_text
    )
    assert flow.tools.context_requests == [FARMER.id]


async def test_a_hindi_question_gets_a_hindi_prompt_and_hindi_notes():
    flow = build({**GOOD, "needs_agent_check": True})
    reply = await ask(flow, "गेहूं कब बोना चाहिए?")
    assert "फ़ील्ड एजेंट" in reply.message
    assert flow.llm.calls[0][0] == "FarmAnswer"


async def test_an_english_question_stays_english():
    flow = build({**GOOD, "needs_agent_check": True})
    reply = await ask(flow, "When should I sow wheat?")
    assert "confirm with your field agent" in reply.message


@pytest.mark.parametrize("question", ["What pesticide dose for wheat?", "गेहूं में रोग लगा है"])
async def test_risky_questions_always_tell_the_farmer_to_confirm_even_if_the_model_forgets(
    question,
):
    flow = build(GOOD)
    reply = await ask(flow, question)
    assert "agent" in reply.message.lower() or "एजेंट" in reply.message


async def test_an_ordinary_question_gets_no_warning():
    flow = build(GOOD)
    assert "agent" not in (await ask(flow, "When should I sow wheat?")).message


async def test_a_question_that_is_not_about_farming_is_declined_politely():
    flow = build({"on_topic": False, "answer": ""})
    reply = await ask(flow, "Who won the cricket match?")
    assert reply.outcome == ChatOutcome.REFUSED and "farming" in reply.message


async def test_an_empty_answer_asks_the_farmer_to_try_again():
    flow = build({"on_topic": True, "answer": "  "}, {"on_topic": True, "answer": ""})
    assert "ask again" in (await ask(flow, "When should I sow wheat?")).message


async def test_a_model_failure_saves_no_history_and_is_reported():
    flow = build(LlmError("down"))
    with pytest.raises(LlmError):
        await ask(flow, "When should I sow wheat?")
    assert await flow.container.chat.history(FARMER) == []


async def test_the_chatbot_can_only_read():
    flow = build(GOOD)
    await ask(flow, "Add an expense of 500 rupees")
    assert flow.tools.created == []


async def test_history_is_kept_per_farmer_and_feeds_the_next_answer():
    flow = build(GOOD, GOOD)
    await ask(flow, "When should I sow wheat?")
    await ask(flow, "And how much water?")
    history = await flow.container.chat.history(FARMER)
    assert [m.role for m in history] == [MessageRole.USER, MessageRole.ASSISTANT] * 2
    assert "Farmer: When should I sow wheat?" in flow.llm.calls[1][1]
    assert await flow.container.chat.history(AGENT) == []


async def test_a_staff_member_may_ask_a_farm_question_without_farmer_data():
    flow = make_flow(
        ScriptedLlm(IntentResult=[{"intent": "FARM_QUESTION"}], FarmAnswer=[GOOD]), FakeTools()
    )
    reply = await ask(flow, "When should wheat be sown?", actor=AGENT)
    assert reply.message.startswith("Sow wheat")
    assert flow.tools.context_requests == []


async def test_a_reply_is_ready_well_inside_ten_seconds():
    flow = build(GOOD)
    start = time.perf_counter()
    await ask(flow, "When should I sow wheat?")
    assert time.perf_counter() - start < 10


@pytest.mark.parametrize(
    "text, default, expected",
    [
        ("गेहूं", Language.EN, Language.HI),
        ("wheat", Language.EN, Language.EN),
        ("wheat", Language.HI, Language.HI),
        ("mixed गेहूं wheat", Language.EN, Language.HI),
    ],
)
def test_language_follows_the_script_used(text, default, expected):
    assert detect_language(text, default) == expected
