"""Streamlit entry point: python -m streamlit run app/main.py (from the frontend folder)."""

from __future__ import annotations

from collections.abc import Callable

import httpx
import streamlit as st
from khetsetu_shared.contracts.common import Role

from app.clients.api_client import ApiClient
from app.clients.chat_api import ChatApi
from app.clients.farm_api import FarmApi
from app.clients.money_api import MoneyApi
from app.clients.scheme_api import NotificationApi, SchemeApi
from app.controllers.admin_controller import AdminController
from app.controllers.agent_controller import AgentController
from app.controllers.chat_controller import ChatController
from app.controllers.inbox_controller import InboxController
from app.controllers.login_controller import LoginController
from app.controllers.money_controller import MoneyController
from app.controllers.scheme_controller import SchemeController
from app.core.chat_session import ChatSession
from app.core.config import FrontendSettings
from app.core.session_manager import SessionManager
from app.views.admin_views import render_agents_view
from app.views.ask_view import render_ask_view
from app.views.balance_sheet_view import render_balance_sheet_view
from app.views.farmer_records_view import render_records_view
from app.views.home_view import render_home_view
from app.views.inbox_view import render_agent_inbox_view, render_inbox_view
from app.views.login_view import render_login_view
from app.views.master_view import render_master_view
from app.views.my_money_view import render_my_money_view
from app.views.records_page import render_records_page
from app.views.register_view import render_register_view
from app.views.schemes_view import render_schemes_view

HOME = "Home"


@st.cache_resource
def build_api_client() -> ApiClient:
    """Create one gateway client shared by all sessions."""
    settings = FrontendSettings()
    http_client = httpx.Client(
        base_url=settings.gateway_url, timeout=settings.request_timeout_seconds
    )
    return ApiClient(http_client)


def build_chat(
    api_client: ApiClient, session: SessionManager
) -> tuple[ChatSession, ChatController]:
    """Create the conversation state and the controller that sends messages."""
    chat_session = ChatSession(st.session_state)
    return chat_session, ChatController(ChatApi(api_client), session, chat_session)


def build_pages(role: Role | None, session: SessionManager) -> dict[str, Callable[[], None]]:
    """Return the screens a role may open, by menu label."""
    farm_api = FarmApi(build_api_client())
    api_client = build_api_client()
    money = MoneyController(MoneyApi(api_client), session)
    schemes = SchemeController(SchemeApi(api_client), session)
    inbox = InboxController(NotificationApi(api_client), session)
    pages: dict[str, Callable[[], None]] = {HOME: lambda: render_home_view(session)}
    if role == Role.ADMIN:
        admin = AdminController(farm_api, session)
        pages["Field agents"] = lambda: render_agents_view(admin)
        pages["Master data"] = lambda: render_master_view(admin, money)
        pages["Schemes"] = lambda: render_schemes_view(schemes, Role.ADMIN, None)
    elif role == Role.AGENT:
        agent = AgentController(farm_api, session)
        chat_session, chat = build_chat(api_client, session)
        pages["Register a farmer"] = lambda: render_register_view(agent)
        pages["Add records"] = lambda: render_records_page(agent, money, chat, chat_session)
        pages["My farmers"] = lambda: render_records_view(agent, money)
        pages["Balance sheet"] = lambda: render_balance_sheet_view(agent, money)
        pages["Schemes"] = lambda: render_schemes_view(schemes, Role.AGENT, agent)
        pages["Inbox"] = lambda: render_agent_inbox_view(inbox)
    elif role == Role.FARMER:
        pages["My money"] = lambda: render_my_money_view(money)
        chat_session, chat = build_chat(api_client, session)
        pages["Ask"] = lambda: render_ask_view(chat, chat_session, inbox)
        pages["Inbox"] = lambda: render_inbox_view(inbox)
    return pages


def render_app(session: SessionManager, login: LoginController) -> None:
    """Show the menu for the logged-in role and the chosen screen."""
    pages = build_pages(session.current_role(), session)
    choice = st.sidebar.radio("Menu", list(pages))
    if st.sidebar.button("Log out"):
        login.log_out()
        st.rerun()
    pages[choice]()


def main() -> None:
    """Show the login page, or the app once logged in."""
    st.set_page_config(page_title="KhetSetu")
    session = SessionManager(st.session_state)
    login = LoginController(build_api_client(), session)
    if session.is_logged_in():
        render_app(session, login)
    else:
        render_login_view(login)


main()
