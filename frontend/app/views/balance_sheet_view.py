"""Agent screen: profit and loss of a farmer."""

from __future__ import annotations

import streamlit as st
from khetsetu_shared.contracts.common import Season
from khetsetu_shared.contracts.farm import MAX_YEAR, MIN_YEAR

from app.clients.api_client import ApiError
from app.controllers.agent_controller import AgentController
from app.controllers.money_controller import MoneyController
from app.controllers.report_export import report_to_csv
from app.views.form_helpers import load_page, pick
from app.views.report_widgets import render_report

ALL_SEASONS = "All seasons"
NO_YEAR = 0


def render_balance_sheet_view(agent: AgentController, money: MoneyController) -> None:
    """Show the balance sheet of the chosen farmer, with season and year filters."""
    st.header("Balance sheet")
    farmers = load_page(agent.list_farmers)
    farmer = pick("Farmer", farmers, lambda item: f"{item.name} ({item.phone})")
    if farmer is None:
        st.info("No farmers assigned to you yet")
        return
    season_choice = st.selectbox("Season", [ALL_SEASONS, *Season])
    year = st.number_input("Year (0 for all)", min_value=NO_YEAR, max_value=MAX_YEAR, value=NO_YEAR)
    if year and year < MIN_YEAR:
        st.warning(f"Year must be {MIN_YEAR} or later")
        return
    season = None if season_choice == ALL_SEASONS else Season(season_choice)
    try:
        report = money.balance_sheet(farmer.id, season, int(year) or None)
    except ApiError as error:
        st.error(error.message)
        return
    render_report(report)
    st.download_button("Download CSV", report_to_csv(report), "balance-sheet.csv", "text/csv")
