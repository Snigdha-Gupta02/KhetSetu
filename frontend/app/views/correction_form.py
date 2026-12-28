"""One place to cancel a record that was entered by mistake."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import streamlit as st

from app.controllers.outcome import Outcome
from app.views.form_helpers import pick, report

CORRECTION_KEY = "correction"


@dataclass(frozen=True)
class Correctable:
    """The records of one kind that can be cancelled, and how to cancel one."""

    records: list[Any]
    describe: Callable[[Any], str]
    cancel: Callable[[Any, str], Outcome]


def render_correction(options: dict[str, Correctable]) -> None:
    """Let the agent cancel a wrong record; it stays on file but no longer counts."""
    with st.expander("Correct a mistake"):
        st.caption(
            "A wrong record is not deleted. It is marked as cancelled, with your reason, "
            "and no longer counts in the totals."
        )
        kind = st.selectbox(
            "What was entered wrongly?", list(options), key=f"{CORRECTION_KEY}_kind"
        )
        choice = options[kind]
        record = pick("Which one?", choice.records, choice.describe, key=f"{CORRECTION_KEY}_{kind}")
        if record is None:
            st.caption("Nothing to correct here")
            return
        reason = st.text_input("Why is it wrong?", key=f"{CORRECTION_KEY}_reason")
        if st.button("Cancel this record", key=f"{CORRECTION_KEY}_button"):
            report(choice.cancel(record, reason))
