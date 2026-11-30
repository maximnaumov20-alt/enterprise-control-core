"""Shared, tenant-account-scoped rate limiting for failed MFA proofs."""
from __future__ import annotations

import math
import threading
import time
from typing import Any


class RateLimitBackendUnavailable(RuntimeError):
    """Raised when a shared MFA rate-limit store is required but unavailable."""


class AccountMfaRateLimiter:
    """Fixed-window limiter keyed by immutable organization/user IDs.

    Call retry_after() before checking a proof and record_failure() only after an
    invalid proof. A successful proof must not increment the failure counter.
    Production callers should require Redis so limits are shared across workers.
    """

    _RETRY_SCRIPT = """
    local count = tonumber(redis.call('GET', KEYS[1]) or '0')
    if count >= tonumber(ARGV[1]) then
        local ttl = redis.call('TTL', KEYS[1])
        if ttl > 0 then return ttl end
        return 1
    end
    return 0
    """

    _FAILURE_SCRIPT = """
    local count = redis.call('INCR', KEYS[1])
    if count == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end
    if count >= tonumber(ARGV[2]) then
        local ttl = redis.call('TTL', KEYS[1])
        if ttl > 0 then return ttl end
        return 1
    end
    return 0
    """

    def __init__(
        self,
        *,
        max_attempts: int,
        window_seconds: int,
        redis_client: Any | None = None,
        require_shared_store: bool = True,
    ) -> None:
        if isinstance(max_attempts, bool) or not isinstance(max_attempts, int) or max_attempts < 1:
            raise ValueError("max_attempts must be a positive integer")
        if isinstance(window_seconds, bool) or not isinstance(window_seconds, int) or window_seconds < 1:
            raise ValueError("window_seconds must be a positive integer")
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self.redis_client = redis_client
        self.require_shared_store = require_shared_store
        self._lock = threading.Lock()
        self._buckets: dict[str, tuple[int, float]] = {}

    @staticmethod
    def _key(organization_id: int, user_id: int) -> str:
        for value, name in ((organization_id, "organization_id"), (user_id, "user_id")):
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        return f"ecc:auth:mfa:{organization_id}:{user_id}"

    def _require_backend(self) -> None:
        if self.redis_client is None and self.require_shared_store:
            raise RateLimitBackendUnavailable("Shared MFA rate-limit store is required")

    def retry_after(self, organization_id: int, user_id: int) -> int | None:
        """Return remaining block seconds, or None when another proof may be checked."""
        key = self._key(organization_id, user_id)
        self._require_backend()
        if self.redis_client is not None:
            try:
                result = int(self.redis_client.eval(
                    self._RETRY_SCRIPT, 1, key, self.max_attempts
                ))
            except Exception as exc:
                raise RateLimitBackendUnavailable("Shared MFA rate-limit store failed") from exc
            return max(result, 1) if result > 0 else None

        now = time.monotonic()
        with self._lock:
            bucket = self._buckets.get(key)
            if bucket is None or bucket[1] <= now:
                self._buckets.pop(key, None)
                return None
            count, expires_at = bucket
            if count >= self.max_attempts:
                return max(math.ceil(expires_at - now), 1)
            return None

    def record_failure(self, organization_id: int, user_id: int) -> int | None:
        """Record one invalid proof and return a block duration at the threshold."""
        key = self._key(organization_id, user_id)
        self._require_backend()
        if self.redis_client is not None:
            try:
                result = int(self.redis_client.eval(
                    self._FAILURE_SCRIPT, 1, key,
                    self.window_seconds, self.max_attempts,
                ))
            except Exception as exc:
                raise RateLimitBackendUnavailable("Shared MFA rate-limit store failed") from exc
            return max(result, 1) if result > 0 else None

        now = time.monotonic()
        with self._lock:
            count, expires_at = self._buckets.get(key, (0, now + self.window_seconds))
            if expires_at <= now:
                count, expires_at = 0, now + self.window_seconds
            count += 1
            self._buckets[key] = (count, expires_at)
            if count >= self.max_attempts:
                return max(math.ceil(expires_at - now), 1)
        return None
