import json
import time
from typing import Any, Optional

import redis

from app.core.config import get_settings


class CacheBackend:
    """Redis wrapper with safe degraded fallback when Redis is unavailable."""

    def __init__(self) -> None:
        settings = get_settings()
        self._memory_store: dict[str, tuple[str, float]] = {}
        self._client: Optional[redis.Redis] = None
        self._redis_error: Optional[str] = None
        try:
            client = redis.Redis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                socket_connect_timeout=1.5,
                socket_timeout=1.5,
            )
            client.ping()
            self._client = client
        except Exception as exc:  # pragma: no cover - depends on external Redis
            self._redis_error = str(exc)
            self._client = None

    @property
    def is_redis_connected(self) -> bool:
        if self._client is None:
            return False
        try:
            return bool(self._client.ping())
        except Exception:
            return False

    def health_status(self) -> str:
        if self.is_redis_connected:
            return "healthy (Redis connected)"
        settings = get_settings()
        if settings.USE_IN_MEMORY_CACHE_FALLBACK:
            return "degraded (in-memory fallback active; Redis unreachable)"
        return f"unavailable ({self._redis_error or 'Redis unreachable'})"

    def get_json(self, key: str) -> Optional[Any]:
        raw = self.get_str(key)
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return None

    def set_json(self, key: str, value: Any, ttl_seconds: int = 1800) -> None:
        self.set_str(key, json.dumps(value), ttl_seconds=ttl_seconds)

    def get_str(self, key: str) -> Optional[str]:
        if self._client is not None:
            try:
                return self._client.get(key)
            except Exception:
                pass
        entry = self._memory_store.get(key)
        if not entry:
            return None
        val, expires_at = entry
        if expires_at and time.time() > expires_at:
            self._memory_store.pop(key, None)
            return None
        return val

    def set_str(self, key: str, value: str, ttl_seconds: int = 1800) -> None:
        if self._client is not None:
            try:
                self._client.setex(key, ttl_seconds, value)
                return
            except Exception:
                pass
        expires_at = time.time() + ttl_seconds if ttl_seconds > 0 else 0.0
        self._memory_store[key] = (value, expires_at)

    def delete(self, key: str) -> None:
        if self._client is not None:
            try:
                self._client.delete(key)
            except Exception:
                pass
        self._memory_store.pop(key, None)

    def check_rate_limit(self, bucket_key: str, limit: int, window_seconds: int) -> bool:
        """Returns True if allowed, False if rate limit exceeded."""
        if self._client is not None:
            try:
                current = self._client.incr(bucket_key)
                if current == 1:
                    self._client.expire(bucket_key, window_seconds)
                return int(current) <= limit
            except Exception:
                pass
        now = time.time()
        raw = self.get_str(bucket_key)
        if raw is None:
            self.set_str(bucket_key, json.dumps({"c": 1, "exp": now + window_seconds}), window_seconds)
            return True
        data = json.loads(raw)
        if now > data["exp"]:
            self.set_str(bucket_key, json.dumps({"c": 1, "exp": now + window_seconds}), window_seconds)
            return True
        data["c"] += 1
        rem = max(1, int(data["exp"] - now))
        self.set_str(bucket_key, json.dumps(data), rem)
        return data["c"] <= limit


cache_backend = CacheBackend()
