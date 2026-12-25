"""Admin screens: field agents and master data."""

from __future__ import annotations

import datetime as dt

import streamlit as st
from khetsetu_shared.contracts.common import Season, SoilType, WaterNeed
from khetsetu_shared.contracts.farm import MAX_YEAR, MIN_YEAR

from app.controllers.admin_controller import AdminController
from app.controllers.money_controller import MoneyController
from app.views.form_helpers import (
    load_page,
    pick,
    render_void_form,
    report,
    show_table,
)
from app.views.income_views import render_general_cost_setting


def render_agents_view(controller: AdminController) -> None:
    """Create field agents and assign farmers to them."""
    st.header("Field agents")
    with st.form("create_agent", clear_on_submit=True):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        if st.form_submit_button("Create agent"):
            report(controller.create_agent({"username": username, "password": password}))
    agents = load_page(controller.list_agents)
    show_table(agents, "No field agents yet")
    render_assignment(controller, agents)


def render_assignment(controller: AdminController, agents: list) -> None:
    """Assign or reassign a farmer to an agent."""
    st.subheader("Assign a farmer")
    farmers = load_page(controller.list_farmers)
    farmer = pick("Farmer", farmers, lambda item: f"{item.name} ({item.phone})")
    agent = pick("Agent", agents, lambda item: item.username)
    if farmer and agent and st.button("Assign"):
        report(controller.assign_farmer(farmer.id, agent.id))


def render_master_view(controller: AdminController, money: MoneyController) -> None:
    """Maintain the crop list, the season calendar and the general cost setting."""
    st.header("Master data")
    crops_tab, seasons_tab, settings_tab = st.tabs(["Crops", "Season calendar", "Settings"])
    with crops_tab:
        render_crops(controller)
    with seasons_tab:
        render_seasons(controller)
    with settings_tab:
        render_general_cost_setting(money)


def render_crops(controller: AdminController) -> None:
    """Add, list and void crops."""
    with st.form("create_crop", clear_on_submit=True):
        name = st.text_input("Name")
        family = st.text_input("Family")
        seasons = st.multiselect("Suitable seasons", list(Season))
        soils = st.multiselect("Suitable soils", list(SoilType))
        water_need = st.selectbox("Water need", list(WaterNeed))
        days = st.number_input("Duration (days)", min_value=1, value=120)
        if st.form_submit_button("Add crop"):
            report(
                controller.create_crop(
                    {
                        "name": name,
                        "family": family,
                        "suitable_seasons": seasons,
                        "suitable_soils": soils,
                        "water_need": water_need,
                        "duration_days": days,
                    }
                )
            )
    crops = load_page(controller.list_crops)
    show_table(crops, "No crops yet")
    render_void_form(
        "void_crop",
        "a crop",
        crops,
        lambda crop: crop.name,
        lambda crop, why: controller.void_crop(crop.id, why),
    )


def render_seasons(controller: AdminController) -> None:
    """Add, list and void season calendar entries."""
    with st.form("create_season", clear_on_submit=True):
        name = st.selectbox("Season", list(Season))
        year = st.number_input(
            "Year", min_value=MIN_YEAR, max_value=MAX_YEAR, value=dt.date.today().year
        )
        start = st.date_input("Start date")
        end = st.date_input("End date")
        if st.form_submit_button("Add season"):
            report(
                controller.create_season(
                    {"name": name, "year": year, "start_date": start, "end_date": end}
                )
            )
    seasons = load_page(controller.list_seasons)
    show_table(seasons, "No seasons yet")
    render_void_form(
        "void_season",
        "a season",
        seasons,
        lambda season: f"{season.name} {season.year}",
        lambda season, why: controller.void_season(season.id, why),
    )
