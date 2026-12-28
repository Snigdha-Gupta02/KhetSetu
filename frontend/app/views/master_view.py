"""Admin screen: the lists and settings the whole app relies on."""

from __future__ import annotations

import datetime as dt

import streamlit as st
from khetsetu_shared.contracts.common import GeneralCostMode, Season, SoilType, WaterNeed
from khetsetu_shared.contracts.farm import MAX_YEAR, MIN_YEAR
from khetsetu_shared.contracts.master import CropRead, SeasonRead

from app.controllers.admin_controller import AdminController
from app.controllers.money_controller import MoneyController
from app.views.correction_form import Correctable, render_correction
from app.views.form_helpers import load_page, report, show_rows
from app.views.record_rows import label

COST_MODE_CHOICES = {
    GeneralCostMode.GENERAL: "Show them separately, as a general cost",
    GeneralCostMode.SPLIT_BY_AREA: "Share them over the farmer's fields by area",
}


def render_master_view(controller: AdminController, money: MoneyController) -> None:
    """Show the crop list, the season calendar and the cost setting in tabs."""
    st.header("Master data")
    st.caption(
        "Reference lists used by every field agent and farmer. "
        "A change here shows up across the whole app."
    )
    crops_tab, seasons_tab, setting_tab = st.tabs(["Crops", "Season calendar", "Cost setting"])
    with crops_tab:
        render_crops(controller)
    with seasons_tab:
        render_seasons(controller)
    with setting_tab:
        render_cost_setting(money)


def render_crops(controller: AdminController) -> None:
    """List the crops, add a crop, and cancel one added by mistake."""
    st.caption("The crops an agent can choose when recording a crop cycle or a sale.")
    crops = load_page(controller.list_crops)
    show_rows(_crop_rows(crops), "No crops yet")
    with st.expander("Add a crop"), st.form("create_crop", clear_on_submit=True):
        name = st.text_input("Crop name")
        family = st.text_input("Crop family (for example cereal or pulse)")
        seasons = st.multiselect("Seasons it grows in", list(Season))
        soils = st.multiselect("Soils it suits", list(SoilType))
        water_need = st.selectbox("Water it needs", list(WaterNeed))
        days = st.number_input("Days from sowing to harvest", min_value=1, value=120)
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
    render_correction(
        {
            "Crop": Correctable(
                crops, lambda crop: crop.name, lambda crop, why: controller.void_crop(crop.id, why)
            )
        },
        key="crop_correction",
    )


def render_seasons(controller: AdminController) -> None:
    """List the season dates, add a season, and cancel one added by mistake."""
    st.caption("The dates each season runs in a year. Season reminders are based on these.")
    seasons = load_page(controller.list_seasons)
    show_rows(_season_rows(seasons), "No seasons yet")
    with st.expander("Add a season"), st.form("create_season", clear_on_submit=True):
        name = st.selectbox("Season", list(Season))
        year = st.number_input(
            "Year", min_value=MIN_YEAR, max_value=MAX_YEAR, value=dt.date.today().year
        )
        start = st.date_input("First day")
        end = st.date_input("Last day")
        if st.form_submit_button("Add season"):
            report(
                controller.create_season(
                    {"name": name, "year": year, "start_date": start, "end_date": end}
                )
            )
    render_correction(
        {
            "Season": Correctable(
                seasons,
                lambda season: f"{label(season.name)} {season.year}",
                lambda season, why: controller.void_season(season.id, why),
            )
        },
        key="season_correction",
    )


def render_cost_setting(money: MoneyController) -> None:
    """Choose how the balance sheet shows costs that belong to no field."""
    st.caption(
        "Some costs, such as hiring a tractor, belong to no particular field. "
        "Choose how a farmer's balance sheet shows them."
    )
    choices = list(COST_MODE_CHOICES)
    mode = st.radio(
        "Costs that belong to no field",
        choices,
        index=choices.index(money.general_cost_mode()),
        format_func=COST_MODE_CHOICES.get,
    )
    if st.button("Save setting"):
        report(money.set_general_cost_mode(mode))


def _crop_rows(crops: list[CropRead]) -> list[dict[str, str | int]]:
    return [
        {
            "Crop": crop.name,
            "Family": crop.family,
            "Seasons": ", ".join(label(season) for season in crop.suitable_seasons),
            "Soils": ", ".join(label(soil) for soil in crop.suitable_soils),
            "Water needed": label(crop.water_need),
            "Days to harvest": crop.duration_days,
        }
        for crop in crops
    ]


def _season_rows(seasons: list[SeasonRead]) -> list[dict[str, str | int]]:
    return [
        {
            "Season": label(season.name),
            "Year": season.year,
            "First day": season.start_date.isoformat(),
            "Last day": season.end_date.isoformat(),
        }
        for season in seasons
    ]
