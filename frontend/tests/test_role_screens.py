from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

MAIN = Path(__file__).resolve().parent.parent / "app" / "main.py"
MENUS = {
    "ADMIN": ["Home", "Field agents", "Master data", "Schemes"],
    "AGENT": [
        "Home",
        "Register a farmer",
        "Add records",
        "My farmers",
        "Balance sheet",
        "Schemes",
        "Inbox",
    ],
    "FARMER": ["Home", "My money", "Ask", "Inbox"],
}


def logged_in(role: str) -> AppTest:
    app = AppTest.from_file(str(MAIN), default_timeout=30)
    app.session_state["access_token"] = "token"
    app.session_state["role"] = role
    return app.run()


@pytest.mark.parametrize("role", MENUS)
def test_menu_matches_the_role(role):
    app = logged_in(role)
    assert not app.exception
    assert app.sidebar.radio[0].options == MENUS[role]


@pytest.mark.parametrize("role, page", [("ADMIN", "Field agents"), ("AGENT", "My farmers")])
def test_screens_show_a_failed_load_as_an_error(role, page):
    app = logged_in(role)
    app.sidebar.radio[0].set_value(page).run()
    assert not app.exception
    assert len(app.error) == 1
