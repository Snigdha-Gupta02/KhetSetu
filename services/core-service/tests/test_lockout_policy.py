from datetime import UTC, datetime, timedelta

from app.domain.login import LoginState
from app.services.lockout_policy import LockoutPolicy

NOW = datetime(2030, 1, 1, tzinfo=UTC)
policy = LockoutPolicy(max_failed_logins=3, lockout_duration=timedelta(minutes=15))


def test_failures_below_limit_only_count():
    state = policy.after_failure(LoginState(1, None), NOW)
    assert state == LoginState(2, None)
    assert not policy.is_locked(state, NOW)


def test_reaching_limit_locks_and_resets_counter():
    state = policy.after_failure(LoginState(2, None), NOW)
    assert state == LoginState(0, NOW + timedelta(minutes=15))
    assert policy.is_locked(state, NOW)


def test_lock_expires():
    state = LoginState(0, NOW + timedelta(minutes=15))
    assert not policy.is_locked(state, NOW + timedelta(minutes=15))


def test_success_clears_state():
    assert policy.after_success() == LoginState(0, None)
