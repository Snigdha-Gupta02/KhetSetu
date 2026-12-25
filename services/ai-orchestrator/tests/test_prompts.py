import json

import pytest
from app.prompts.library import PROMPT_ROOT, PromptLibrary
from khetsetu_shared.contracts.common import Language


def test_every_language_has_the_same_files_and_message_keys():
    languages = [
        folder
        for folder in PROMPT_ROOT.iterdir()
        if folder.is_dir() and folder.name != "__pycache__"
    ]
    assert {folder.name for folder in languages} == {
        language.value.lower() for language in Language
    }
    files = {folder.name: sorted(path.name for path in folder.iterdir()) for folder in languages}
    assert files["en"] == files["hi"]
    messages = {
        folder.name: json.loads((folder / "messages.json").read_text(encoding="utf-8"))
        for folder in languages
    }
    assert messages["en"].keys() == messages["hi"].keys()
    assert messages["en"]["fields"].keys() == messages["hi"]["fields"].keys()
    assert messages["en"]["kinds"].keys() == messages["hi"]["kinds"].keys()


@pytest.mark.parametrize("language", list(Language))
def test_prompts_and_messages_fill_their_placeholders(language):
    library = PromptLibrary()
    assert "2026-01-10" in library.prompt(language, "extract", today="2026-01-10")
    assert library.prompt(language, "classify")
    assert "Ramesh" in library.message(
        language,
        "summary_expense",
        farmer="Ramesh",
        field="F",
        category="SEED",
        item="i",
        quantity="1",
        amount="2",
        date="d",
    )
