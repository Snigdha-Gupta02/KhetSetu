"""The daily jobs: season reminders and scheme matching, called directly (SUP-3, NFR-6)."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from app.services.scheme_matching_service import SchemeMatchingService
from app.services.season_reminder_service import SeasonReminderService

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class DailySummary:
    """What one run of the daily jobs did."""

    reminders_sent: int
    schemes_rechecked: int


class DailyJobs:
    """Runs the jobs once; running again never repeats a notification."""

    def __init__(self, reminders: SeasonReminderService, matching: SchemeMatchingService) -> None:
        """Receive collaborators; none is created here."""
        self._reminders = reminders
        self._matching = matching

    async def run(self) -> DailySummary:
        """Run the season reminders, then check farmers against live schemes."""
        reminders_sent = await self._reminders.run()
        schemes_rechecked = await self._matching.rematch_live()
        summary = DailySummary(reminders_sent, schemes_rechecked)
        logger.info("Daily jobs done: %s", summary)
        return summary
