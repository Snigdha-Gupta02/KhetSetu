"""Agent screen: forms for recording farm data."""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable

import streamlit as st
from khetsetu_shared.contracts.common import (
    ExpenseCategory,
    Gender,
    IrrigationSource,
    LandOwnership,
    Language,
    Season,
    SocialCategory,
    SoilType,
)
from khetsetu_shared.contracts.farm import MAX_YEAR, MIN_YEAR
from khetsetu_shared.contracts.people import FarmerRead

from app.controllers.agent_controller import AgentController
from app.controllers.money_controller import MoneyController
from app.controllers.outcome import Outcome
from app.views.form_helpers import (
    load_page,
    pick,
    render_pending_warning,
    report,
    submit_values,
)
from app.views.income_views import render_income_form


def render_forms_view(controller: AgentController, money: MoneyController) -> None:
    """Show the entry forms in tabs."""
    st.header("Forms")
    farmer_tab, field_tab, cycle_tab, expense_tab, income_tab = st.tabs(
        ["Farmer profile", "Field", "Crop cycle", "Expense", "Income"]
    )
    with farmer_tab:
        render_farmer_form(controller)
    farmers = load_page(controller.list_farmers)
    farmer = pick("Farmer for field, cycle and expense", farmers, lambda item: item.name)
    with field_tab:
        render_with_farmer(farmer, lambda: render_field_form(controller, farmer))
    with cycle_tab:
        render_with_farmer(farmer, lambda: render_cycle_form(controller, farmer))
    with expense_tab:
        render_with_farmer(farmer, lambda: render_expense_form(controller, farmer))
    with income_tab:
        render_with_farmer(farmer, lambda: render_income_form(controller, money, farmer))


def render_with_farmer(farmer: FarmerRead | None, render: Callable[[], None]) -> None:
    """Draw a form only when a farmer is chosen."""
    if farmer is None:
        st.info("Create a farmer profile first")
    else:
        render()


def render_farmer_form(controller: AgentController) -> None:
    """Create a farmer profile."""
    with st.form("farmer_profile", clear_on_submit=True):
        values = {
            "name": st.text_input("Name"),
            "phone": st.text_input("Phone number", max_chars=10),
            "pin": st.text_input("PIN", type="password", max_chars=6),
            "village": st.text_input("Village"),
            "district": st.text_input("District"),
            "state": st.text_input("State"),
            "language": st.selectbox("Language", list(Language)),
            "age": st.number_input("Age", min_value=0, max_value=120, value=30),
            "gender": st.selectbox("Gender", list(Gender)),
            "social_category": st.selectbox("Social category", list(SocialCategory)),
            "land_ownership": st.selectbox("Land ownership", list(LandOwnership)),
            "total_land_acres": st.number_input("Total land (acres)", min_value=0.0, step=0.5),
        }
        if st.form_submit_button("Save farmer"):
            report(controller.create_farmer(values))


def render_field_form(controller: AgentController, farmer: FarmerRead) -> None:
    """Record a field for the chosen farmer."""
    key = "pending_field"

    def save(values: dict) -> Outcome:
        return controller.create_field(farmer.id, values)

    with st.form("field_form", clear_on_submit=True):
        values = {
            "name": st.text_input("Field name"),
            "area_acres": st.number_input("Area (acres)", min_value=0.01, step=0.25),
            "soil": st.selectbox("Soil", list(SoilType)),
            "irrigation": st.selectbox("Irrigation", list(IrrigationSource)),
        }
        if st.form_submit_button("Save field"):
            submit_values(key, values, save)
    render_pending_warning(key, save)


def render_cycle_form(controller: AgentController, farmer: FarmerRead) -> None:
    """Record a crop cycle on one of the farmer's fields."""
    field = pick("Field", load_page(lambda: controller.list_fields(farmer.id)), lambda f: f.name)
    crop = pick("Crop", load_page(controller.list_crops), lambda c: c.name)
    if field is None or crop is None:
        st.info("A field and a crop are needed first")
        return
    with st.form("cycle_form", clear_on_submit=True):
        values = {
            "crop_id": crop.id,
            "season": st.selectbox("Season", list(Season)),
            "year": st.number_input(
                "Year", min_value=MIN_YEAR, max_value=MAX_YEAR, value=dt.date.today().year
            ),
            "sowing_date": st.date_input("Sowing date"),
            "area_acres": st.number_input("Area (acres)", min_value=0.01, step=0.25),
        }
        if st.form_submit_button("Save crop cycle"):
            report(controller.create_cycle(field.id, values))


def render_expense_form(controller: AgentController, farmer: FarmerRead) -> None:
    """Record an expense, asking again when it looks like a duplicate."""
    key = "pending_expense"

    def save(values: dict) -> Outcome:
        return controller.create_expense(farmer.id, values)

    with st.form("expense_form", clear_on_submit=True):
        quantity = st.number_input("Quantity (optional)", min_value=0.0, step=1.0)
        unit = st.text_input("Unit (with quantity)")
        values = {
            "category": st.selectbox("Category", list(ExpenseCategory)),
            "item": st.text_input("Item"),
            "quantity": quantity or None,
            "unit": unit or None,
            "amount": st.number_input("Amount", min_value=0.01, step=10.0),
            "date": st.date_input("Date"),
        }
        if st.form_submit_button("Save expense"):
            submit_values(key, values, save)
    render_pending_warning(key, save)
