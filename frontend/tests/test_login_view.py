from pathlib import Path

from streamlit.testing.v1 import AppTest

MAIN = Path(__file__).resolve().parent.parent / "app" / "main.py"


def test_login_page_renders_staff_form_without_errors():
    app = AppTest.from_file(str(MAIN), default_timeout=30).run()
    assert not app.exception
    assert [field.label for field in app.text_input] == ["Username", "Password"]
    assert app.radio[0].options == ["Field agent or admin", "Farmer"]


def test_farmer_choice_shows_phone_and_pin():
    app = AppTest.from_file(str(MAIN), default_timeout=30).run()
    app.radio[0].set_value("Farmer").run()
    assert [field.label for field in app.text_input] == ["Phone number", "PIN"]
