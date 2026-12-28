from decimal import Decimal

import pytest
from app.domain.enums import ThreadStatus
from app.llm.client import InvalidOutputError
from khetsetu_shared.contracts.chat import ChatOutcome, ChatRequest, ConfirmRequest
from khetsetu_shared.contracts.common import Language
from khetsetu_shared.errors import (
    ConfirmationRequiredError,
    LlmError,
    NotFoundError,
    UpstreamServiceError,
)

from tests.conftest import make_flow
from tests.fakes import ADMIN, AGENT, FARMER, FakeTools, ScriptedLlm, crop, farmer, field

RECORD = {"intent": "RECORD_DATA"}
EXPENSE = {
    "kind": "EXPENSE",
    "farmer_name": "Ramesh",
    "field_name": "North Field",
    "category": "FERTILISER",
    "item": "Urea",
    "quantity": 50,
    "unit": "kg",
    "amount": 1350,
    "date": "2026-01-10",
}


def build(intents=(RECORD,), drafts=(EXPENSE,), **tool_values):
    tools = FakeTools(
        tool_values.pop("farmers", [farmer("Ramesh Kumar")]),
        tool_values.pop("fields", [field("North Field")]),
        tool_values.pop("crops", [crop("Wheat")]),
    )
    return make_flow(ScriptedLlm(IntentResult=list(intents), EntryDraft=list(drafts)), tools)


def message(text="Ramesh, North Field, 50 kg urea, 1350, today", **values):
    return ChatRequest(message=text, **values)


async def test_message_becomes_a_summary_and_saves_nothing_yet():
    flow = build()
    reply = await flow.container.chat.chat(AGENT, message())
    assert reply.outcome == ChatOutcome.CONFIRMATION
    for exact in ("Ramesh Kumar", "North Field", "FERTILISER", "Urea", "50 kg", "1350.00"):
        assert exact in reply.message
    assert flow.tools.created == []


async def test_yes_saves_through_the_tool_as_chat():
    flow = build()
    reply = await flow.container.chat.chat(AGENT, message())
    done = await flow.container.confirmation.confirm(
        AGENT, ConfirmRequest(thread_id=reply.thread_id, confirmed=True)
    )
    assert done.outcome == ChatOutcome.SAVED
    [(kind, actor, _, body)] = flow.tools.created
    assert (kind, actor.id, body.amount) == ("expense", AGENT.id, Decimal(1350))


async def test_no_saves_nothing():
    flow = build()
    reply = await flow.container.chat.chat(AGENT, message())
    done = await flow.container.confirmation.confirm(
        AGENT, ConfirmRequest(thread_id=reply.thread_id, confirmed=False)
    )
    assert done.outcome == ChatOutcome.DISCARDED
    assert flow.tools.created == []


async def test_answer_cannot_be_used_twice():
    flow = build()
    reply = await flow.container.chat.chat(AGENT, message())
    request = ConfirmRequest(thread_id=reply.thread_id, confirmed=True)
    await flow.container.confirmation.confirm(AGENT, request)
    with pytest.raises(NotFoundError):
        await flow.container.confirmation.confirm(AGENT, request)
    assert len(flow.tools.created) == 1


async def test_someone_else_cannot_confirm():
    flow = build()
    reply = await flow.container.chat.chat(AGENT, message())
    request = ConfirmRequest(thread_id=reply.thread_id, confirmed=True)
    with pytest.raises(NotFoundError):
        await flow.container.confirmation.confirm(ADMIN, request)
    assert flow.tools.created == []


async def test_old_summaries_expire():
    flow = build()
    reply = await flow.container.chat.chat(AGENT, message())
    flow.time.advance(minutes=31)
    with pytest.raises(NotFoundError):
        await flow.container.confirmation.confirm(
            AGENT, ConfirmRequest(thread_id=reply.thread_id, confirmed=True)
        )


async def test_missing_amount_gets_one_question_then_the_answer_completes_it():
    without_amount = {**EXPENSE, "amount": None}
    flow = build(drafts=(without_amount, EXPENSE))
    question = await flow.container.chat.chat(
        AGENT, message("Ramesh, North Field, 50 kg urea, today")
    )
    assert question.outcome == ChatOutcome.QUESTION
    assert "amount" in question.message
    reply = await flow.container.chat.chat(AGENT, message("1350", thread_id=question.thread_id))
    assert reply.outcome == ChatOutcome.CONFIRMATION
    assert flow.llm.count("IntentResult") == 1
    assert flow.llm.calls[-1][1] == "Ramesh, North Field, 50 kg urea, today\n1350"


@pytest.mark.parametrize(
    ("farmers", "expected"),
    [
        ([farmer("Suresh")], "could not find"),
        ([farmer("Ramesh A"), farmer("Ramesh B")], "More than one"),
    ],
)
async def test_unknown_or_ambiguous_names_ask_a_question(farmers, expected):
    flow = build(farmers=farmers)
    reply = await flow.container.chat.chat(AGENT, message())
    assert reply.outcome == ChatOutcome.QUESTION
    assert expected in reply.message


async def test_unacceptable_amount_is_questioned_not_saved():
    flow = build(drafts=({**EXPENSE, "amount": 0},))
    reply = await flow.container.chat.chat(AGENT, message())
    assert reply.outcome == ChatOutcome.QUESTION
    assert "amount" in reply.message
    assert flow.tools.created == []


async def test_farmer_cannot_reach_the_data_entry_agent():
    flow = make_flow(ScriptedLlm(FarmAnswer=[{"on_topic": False}]), FakeTools())
    reply = await flow.container.chat.chat(FARMER, message())
    assert reply.outcome == ChatOutcome.REFUSED
    assert flow.llm.count("EntryDraft") == 0 and flow.tools.created == []


async def test_message_that_fits_no_agent_is_refused_politely():
    flow = build(intents=({"intent": "OTHER"},))
    reply = await flow.container.chat.chat(AGENT, message("tell me a joke"))
    assert reply.outcome == ChatOutcome.REFUSED
    assert "only help with farmer records" in reply.message


@pytest.mark.parametrize("intent", ["ADD_SCHEME", "FARM_QUESTION"])
async def test_staff_are_kept_to_records_and_accounts(intent):
    flow = build(intents=({"intent": intent},))
    reply = await flow.container.chat.chat(AGENT, message("add a scheme"))
    assert reply.outcome == ChatOutcome.REFUSED
    assert "only help with farmer records" in reply.message


async def test_unknown_intent_from_the_model_is_treated_as_no_fit():
    flow = build(intents=({"intent": "SOMETHING"},))
    assert (await flow.container.chat.chat(AGENT, message())).outcome == ChatOutcome.REFUSED


async def test_provider_failure_saves_nothing_and_is_logged():
    llm = ScriptedLlm(IntentResult=[RECORD], EntryDraft=[LlmError("down")])
    flow = make_flow(llm, FakeTools([farmer("Ramesh")], [field("North Field")]))
    with pytest.raises(LlmError):
        await flow.container.chat.chat(AGENT, message())
    assert flow.tools.created == []
    assert [log[2].result for log in flow.store.logs] == ["RECORD_DATA", "ERROR_LLM_ERROR"]


async def test_invalid_output_is_retried_once_then_a_question_is_asked():
    llm = ScriptedLlm(
        IntentResult=[RECORD], EntryDraft=[InvalidOutputError("bad"), InvalidOutputError("bad")]
    )
    flow = make_flow(llm, FakeTools())
    reply = await flow.container.chat.chat(AGENT, message())
    assert reply.outcome == ChatOutcome.QUESTION
    assert llm.count("EntryDraft") == 2


async def test_invalid_output_followed_by_a_good_answer_continues():
    llm = ScriptedLlm(IntentResult=[RECORD], EntryDraft=[InvalidOutputError("bad"), EXPENSE])
    flow = make_flow(llm, FakeTools([farmer("Ramesh")], [field("North Field")]))
    assert (await flow.container.chat.chat(AGENT, message())).outcome == ChatOutcome.CONFIRMATION


async def test_core_warning_is_shown_and_a_second_yes_acknowledges_it():
    flow = build()
    reply = await flow.container.chat.chat(AGENT, message())
    request = ConfirmRequest(thread_id=reply.thread_id, confirmed=True)
    flow.tools.save_error = ConfirmationRequiredError("Possible duplicate expense")
    warned = await flow.container.confirmation.confirm(AGENT, request)
    assert warned.outcome == ChatOutcome.CONFIRMATION
    assert "Possible duplicate expense" in warned.message
    flow.tools.save_error = None
    await flow.container.confirmation.confirm(AGENT, request)
    assert flow.tools.created[0][3].acknowledge_warnings is True


async def test_failed_save_is_not_retried_and_the_draft_is_closed():
    flow = build()
    reply = await flow.container.chat.chat(AGENT, message())
    flow.tools.save_error = UpstreamServiceError("core down")
    request = ConfirmRequest(thread_id=reply.thread_id, confirmed=True)
    with pytest.raises(UpstreamServiceError):
        await flow.container.confirmation.confirm(AGENT, request)
    assert flow.store.threads[reply.thread_id].status == ThreadStatus.FAILED
    with pytest.raises(NotFoundError):
        await flow.container.confirmation.confirm(AGENT, request)


async def test_every_agent_call_is_logged_with_its_tools():
    flow = build()
    reply = await flow.container.chat.chat(AGENT, message())
    await flow.container.confirmation.confirm(
        AGENT, ConfirmRequest(thread_id=reply.thread_id, confirmed=True)
    )
    calls = [(call.agent, call.tools, call.result) for _, _, call in flow.store.logs]
    assert calls == [
        ("SUPERVISOR", [], "RECORD_DATA"),
        ("DATA_ENTRY", ["list_farmers", "list_fields"], "SUMMARY_SHOWN"),
        ("DATA_ENTRY", ["create_expense"], "SAVED"),
    ]


async def test_typing_while_a_summary_waits_reminds_instead_of_starting_over():
    flow = build()
    reply = await flow.container.chat.chat(AGENT, message())
    again = await flow.container.chat.chat(AGENT, message("hello", thread_id=reply.thread_id))
    assert again.outcome == ChatOutcome.REPLY
    assert flow.llm.count("IntentResult") == 1


async def test_another_persons_thread_is_not_found():
    flow = build(drafts=({**EXPENSE, "amount": None},))
    question = await flow.container.chat.chat(AGENT, message())
    with pytest.raises(NotFoundError):
        await flow.container.chat.chat(ADMIN, message("1350", thread_id=question.thread_id))


async def test_hindi_conversation_replies_in_hindi():
    flow = build(intents=({"intent": "OTHER"},))
    reply = await flow.container.chat.chat(AGENT, message(language=Language.HI))
    assert "केवल किसान के रिकॉर्ड" in reply.message


async def test_field_entry_is_summarised_and_saved():
    draft = {
        "kind": "FIELD",
        "farmer_name": "Ramesh",
        "field_name": "East Plot",
        "area_acres": 2.5,
        "soil": "CLAY",
        "irrigation": "WELL",
    }
    flow = build(drafts=(draft,))
    reply = await flow.container.chat.chat(AGENT, message("new field East Plot"))
    assert "East Plot" in reply.message
    await flow.container.confirmation.confirm(
        AGENT, ConfirmRequest(thread_id=reply.thread_id, confirmed=True)
    )
    assert flow.tools.created[0][0] == "field"


async def test_crop_cycle_entry_is_summarised_and_saved():
    draft = {
        "kind": "CROP_CYCLE",
        "farmer_name": "Ramesh",
        "field_name": "North Field",
        "crop_name": "wheat",
        "season": "RABI",
        "year": 2026,
        "sowing_date": "2026-01-05",
        "area_acres": 1.0,
    }
    flow = build(drafts=(draft,))
    reply = await flow.container.chat.chat(AGENT, message("wheat sown"))
    assert "Wheat" in reply.message
    await flow.container.confirmation.confirm(
        AGENT, ConfirmRequest(thread_id=reply.thread_id, confirmed=True)
    )
    assert flow.tools.created[0][0] == "cycle"
