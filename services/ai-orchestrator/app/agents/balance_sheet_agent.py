"""The balance sheet agent: the model reads the question, code works out and words the answer."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from khetsetu_shared.contracts.chat import ChatOutcome
from khetsetu_shared.contracts.common import ProfitResult, Season
from khetsetu_shared.contracts.report import BalanceReport, ReportLine
from khetsetu_shared.errors import AppError

from app.agents.chat_agent import RESULT_INVALID_OUTPUT, RESULT_QUESTION, ChatAgent
from app.agents.entry_draft import BalanceQuestion
from app.agents.name_resolver import NeedsAnswer, pick_by_name
from app.agents.state import ChatState, Reply
from app.domain.enums import AgentName
from app.llm.client import InvalidOutputError, LlmClient
from app.llm.retry import structured_with_retry
from app.prompts.library import PromptLibrary
from app.tools import core_tools
from app.tools.core_tools import CoreTools

LINE_SEPARATOR = "\n"
RESULT_ANSWERED = "ANSWERED"
FARMER_KIND = "farmer"
BEST_CROP = "BEST_CROP"
WORST_CROP = "WORST_CROP"


class BalanceSheetAgent(ChatAgent):
    """Answers questions about a farmer's profit from the balance sheet calculation."""

    agent_name = AgentName.BALANCE_SHEET

    def __init__(self, llm: LlmClient, tools: CoreTools, prompts: PromptLibrary) -> None:
        """Receive collaborators; none is created here."""
        super().__init__(prompts)
        self._llm = llm
        self._tools = tools

    async def answer(self, state: ChatState) -> dict[str, Any]:
        """Read the question, fetch the report and word the answer."""
        system_prompt = self._prompts.prompt(state.language, "balance")
        try:
            asked = await structured_with_retry(
                self._llm, BalanceQuestion, system_prompt, LINE_SEPARATOR.join(state.transcript)
            )
        except InvalidOutputError:
            return self._question(state, "ask_rephrase", {}, self._call(RESULT_INVALID_OUTPUT, []))
        except AppError as error:
            return self._failed(error, [])
        if not asked.farmer_name:
            label = self._prompts.field_label(state.language, "farmer_name")
            return self._question(
                state, "ask_missing", {"field": label}, self._call(RESULT_QUESTION, [])
            )
        return await self._report_answer(state, asked)

    async def _report_answer(self, state: ChatState, asked: BalanceQuestion) -> dict[str, Any]:
        used_tools = [core_tools.LIST_FARMERS]
        try:
            season = Season(asked.season.strip().upper()) if asked.season else None
        except ValueError:
            label = self._prompts.field_label(state.language, "season")
            return self._question(
                state, "ask_invalid", {"fields": label}, self._call(RESULT_QUESTION, [])
            )
        try:
            farmers = await self._tools.list_farmers(state.actor)
            farmer_id = pick_by_name(
                FARMER_KIND, asked.farmer_name, [(farmer.id, farmer.name) for farmer in farmers]
            )
            used_tools.append(core_tools.GET_BALANCE_SHEET)
            report = await self._tools.get_balance_sheet(state.actor, farmer_id, season, asked.year)
        except NeedsAnswer as needed:
            return self._needs_answer(state, needed, used_tools)
        except AppError as error:
            return self._failed(error, used_tools)
        name = next(farmer.name for farmer in farmers if farmer.id == farmer_id)
        message = self._words(state, report, name, asked.topic)
        return {
            "reply": Reply(outcome=ChatOutcome.REPLY, message=message),
            "calls": [self._call(RESULT_ANSWERED, used_tools)],
        }

    def _words(
        self, state: ChatState, report: BalanceReport, farmer: str, topic: str | None
    ) -> str:
        values = {"farmer": farmer, "period": self._period(state, report)}
        topic = (topic or "").strip().upper()
        if not report.by_crop and report.total_expense == 0 and report.total_income == 0:
            return self._prompts.message(state.language, "balance_empty", **values)
        if topic == BEST_CROP:
            return self._best(state, report, values)
        if topic == WORST_CROP:
            return self._worst(state, report, values)
        return self._summary(state, report, values)

    def _best(self, state: ChatState, report: BalanceReport, values: dict[str, str]) -> str:
        best = report.best_crop
        if best is None or best.result != ProfitResult.PROFIT:
            return self._prompts.message(state.language, "balance_no_profit", **values)
        return self._prompts.message(
            state.language,
            "balance_best",
            **values,
            **self._line_values(best),
            profit=str(best.profit),
        )

    def _worst(self, state: ChatState, report: BalanceReport, values: dict[str, str]) -> str:
        worst = report.worst_crop
        if worst is None or worst.result != ProfitResult.LOSS:
            return self._prompts.message(state.language, "balance_no_loss", **values)
        return self._prompts.message(
            state.language,
            "balance_worst",
            **values,
            **self._line_values(worst),
            loss=str(abs(worst.profit)),
        )

    def _summary(self, state: ChatState, report: BalanceReport, values: dict[str, str]) -> str:
        head = self._prompts.message(
            state.language,
            "balance_summary",
            **values,
            expense=str(report.total_expense),
            income=str(report.total_income),
            outcome=self._outcome(state, report.result, report.profit),
        )
        lines = [
            self._prompts.message(
                state.language,
                "balance_crop_line",
                **self._line_values(line),
                outcome=self._outcome(state, line.result, line.profit),
            )
            for line in report.by_crop
        ]
        return LINE_SEPARATOR.join([head, *lines])

    def _outcome(self, state: ChatState, result: ProfitResult, profit: Decimal) -> str:
        key = {
            ProfitResult.PROFIT: "outcome_profit",
            ProfitResult.LOSS: "outcome_loss",
            ProfitResult.BREAK_EVEN: "outcome_even",
        }[result]
        return self._prompts.message(state.language, key, amount=str(abs(profit)))

    def _period(self, state: ChatState, report: BalanceReport) -> str:
        parts = [part for part in (report.season and report.season.value, report.year) if part]
        if not parts:
            return ""
        return self._prompts.message(
            state.language, "period", when=" ".join(str(part) for part in parts)
        )

    @staticmethod
    def _line_values(line: ReportLine) -> dict[str, str]:
        return {"crop": line.label, "expense": str(line.expense), "income": str(line.income)}
