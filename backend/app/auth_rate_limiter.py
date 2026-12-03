from __future__ import annotations

import threading
import time

from redis import Redis


class LoginRateLimiter:
    """Fixed-window login limiter. Redis is shared across API workers in production."""

    def __init__(self, max_attempts: int, window_seconds: int, redis_client: Redis | None = None):
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self.redis_client = redis_client
        self._lock = threading.Lock()
        self._buckets: dict[str, tuple[int, float]] = {}
        self._checks_since_cleanup = 0

    def check(self, key: str) -> int | None:
        if self.redis_client is not None:
            count, ttl = self.redis_client.eval(
                """
                local count = redis.call('INCR', KEYS[1])
                if count == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end
                return {count, redis.call('TTL', KEYS[1])}
                """,
                1, key, self.window_seconds,
            )
            return max(int(ttl), 1) if int(count) > self.max_attempts else None

        now = time.monotonic()
        with self._lock:
            # Bound memory use when Redis is unavailable by pruning expired client buckets.
            self._checks_since_cleanup += 1
            if self._checks_since_cleanup >= 256:
                self._buckets = {
                    bucket_key: bucket
                    for bucket_key, bucket in self._buckets.items()
                    if bucket[1] > now
                }
                self._checks_since_cleanup = 0

            count, expires_at = self._buckets.get(key, (0, now + self.window_seconds))
            if now >= expires_at:
                count, expires_at = 0, now + self.window_seconds
            count += 1
            self._buckets[key] = (count, expires_at)
            if count > self.max_attempts:
                return max(int(expires_at - now + 0.999), 1)
        return None

    def is_limited(self, key: str) -> int | None:
        """Check the account failure bucket without consuming an attempt."""
        if self.redis_client is not None:
            count, ttl = self.redis_client.eval(
                """
                local count = tonumber(redis.call('GET', KEYS[1]) or '0')
                return {count, redis.call('TTL', KEYS[1])}
                """,
                1, key,
            )
            return max(int(ttl), 1) if int(count) >= self.max_attempts else None

        now = time.monotonic()
        with self._lock:
            bucket = self._buckets.get(key)
            if bucket is None:
                return None
            count, expires_at = bucket
            if now >= expires_at:
                self._buckets.pop(key, None)
                return None
            if count >= self.max_attempts:
                return max(int(expires_at - now + 0.999), 1)
        return None

    def record_failure(self, key: str) -> int | None:
        """Consume one failed-authentication attempt in the fixed window."""
        return self.check(key)

