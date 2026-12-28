"""Database access for application settings."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.income_models import AppSetting


class SettingRepository:
    """Reads and writes the app_settings table."""

    def __init__(self, session: AsyncSession) -> None:
        """Use the session of the current unit of work."""
        self._session = session

    async def get(self, key: str) -> str | None:
        """Return the value of a setting, or None if it was never set."""
        setting = await self._session.get(AppSetting, key)
        return setting.value if setting else None

    async def set(self, key: str, value: str, updated_by: UUID) -> None:
        """Create or change a setting."""
        await self._session.merge(AppSetting(key=key, value=value, updated_by=updated_by))
