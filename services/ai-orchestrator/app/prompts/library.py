"""Prompt and message files, one folder per language (NFR-9)."""

from __future__ import annotations

import json
from functools import cache
from pathlib import Path

from khetsetu_shared.contracts.common import Language

PROMPT_ROOT = Path(__file__).resolve().parent
MESSAGES_FILE = "messages.json"


class PromptLibrary:
    """Reads prompts and user-facing messages for a language."""

    def __init__(self, root: Path = PROMPT_ROOT) -> None:
        """Use the folder that holds one subfolder per language."""
        self._root = root

    def prompt(self, language: Language, name: str, **values: str) -> str:
        """Return a prompt with its placeholders filled."""
        text = (self._folder(language) / f"{name}.txt").read_text(encoding="utf-8")
        return text.format(**values)

    def message(self, language: Language, key: str, **values: str) -> str:
        """Return a user-facing message with its placeholders filled."""
        return self._messages(language)[key].format(**values)

    def words(self, language: Language, key: str) -> list[str]:
        """Return a list kept in the message file, such as the words that need an agent check."""
        return self._messages(language)[key]

    def kind_label(self, language: Language, kind: str) -> str:
        """Return the word for farmer, field or crop."""
        return self._messages(language)["kinds"][kind]

    def field_label(self, language: Language, field: str) -> str:
        """Return the words for a form field."""
        return self._messages(language)["fields"][field]

    def _folder(self, language: Language) -> Path:
        return self._root / language.value.lower()

    def _messages(self, language: Language) -> dict:
        return _load_messages(self._folder(language) / MESSAGES_FILE)


@cache
def _load_messages(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))
