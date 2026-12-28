"""Agent and admin screens: add schemes, review their rules and see who matches."""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable

import streamlit as st
from khetsetu_shared.contracts.common import (
    MatchResponse,
    MatchResult,
    Role,
    SchemeLevel,
    SchemeStatus,
)
from khetsetu_shared.contracts.scheme import MatchRead, SchemeRead, SchemeRules
from streamlit.runtime.uploaded_file_manager import UploadedFile

from app.clients.api_client import ApiError
from app.controllers.agent_controller import AgentController
from app.controllers.outcome import Outcome
from app.controllers.scheme_controller import SchemeController
from app.core.pdf_reader import PdfReadError, read_pdf_text
from app.views.form_helpers import load_page, pick, report
from app.views.rules_text import NO_RESTRICTION, describe_rules
from app.views.scheme_rules_form import STATES, render_rules_form

DEFAULT_DEADLINE_DAYS = 90
VERSION_KEY = "rules_version"
PROPOSAL_KEY = "rules_proposal"
RESULT_ORDER = {MatchResult.ELIGIBLE: 0, MatchResult.MAYBE: 1, MatchResult.NOT_ELIGIBLE: 2}


def render_schemes_view(
    schemes: SchemeController, role: Role, agent: AgentController | None
) -> None:
    """Show the scheme screens in tabs."""
    st.header("Schemes")
    add_tab, rules_tab, matches_tab = st.tabs(["Add scheme", "Rules", "Matches"])
    with add_tab:
        render_add_form(schemes)
    with rules_tab:
        render_rules_tab(schemes, role)
    with matches_tab:
        render_matches_tab(schemes, role, agent)


def render_add_form(schemes: SchemeController) -> None:
    """Add a scheme as pasted text or an uploaded PDF."""
    level = st.selectbox("Level", list(SchemeLevel), key="scheme_level")
    with st.form("scheme_form", clear_on_submit=True):
        name = st.text_input("Scheme name")
        state = st.selectbox("State", STATES) if level == SchemeLevel.STATE else None
        description = st.text_area("Short description (optional)")
        has_deadline = st.checkbox("Has a last date")
        deadline = st.date_input("Last date", dt.date.today() + dt.timedelta(DEFAULT_DEADLINE_DAYS))
        link = st.text_input("Apply link (https://...)")
        text = st.text_area("Scheme text")
        pdf = st.file_uploader("or a PDF of the scheme", type="pdf")
        if not st.form_submit_button("Add scheme"):
            return
    source_text = _source_text(text, pdf)
    if source_text is None:
        return
    values = {
        "name": name,
        "level": level,
        "state": state,
        "description": description,
        "deadline": deadline if has_deadline else None,
        "link": link or None,
        "source_text": source_text,
    }
    report(schemes.create_scheme(values))


def _source_text(text: str, pdf: UploadedFile | None) -> str | None:
    if pdf is None:
        return text
    try:
        return "\n".join(part for part in (text, read_pdf_text(pdf.getvalue())) if part)
    except PdfReadError as error:
        st.error(str(error))
        return None


def render_rules_tab(schemes: SchemeController, role: Role) -> None:
    """Review the AI's proposed rules, save them, and let an admin approve."""
    scheme = pick_scheme(schemes, None, "rules_scheme")
    if scheme is None:
        return
    st.caption(f"Status: {scheme.status}")
    if scheme.description:
        st.write(scheme.description)
    with st.expander("Full scheme text"):
        st.text(scheme.source_text)
    saved = _saved_rules(schemes, scheme)
    if scheme.status != SchemeStatus.DRAFT:
        st.subheader("Who can get this scheme")
        _show_rules(saved)
        if role == Role.ADMIN and scheme.status == SchemeStatus.APPROVED:
            _admin_button("Close scheme", lambda: schemes.close(scheme.id))
        return
    _render_draft(schemes, scheme, saved, role)


def _render_draft(
    schemes: SchemeController, scheme: SchemeRead, saved: SchemeRules | None, role: Role
) -> None:
    if st.button("Propose rules with AI", key="propose"):
        proposal = schemes.propose_rules(scheme.id)
        if proposal.error:
            st.error(proposal.error)
        else:
            st.session_state[PROPOSAL_KEY] = (scheme.id, proposal.rules)
            st.session_state[VERSION_KEY] = st.session_state.get(VERSION_KEY, 0) + 1
    st.caption("Check every value against the scheme text before saving")
    rules = _starting_rules(scheme, saved)
    if render_rules_form(schemes, scheme, rules, st.session_state.get(VERSION_KEY, 0)):
        st.rerun()
    if role == Role.ADMIN and saved is not None:
        _admin_button("Approve and go live", lambda: schemes.approve(scheme.id))


def _starting_rules(scheme: SchemeRead, saved: SchemeRules | None) -> SchemeRules:
    proposal = st.session_state.get(PROPOSAL_KEY)
    if proposal and proposal[0] == scheme.id:
        return proposal[1]
    return saved or SchemeRules()


def _saved_rules(schemes: SchemeController, scheme: SchemeRead) -> SchemeRules | None:
    try:
        return schemes.saved_rules(scheme.id)
    except ApiError as error:
        st.error(error.message)
        st.stop()


def _show_rules(rules: SchemeRules | None) -> None:
    if rules is None:
        st.info("No rules were saved")
    else:
        for line in describe_rules(rules) or [NO_RESTRICTION]:
            st.markdown(f"- {line}")


def _admin_button(label: str, action: Callable[[], Outcome]) -> None:
    if st.button(label, key=f"admin_{label}"):
        report(action())
        st.rerun()


def pick_scheme(
    schemes: SchemeController, status: SchemeStatus | None, key: str
) -> SchemeRead | None:
    """Let the person choose a scheme, optionally only of one status."""
    items = load_page(lambda: schemes.list_schemes(status))
    scheme = pick("Scheme", items, lambda item: f"{item.name} ({item.status})", key=key)
    if scheme is None:
        st.info("No schemes yet")
    return scheme


def render_matches_tab(
    schemes: SchemeController, role: Role, agent: AgentController | None
) -> None:
    """Show how farmers stand against a live scheme, and let the agent record Applied."""
    scheme = pick_scheme(schemes, SchemeStatus.APPROVED, "matches_scheme")
    if scheme is None:
        return
    matches = sorted(
        load_page(lambda: schemes.matches(scheme.id)),
        key=lambda match: (RESULT_ORDER[match.result], match.farmer_name),
    )
    st.dataframe([_row(match) for match in matches], hide_index=True)
    if role == Role.AGENT and agent is not None:
        _render_agent_actions(schemes, scheme, matches, agent)


def _row(match: MatchRead) -> dict:
    return {
        "Farmer": match.farmer_name,
        "Result": match.result,
        "Reasons": "; ".join(match.reasons),
        "Details needed": ", ".join(match.missing_fields),
        "Response": match.response,
    }


def _render_agent_actions(
    schemes: SchemeController, scheme: SchemeRead, matches: list[MatchRead], agent: AgentController
) -> None:
    match = pick("Farmer", matches, lambda item: item.farmer_name)
    if match is not None:
        applied, declined = st.columns(2)
        if applied.button("Applied", key="applied"):
            report(schemes.set_response(scheme.id, match.farmer_id, MatchResponse.APPLIED))
        if declined.button("Not interested", key="declined"):
            report(schemes.set_response(scheme.id, match.farmer_id, MatchResponse.NOT_INTERESTED))
    farmer = pick("Check a farmer again", load_page(agent.list_farmers), lambda item: item.name)
    if farmer is not None and st.button("Check against live schemes", key="refresh"):
        report(schemes.refresh_farmer(farmer.id))
