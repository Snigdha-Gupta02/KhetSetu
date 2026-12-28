"""Agent screens for incomes: the entry form and the list with void."""

from __future__ import annotations

import streamlit as st
from khetsetu_shared.contracts.common import IncomeType
from khetsetu_shared.contracts.people import FarmerRead

from app.controllers.agent_controller import AgentController
from app.controllers.money_controller import MoneyController
from app.controllers.outcome import Outcome
from app.views.form_helpers import (
    load_page,
    render_pending_warning,
    render_void_form,
    report,
    show_table,
    submit_values,
)

NO_CHOICE = "None"


def render_income_form(agent: AgentController, money: MoneyController, farmer: FarmerRead) -> None:
    """Record a sale, subsidy or other income; a sale amount is quantity × price."""
    key = "pending_income"

    def save(values: dict) -> Outcome:
        return money.create_income(farmer.id, values)

    income_type = st.selectbox("Type", list(IncomeType))
    with st.form("income_form", clear_on_submit=True):
        values = {"type": income_type, "date": st.date_input("Date")}
        if income_type == IncomeType.SALE:
            values |= sale_fields(agent, farmer)
        else:
            values["amount"] = st.number_input("Amount", min_value=0.01, step=100.0)
        if st.form_submit_button("Save income"):
            submit_values(key, values, save)
    render_pending_warning(key, save)


def sale_fields(agent: AgentController, farmer: FarmerRead) -> dict:
    """Draw the fields of a sale and return their values."""
    crops = load_page(agent.list_crops)
    crop_names = {crop.name: crop.id for crop in crops}
    crop_name = st.selectbox("Crop", list(crop_names))
    quantity = st.number_input("Quantity", min_value=0.0, step=1.0)
    return {
        "crop_id": crop_names.get(crop_name),
        "quantity": quantity or None,
        "unit": st.text_input("Unit (for example kg or quintal)") or None,
        "price": st.number_input("Price per unit", min_value=0.0, step=1.0) or None,
        "buyer": st.text_input("Buyer (optional)") or None,
    }


def render_incomes_tab(money: MoneyController, farmer: FarmerRead) -> None:
    """List a farmer's incomes, with a void option."""
    incomes = load_page(lambda: money.list_incomes(farmer.id))
    show_table(incomes, "No incomes recorded")
    render_void_form(
        "void_income",
        "an income",
        incomes,
        lambda income: f"{income.date} {income.type} {income.amount}",
        lambda income, why: money.void_income(income.id, why),
    )


def render_general_cost_setting(money: MoneyController) -> None:
    """Let the admin choose how costs that belong to no field are shown."""
    current = money.general_cost_mode()
    mode = st.selectbox(
        "Costs that belong to no field",
        list(type(current)),
        index=list(type(current)).index(current),
        help="GENERAL keeps them separate; SPLIT_BY_AREA shares them over fields by area.",
    )
    if st.button("Save setting"):
        outcome = money.set_general_cost_mode(mode)
        report(outcome)
