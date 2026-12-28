"""Farmer screen: kharcha, kamai and nafa or nuksan per crop."""

from __future__ import annotations

import streamlit as st

from app.clients.api_client import ApiError
from app.controllers.money_controller import MoneyController
from app.views.report_widgets import render_lines, render_totals


def render_my_money_view(money: MoneyController) -> None:
    """Show the farmer's own cost, income and profit or loss, green or red."""
    st.header("My money")
    try:
        report = money.my_balance_sheet()
    except ApiError as error:
        st.error(error.message)
        return
    render_totals(report)
    render_lines(report.by_crop, "No crop records yet")
