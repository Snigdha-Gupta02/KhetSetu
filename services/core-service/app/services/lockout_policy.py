"""Decides when repeated failed logins lock an account."""

from __future__ import annotations

from datetime import datetime, timedelta

from app.domain.login import LoginState


class LockoutPolicy:
    """Locks an account for a while after too many failed logins."""

    def __init__(self, max_failed_logins: int, lockout_duration: timedelta) -> None:
        """Set the failure limit and how long a lock lasts."""
        self._max_failed_logins = max_failed_logins
        self._lockout_duration = lockout_duration

    def is_locked(self, state: LoginState, now: datetime) -> bool:
        """Return True while the lock has not expired."""
        return state.locked_until is not None and now < state.locked_until

    def after_failure(self, state: LoginState, now: datetime) -> LoginState:
        """Return the state after one more failed login."""
        failures = state.failed_login_count + 1
        if failures >= self._max_failed_logins:
            return LoginState(0, now + self._lockout_duration)
        return LoginState(failures, state.locked_until)

    def after_success(self) -> LoginState:
        """Return the clean state after a successful login."""
        return LoginState(0, None)
