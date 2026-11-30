import time

import pytest

from app.mfa_rate_limiter import AccountMfaRateLimiter, RateLimitBackendUnavailable


class FakeRedis:
    def __init__(self):
        self.data = {}

    def eval(self, script, _numkeys, key, *args):
        now = time.monotonic()
        value = self.data.get(key)
        if value is not None and value[1] <= now:
            self.data.pop(key, None)
            value = None
        if "redis.call('GET'" in script:
            count = value[0] if value else 0
            return max(int(value[1] - now), 1) if count >= int(args[0]) and value else 0
        count, expires_at = value if value else (0, now + int(args[0]))
        count += 1
        self.data[key] = (count, expires_at)
        return max(int(expires_at - now), 1) if count >= int(args[1]) else 0


class BrokenRedis:
    def eval(self, *_args):
        raise ConnectionError("Redis unavailable")


def test_account_limiter_counts_only_explicit_failures_and_blocks_at_threshold():
    limiter = AccountMfaRateLimiter(
        max_attempts=3, window_seconds=60, redis_client=FakeRedis()
    )
    assert limiter.retry_after(7, 11) is None
    assert limiter.record_failure(7, 11) is None
    assert limiter.retry_after(7, 11) is None
    assert limiter.record_failure(7, 11) is None
    retry_after = limiter.record_failure(7, 11)
    assert retry_after is not None and retry_after > 0
    assert limiter.retry_after(7, 11) is not None


def test_limits_are_isolated_by_organization_and_user():
    limiter = AccountMfaRateLimiter(
        max_attempts=1, window_seconds=60, redis_client=FakeRedis()
    )
    assert limiter.record_failure(7, 11) is not None
    assert limiter.retry_after(7, 11) is not None
    assert limiter.retry_after(8, 11) is None
    assert limiter.retry_after(7, 12) is None


def test_local_development_backend_expires(monkeypatch):
    now = [100.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    limiter = AccountMfaRateLimiter(
        max_attempts=2, window_seconds=30, require_shared_store=False
    )
    assert limiter.record_failure(1, 1) is None
    assert limiter.record_failure(1, 1) == 30
    now[0] = 131.0
    assert limiter.retry_after(1, 1) is None


def test_missing_shared_backend_fails_closed():
    limiter = AccountMfaRateLimiter(
        max_attempts=5, window_seconds=300, require_shared_store=True
    )
    with pytest.raises(RateLimitBackendUnavailable):
        limiter.retry_after(1, 1)
    with pytest.raises(RateLimitBackendUnavailable):
        limiter.record_failure(1, 1)


def test_shared_backend_failure_fails_closed():
    limiter = AccountMfaRateLimiter(
        max_attempts=5, window_seconds=300, redis_client=BrokenRedis()
    )
    with pytest.raises(RateLimitBackendUnavailable):
        limiter.retry_after(1, 1)
    with pytest.raises(RateLimitBackendUnavailable):
        limiter.record_failure(1, 1)


@pytest.mark.parametrize("organization_id,user_id", [(0, 1), (1, 0), (True, 1), (1, False)])
def test_invalid_account_identifiers_are_rejected(organization_id, user_id):
    limiter = AccountMfaRateLimiter(
        max_attempts=5, window_seconds=300, require_shared_store=False
    )
    with pytest.raises(ValueError):
        limiter.retry_after(organization_id, user_id)


@pytest.mark.parametrize("max_attempts,window_seconds", [(0, 1), (1, 0), (True, 10), (10, False)])
def test_invalid_configuration_is_rejected(max_attempts, window_seconds):
    with pytest.raises(ValueError):
        AccountMfaRateLimiter(
            max_attempts=max_attempts,
            window_seconds=window_seconds,
            require_shared_store=False,
        )
