"""Notification texts in each language (NTF-5); a new language needs only a new JSON file."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from khetsetu_shared.contracts.common import Language

TEMPLATE_DIR = Path(__file__).parent / "templates"
SEPARATOR = ", "


@dataclass(frozen=True)
class SchemeNotice:
    """The facts an eligible farmer is told about a scheme."""

    farmer: str
    scheme: str
    benefit: str
    documents: list[str]
    deadline: str | None
    link: str | None


@dataclass(frozen=True)
class Text:
    """A notification's title and body."""

    title: str
    body: str


class NotificationTemplates:
    """Fills the message templates of a language."""

    def __init__(self) -> None:
        """Load every language file."""
        self._texts = {
            language: json.loads(self._path(language).read_text("utf-8")) for language in Language
        }

    @staticmethod
    def _path(language: Language) -> Path:
        return TEMPLATE_DIR / f"{language.value.lower()}.json"

    def scheme_match(self, language: Language, notice: SchemeNotice) -> Text:
        """Tell an eligible farmer about a scheme (SCH-5)."""
        texts = self._texts[language]
        values = {
            "farmer": notice.farmer,
            "name": notice.scheme,
            "benefit": notice.benefit or texts["no_benefit"],
            "documents": SEPARATOR.join(notice.documents) or texts["no_documents"],
            "deadline": notice.deadline or texts["no_deadline"],
            "link": notice.link or texts["no_link"],
        }
        return Text(
            texts["scheme_match_title"].format(**values),
            texts["scheme_match_body"].format(**values),
        )

    def agent_task(self, language: Language, farmer: str, scheme: str, missing: list[str]) -> Text:
        """Tell a field agent which detail to collect for a farmer (SCH-6)."""
        texts = self._texts[language]
        details = SEPARATOR.join(texts.get(field, field) for field in missing)
        values = {"farmer": farmer, "name": scheme, "missing": details}
        return Text(
            texts["agent_task_title"].format(**values), texts["agent_task_body"].format(**values)
        )
