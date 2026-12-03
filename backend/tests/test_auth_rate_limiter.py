import time

from app.auth_rate_limiter import LoginRateLimiter


class FakeRedis:
    def __init__(self) -> None:
        self.values: dict[str, tuple[int, float]] = {}

    def eval(self, script: str, _numkeys: int, key: str, *args: int) -> list[int]:
        now = time.monotonic()
        value = self.values.get(key)
        if value is not None and value[1] <= now:
            self.values.pop(key, None)
            value = None

        if "redis.call('GET'" in script:
            count = value[0] if value else 0
            ttl = max(int(value[1] - now), 1) if value else -2
            return [count, ttl]

        count, expires_at = value if value else (0, now + int(args[0]))
        count += 1
        self.values[key] = (count, expires_at)
        return [count, max(int(expires_at - now), 1)]


def test_local_fixed_window_blocks_only_after_limit() -> None:
    limiter = LoginRateLimiter(max_attempts=2, window_seconds=30)
    assert limiter.check("client") is None
    assert limiter.check("client") is None
    assert limiter.check("client") == 30


def test_account_precheck_does_not_consume_attempts() -> None:
    limiter = LoginRateLimiter(max_attempts=2, window_seconds=30)
    assert limiter.is_limited("account") is None
    assert limiter.record_failure("account") is None
    assert limiter.is_limited("account") is None
    assert limiter.record_failure("account") is None
    assert limiter.is_limited("account") is not None


def test_local_window_expires(monkeypatch) -> None:
    now = [100.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    limiter = LoginRateLimiter(max_attempts=1, window_seconds=30)
    assert limiter.check("client") is None
    assert limiter.check("client") == 30
    now[0] = 131.0
    assert limiter.check("client") is None


def test_redis_backend_uses_fixed_window_and_read_only_precheck(monkeypatch) -> None:
    now = [100.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])
    redis = FakeRedis()
    limiter = LoginRateLimiter(max_attempts=2, window_seconds=30, redis_client=redis)
    assert limiter.is_limited("account") is None
    assert limiter.check("account") is None
    assert limiter.is_limited("account") is None
    assert limiter.check("account") is None
    assert limiter.is_limited("account") == 30
    assert limiter.record_failure("account") == 30
