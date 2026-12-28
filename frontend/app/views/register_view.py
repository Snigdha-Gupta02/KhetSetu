"""Agent screen: register a new farmer."""

from __future__ import annotations

import streamlit as st
from khetsetu_shared.contracts.common import Gender, LandOwnership, Language, SocialCategory

from app.controllers.agent_controller import AgentController
from app.views.form_helpers import report


def render_register_view(controller: AgentController) -> None:
    """Create a farmer profile; fields, crops and costs are added afterwards."""
    st.header("Register a farmer")
    st.caption("After saving, open Add records to add the farmer's fields, crops and costs.")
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
