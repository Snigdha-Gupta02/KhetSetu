"""Farmer and agent screen: notifications, with opening marking them read."""

from __future__ import annotations

import streamlit as st
from khetsetu_shared.contracts.common import NotificationStatus
from khetsetu_shared.contracts.notification import NotificationRead

from app.clients.api_client import ApiError
from app.controllers.inbox_controller import InboxController
from app.views.form_helpers import report

OPENED_KEY = "opened_notifications"
OPEN_LABEL = "Open"


def render_inbox_view(inbox: InboxController) -> None:
    """Show the person's notifications."""
    st.header("Inbox")
    render_notifications(inbox)


def render_agent_inbox_view(inbox: InboxController) -> None:
    """Show an agent's notifications and the reminders sent to their farmers."""
    st.header("Inbox")
    inbox_tab, reminders_tab = st.tabs(["My inbox", "Reminders sent"])
    with inbox_tab:
        render_notifications(inbox)
    with reminders_tab:
        render_reminders(inbox)


def render_reminders(inbox: InboxController) -> None:
    """Show which season reminders were sent to the agent's farmers (RMD-6)."""
    try:
        reminders = inbox.reminders().items
    except ApiError as error:
        st.error(error.message)
        return
    if not reminders:
        st.info("No season reminders sent yet")
        return
    rows = [
        {"Farmer": r.farmer_name, "Reminder": r.title, "Sent": r.created_at, "Status": r.status}
        for r in reminders
    ]
    st.dataframe(rows, hide_index=True)


def render_notifications(inbox: InboxController) -> None:
    """Show the person's notifications, newest first, with the unread count."""
    try:
        page = inbox.notifications()
        unread = inbox.unread_count()
    except ApiError as error:
        st.error(error.message)
        return
    st.caption(f"{unread} unread")
    if not page.items:
        st.info("No notifications yet")
    opened: set[str] = st.session_state.setdefault(OPENED_KEY, set())
    for item in page.items:
        render_notification(inbox, item, opened)


def render_notification(inbox: InboxController, item: NotificationRead, opened: set[str]) -> None:
    """Show one notification; its text appears once it is opened."""
    is_new = item.status == NotificationStatus.UNREAD
    title_column, button_column = st.columns([5, 1])
    title_column.markdown(f"**{item.title}**" if is_new else item.title)
    title_column.caption(item.created_at.strftime("%d %b %Y %H:%M"))
    if button_column.button(OPEN_LABEL, key=f"open_{item.id}"):
        outcome = inbox.open_notification(item.id)
        report(outcome) if outcome.error else opened.add(str(item.id))
        st.rerun()
    if str(item.id) in opened:
        st.info(item.body)
