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
class TaskNotice:
    """The facts a field agent is told about a detail to collect."""

    farmer: str
    scheme: str
    missing: list[str]


@dataclass(frozen=True)
class ReminderNotice:
    """The facts a farmer is told before a season."""

    farmer: str
    field: str
    season: str
    start: str
    days: int
    soil: str
    irrigation: str
    last_crop: str | None
    crops: list[str]
    tasks: list[str]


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

    def agent_task(self, language: Language, notice: TaskNotice) -> Text:
        """Tell a field agent which detail to collect for a farmer (SCH-6)."""
        texts = self._texts[language]
        details = SEPARATOR.join(texts.get(field, field) for field in notice.missing)
        values = {"farmer": notice.farmer, "name": notice.scheme, "missing": details}
        return Text(
            texts["agent_task_title"].format(**values), texts["agent_task_body"].format(**values)
        )

    def first_reminder(self, language: Language, notice: ReminderNotice) -> Text:
        """Give the farmer the plan for a field when a season is coming (RMD-4)."""
        return self._reminder(language, notice, "season_reminder_title")

    def second_reminder(self, language: Language, notice: ReminderNotice) -> Text:
        """Remind the farmer again in the last days before a season (RMD-7)."""
        return self._reminder(language, notice, "season_reminder_second_title")

    def _reminder(self, language: Language, notice: ReminderNotice, title_key: str) -> Text:
        texts = self._texts[language]
        values = {
            "farmer": notice.farmer,
            "field": notice.field,
            "season": texts[f"season_{notice.season}"],
            "start": notice.start,
            "days": notice.days,
            "soil": notice.soil.lower(),
            "irrigation": notice.irrigation.lower(),
            "last": notice.last_crop or texts["no_last_crop"],
            "crops": SEPARATOR.join(notice.crops) or texts["no_suggestions"],
            "tasks": SEPARATOR.join(texts[f"task_{task}"] for task in notice.tasks),
        }
        return Text(
            texts[title_key].format(**values), texts["season_reminder_body"].format(**values)
        )

    def farmer_question(self, language: Language, farmer: str, question: str) -> Text:
        """Give a field agent the question a farmer asked (ADV-4)."""
        texts = self._texts[language]
        values = {"farmer": farmer, "question": question}
        return Text(
            texts["farmer_question_title"].format(**values),
            texts["farmer_question_body"].format(**values),
        )
