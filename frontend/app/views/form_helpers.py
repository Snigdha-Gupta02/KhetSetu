"""Shared pieces of the data entry screens."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import TypeVar

import streamlit as st
from khetsetu_shared.contracts.common import Page
from pydantic import BaseModel

from app.clients.api_client import ApiError
from app.controllers.outcome import Outcome

SAVED_MESSAGE = "Saved"
CONFIRM_LABEL = "Yes, save anyway"
CANCEL_LABEL = "Cancel"
ItemT = TypeVar("ItemT")
ACKNOWLEDGE_KEY = "acknowledge_warnings"


def load_page(load: Callable[[], Page[ItemT]]) -> list[ItemT]:
    """Return the items of a page; show the error and stop the screen on failure."""
    try:
        page = load()
    except ApiError as error:
        st.error(error.message)
        st.stop()
    if page.total > len(page.items):
        st.caption(f"Showing {len(page.items)} of {page.total}")
    return page.items


def show_table(items: Sequence[BaseModel], empty_message: str) -> None:
    """Show records as a table, or a message when there are none."""
    if items:
        st.dataframe([item.model_dump(mode="json") for item in items], hide_index=True)
    else:
        st.info(empty_message)


def show_rows(rows: list[dict], empty_message: str) -> None:
    """Show rows as a table, or a message when there are none."""
    if rows:
        st.dataframe(rows, hide_index=True)
    else:
        st.info(empty_message)


def pick(
    label: str, items: Sequence[ItemT], describe: Callable[[ItemT], str], key: str | None = None
) -> ItemT | None:
    """Let the person choose one record; None when the list is empty."""
    if not items:
        return None
    index = st.selectbox(
        label, range(len(items)), format_func=lambda i: describe(items[i]), key=key
    )
    return items[index]


def submit_values(key: str, values: dict, save: Callable[[dict], Outcome]) -> None:
    """Save the values, or park them until the person confirms a warning."""
    outcome = save(values)
    if outcome.warning:
        st.session_state[key] = (outcome.warning, values)
    else:
        st.session_state.pop(key, None)
        report(outcome)


def render_pending_warning(key: str, save: Callable[[dict], Outcome]) -> None:
    """Show a parked warning with buttons to save anyway or cancel."""
    pending = st.session_state.get(key)
    if pending is None:
        return
    message, values = pending
    st.warning(message)
    confirm, cancel = st.columns(2)
    if confirm.button(CONFIRM_LABEL, key=f"{key}_confirm"):
        st.session_state.pop(key)
        report(save({**values, ACKNOWLEDGE_KEY: True}))
    if cancel.button(CANCEL_LABEL, key=f"{key}_cancel"):
        st.session_state.pop(key)
        st.rerun()


def report(outcome: Outcome) -> None:
    """Show the result of a save."""
    if outcome.error:
        st.error(outcome.error)
    else:
        st.success(SAVED_MESSAGE)


def render_void_form(
    label: str,
    items: Sequence[ItemT],
    describe: Callable[[ItemT], str],
    void: Callable[[ItemT, str], Outcome],
) -> None:
    """Show a reason box and button that voids the chosen record."""
    with st.expander(f"Void {label}"):
        record = pick("Record", items, describe, key=f"void_{label}_record")
        if record is None:
            st.caption("Nothing to void")
            return
        reason = st.text_input("Reason", key=f"void_{label}_reason")
        if st.button("Void", key=f"void_{label}_button"):
            report(void(record, reason))
