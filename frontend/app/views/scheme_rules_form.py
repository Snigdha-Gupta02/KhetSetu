"""The form where a person reviews, edits and saves a scheme's eligibility rules."""

from __future__ import annotations

from decimal import Decimal

import streamlit as st
from khetsetu_shared.contracts.common import Gender, SocialCategory
from khetsetu_shared.contracts.scheme import SchemeRead, SchemeRules
from khetsetu_shared.states import INDIAN_STATES

from app.controllers.scheme_controller import SchemeController
from app.views.form_helpers import report

STATES = sorted(INDIAN_STATES)
NO_LIMIT = 0
LAND_STEP = 0.5
INCOME_STEP = 10000.0


def _lines(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if line.strip()]


def _limit(label: str, value: Decimal | int | None, key: str, step: float) -> Decimal | None:
    entered = st.number_input(
        label, min_value=0.0, value=float(value or NO_LIMIT), step=step, key=key
    )
    return Decimal(str(entered)) if entered else None


def _whole_limit(label: str, value: int | None, key: str) -> int | None:
    entered = st.number_input(label, min_value=NO_LIMIT, value=value or NO_LIMIT, step=1, key=key)
    return int(entered) or None


def _lists(rules: SchemeRules, key: str) -> dict:
    return {
        "states": st.multiselect("States", STATES, rules.states, key=f"states_{key}"),
        "crops": _lines(
            st.text_area("Crops (one per line)", "\n".join(rules.crops), key=f"crops_{key}")
        ),
        "categories": st.multiselect(
            "Categories", list(SocialCategory), rules.categories, key=f"cat_{key}"
        ),
        "genders": st.multiselect("Genders", list(Gender), rules.genders, key=f"gen_{key}"),
        "documents": _lines(
            st.text_area(
                "Documents needed (one per line)", "\n".join(rules.documents), key=f"doc_{key}"
            )
        ),
    }


def _limits(rules: SchemeRules, key: str) -> dict:
    return {
        "min_land": _limit("Minimum land (acres)", rules.min_land, f"minl_{key}", LAND_STEP),
        "max_land": _limit("Maximum land (acres)", rules.max_land, f"maxl_{key}", LAND_STEP),
        "min_age": _whole_limit("Minimum age", rules.min_age, f"mina_{key}"),
        "max_age": _whole_limit("Maximum age", rules.max_age, f"maxa_{key}"),
        "max_income": _limit(
            "Maximum yearly income (₹)", rules.max_income, f"inc_{key}", INCOME_STEP
        ),
        "benefit": st.text_input("Benefit", rules.benefit, key=f"ben_{key}"),
    }


def render_rules_form(
    controller: SchemeController, scheme: SchemeRead, rules: SchemeRules, version: int
) -> bool:
    """Show the rules as an editable form; return True after they were saved."""
    key = f"{scheme.id}_{version}"
    with st.form(f"rules_{key}"):
        st.caption("Leave a list empty or a limit at 0 when the scheme has no such rule")
        values = {**_lists(rules, key), **_limits(rules, key)}
        submitted = st.form_submit_button("Save rules")
    if not submitted:
        return False
    outcome = controller.save_rules(scheme.id, values)
    report(outcome)
    return outcome.is_saved
