import re

import pytest
from khetsetu_shared.contracts.chat import ChatOutcome, ChatRequest
from khetsetu_shared.contracts.common import Language, Season
from khetsetu_shared.errors import UpstreamServiceError

from tests.conftest import make_flow
from tests.fakes import (
    ADMIN,
    AGENT,
    FARMER,
    FakeTools,
    ScriptedLlm,
    balance_report,
    farmer,
    report_line,
)

ASK = {"intent": "INCOME_OR_PROFIT"}
REPORT = balance_report(
    report_line("Wheat", "1000.00", "3000.00"),
    report_line("Rice", "400.00", "100.00"),
    report_line("Maize", "200.00", "200.00"),
    season=Season.RABI,
    year=2026,
)


def build(question, report=REPORT, intents=(ASK,), farmers=None):
    tools = FakeTools(farmers if farmers is not None else [farmer("Ramesh Kumar")])
    tools.report = report
    llm = ScriptedLlm(IntentResult=list(intents), BalanceQuestion=[question])
    return make_flow(llm, tools)


def text(value: str = "which crop made the most profit in Rabi for Ramesh?", **values):
    return ChatRequest(message=value, **values)


def numbers(message: str) -> set[str]:
    return set(re.findall(r"\d+\.\d\d", message))


async def test_best_crop_answer_comes_from_the_report():
    flow = build({"farmer_name": "Ramesh", "topic": "BEST_CROP", "season": "RABI", "year": 2026})
    reply = await flow.container.chat.chat(AGENT, text())
    best = REPORT.best_crop
    assert reply.outcome == ChatOutcome.REPLY
    assert best.label in reply.message
    assert numbers(reply.message) == {str(best.profit), str(best.expense), str(best.income)}
    assert flow.tools.report_requests[0][1:] == (Season.RABI, 2026)


async def test_worst_crop_answer_states_the_loss_from_the_report():
    flow = build({"farmer_name": "Ramesh", "topic": "WORST_CROP"})
    reply = await flow.container.chat.chat(AGENT, text())
    assert "Rice" in reply.message
    assert "300.00" in reply.message


async def test_summary_lists_every_figure_of_the_report():
    flow = build({"farmer_name": "Ramesh", "topic": "SUMMARY"})
    reply = await flow.container.chat.chat(AGENT, text())
    expected = {str(REPORT.total_expense), str(REPORT.total_income), str(REPORT.profit)}
    expected |= {str(line.expense) for line in REPORT.by_crop} | {
        str(line.income) for line in REPORT.by_crop
    }
    assert expected <= numbers(reply.message)
    assert all(line.label in reply.message for line in REPORT.by_crop)


async def test_no_profitable_crop_is_said_plainly():
    report = balance_report(report_line("Rice", "400.00", "100.00"))
    flow = build({"farmer_name": "Ramesh", "topic": "BEST_CROP"}, report=report)
    reply = await flow.container.chat.chat(AGENT, text())
    assert "No crop made a profit" in reply.message


async def test_no_records_is_said_plainly():
    flow = build({"farmer_name": "Ramesh", "topic": "SUMMARY"}, report=balance_report())
    assert "no records" in (await flow.container.chat.chat(AGENT, text())).message


async def test_missing_farmer_gets_one_question_and_the_answer_continues_with_the_same_agent():
    flow = build({"farmer_name": None, "topic": "SUMMARY"})
    flow.llm.answers["BalanceQuestion"].append({"farmer_name": "Ramesh", "topic": "SUMMARY"})
    question = await flow.container.chat.chat(AGENT, text("what is the profit"))
    assert question.outcome == ChatOutcome.QUESTION
    reply = await flow.container.chat.chat(AGENT, text("Ramesh", thread_id=question.thread_id))
    assert reply.outcome == ChatOutcome.REPLY
    assert flow.llm.count("IntentResult") == 1
    assert flow.llm.count("EntryDraft") == 0


async def test_unknown_farmer_is_questioned_not_guessed():
    flow = build({"farmer_name": "Suresh", "topic": "SUMMARY"})
    reply = await flow.container.chat.chat(AGENT, text())
    assert (reply.outcome, flow.tools.report_requests) == (ChatOutcome.QUESTION, [])


async def test_unknown_season_is_questioned():
    flow = build({"farmer_name": "Ramesh", "topic": "SUMMARY", "season": "SUMMER"})
    assert (await flow.container.chat.chat(AGENT, text())).outcome == ChatOutcome.QUESTION


async def test_farmer_cannot_use_the_balance_agent_in_chat():
    tools = FakeTools()
    llm = ScriptedLlm(FarmAnswer=[{"on_topic": False}])
    flow = make_flow(llm, tools)
    reply = await flow.container.chat.chat(FARMER, text())
    assert reply.outcome == ChatOutcome.REFUSED
    assert llm.count("BalanceQuestion") == 0 and tools.report_requests == []


async def test_admin_may_ask():
    flow = build({"farmer_name": "Ramesh", "topic": "SUMMARY"})
    assert (await flow.container.chat.chat(ADMIN, text())).outcome == ChatOutcome.REPLY


async def test_core_failure_is_reported_and_logged():
    flow = build({"farmer_name": "Ramesh", "topic": "SUMMARY"})

    async def broken(*args):
        raise UpstreamServiceError("down")

    flow.tools.get_balance_sheet = broken
    with pytest.raises(UpstreamServiceError):
        await flow.container.chat.chat(AGENT, text())
    assert flow.store.logs[-1][2].result == "ERROR_UPSTREAM_ERROR"


async def test_calls_are_logged_with_the_tools_used():
    flow = build({"farmer_name": "Ramesh", "topic": "SUMMARY"})
    await flow.container.chat.chat(AGENT, text())
    agent, tools, result = (
        flow.store.logs[-1][2].agent,
        flow.store.logs[-1][2].tools,
        flow.store.logs[-1][2].result,
    )
    assert (agent, tools, result) == (
        "BALANCE_SHEET",
        ["list_farmers", "get_balance_sheet"],
        "ANSWERED",
    )


async def test_hindi_answer_uses_the_hindi_templates():
    flow = build({"farmer_name": "Ramesh", "topic": "BEST_CROP"})
    reply = await flow.container.chat.chat(AGENT, text(language=Language.HI))
    assert "सबसे ज़्यादा नफ़ा" in reply.message
