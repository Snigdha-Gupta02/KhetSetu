"""Agent screen: browse a farmer's records and void mistakes."""

from __future__ import annotations

import streamlit as st

from app.controllers.agent_controller import AgentController
from app.controllers.money_controller import MoneyController
from app.views.form_helpers import load_page, pick, render_void_form, show_table
from app.views.income_views import render_incomes_tab


def render_records_view(controller: AgentController, money: MoneyController) -> None:
    """Show a farmer's fields, crop cycles and expenses."""
    st.header("My farmers")
    farmers = load_page(controller.list_farmers)
    farmer = pick("Farmer", farmers, lambda item: f"{item.name} ({item.phone})")
    if farmer is None:
        st.info("No farmers assigned to you yet")
        return
    show_table([farmer], "")
    fields_tab, cycles_tab, expenses_tab, incomes_tab = st.tabs(
        ["Fields", "Crop cycles", "Expenses", "Incomes"]
    )
    with fields_tab:
        fields = load_page(lambda: controller.list_fields(farmer.id))
        show_table(fields, "No fields recorded")
        render_void_form(
            "void_field",
            "a field",
            fields,
            lambda field: field.name,
            lambda field, why: controller.void_field(field.id, why),
        )
    with cycles_tab:
        render_cycles(controller, fields)
    with expenses_tab:
        expenses = load_page(lambda: controller.list_expenses(farmer.id))
        show_table(expenses, "No expenses recorded")
        render_void_form(
            "void_expense",
            "an expense",
            expenses,
            lambda expense: f"{expense.date} {expense.item} {expense.amount}",
            lambda expense, why: controller.void_expense(expense.id, why),
        )
    with incomes_tab:
        render_incomes_tab(money, farmer)


def render_cycles(controller: AgentController, fields: list) -> None:
    """Show the crop cycles of one field, with a void option."""
    field = pick("Field", fields, lambda item: item.name)
    if field is None:
        st.info("Record a field first")
        return
    cycles = load_page(lambda: controller.list_cycles(field.id))
    show_table(cycles, "No crop cycles recorded")
    render_void_form(
        "void_cycle",
        "a crop cycle",
        cycles,
        lambda cycle: f"{cycle.season} {cycle.year}",
        lambda cycle, why: controller.void_cycle(cycle.id, why),
    )
