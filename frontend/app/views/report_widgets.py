"""Draws a balance sheet: kharcha, kamai and nafa or nuksan, green or red (BAL-7)."""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal

import streamlit as st
from khetsetu_shared.contracts.common import ProfitResult
from khetsetu_shared.contracts.report import BalanceReport, ReportLine

COLORS = {ProfitResult.PROFIT: "green", ProfitResult.LOSS: "red", ProfitResult.BREAK_EVEN: "gray"}
COLUMN_TITLES = ["", "Kharcha (cost)", "Kamai (income)", "Nafa / Nuksan (profit / loss)"]
COLUMN_WIDTHS = [2, 2, 2, 3]


def money(amount: Decimal) -> str:
    """Write an amount in rupees with a thousands separator."""
    return f"₹{amount:,.2f}"


def colored(result: ProfitResult, amount: Decimal) -> str:
    """Write an amount in green for profit, red for loss, gray for neither."""
    return f":{COLORS[result]}[{money(amount)}]"


def render_lines(lines: Sequence[ReportLine], empty_message: str) -> None:
    """Show one row per crop, field or season."""
    if not lines:
        st.info(empty_message)
        return
    for column, title in zip(st.columns(COLUMN_WIDTHS), COLUMN_TITLES, strict=True):
        column.caption(title)
    for line in lines:
        cells = st.columns(COLUMN_WIDTHS)
        cells[0].write(line.label)
        cells[1].write(money(line.expense))
        cells[2].write(money(line.income))
        cells[3].markdown(colored(line.result, line.profit))


def render_totals(report: BalanceReport) -> None:
    """Show total cost, income and profit or loss."""
    expense, income, profit = st.columns(3)
    expense.metric("Kharcha (cost)", money(report.total_expense))
    income.metric("Kamai (income)", money(report.total_income))
    profit.markdown("**Nafa / Nuksan (profit / loss)**")
    profit.markdown(f"## {colored(report.result, report.profit)}")


def render_report(report: BalanceReport) -> None:
    """Show the whole balance sheet."""
    render_totals(report)
    if report.best_crop and report.worst_crop:
        st.markdown(
            f"Most profit: **{report.best_crop.label}** "
            f"({colored(report.best_crop.result, report.best_crop.profit)}) · "
            f"Least profit: **{report.worst_crop.label}** "
            f"({colored(report.worst_crop.result, report.worst_crop.profit)})"
        )
    crops_tab, fields_tab, seasons_tab = st.tabs(["By crop", "By field", "By season"])
    with crops_tab:
        render_lines(report.by_crop, "No crop records yet")
    with fields_tab:
        render_lines(report.by_field, "No field records yet")
    with seasons_tab:
        render_lines(report.by_season, "No season records yet")
    if report.general_cost:
        st.caption(f"General cost (not tied to a crop): {money(report.general_cost)}")
    if report.unassigned_income:
        st.caption(f"Income not tied to a crop: {money(report.unassigned_income)}")
