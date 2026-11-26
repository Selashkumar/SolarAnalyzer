"""
Lightweight in-memory TTL cache for read-heavy endpoints (/api/statistics, /api/sites).
Automatically invalidated on POST /api/analyze and POST /api/sites/upload.
"""
import time
from threading import Lock
from typing import Any, Optional


class TTLCache:
    """Thread-safe in-memory key-value cache with time-to-live expiration."""

    def __init__(self, ttl_seconds: int = 60):
        self.ttl_seconds = ttl_seconds
        self._store: dict[str, tuple[float, Any]] = {}
        self._lock = Lock()

    def get(self, key: str) -> Optional[Any]:
        with self._lock:
            entry = self._store.get(key)
            if not entry:
                return None
            expires_at, value = entry
            if time.monotonic() > expires_at:
                del self._store[key]
                return None
            return value

    def set(self, key: str, value: Any) -> None:
        with self._lock:
            self._store[key] = (time.monotonic() + self.ttl_seconds, value)

    def invalidate_all(self) -> None:
        with self._lock:
            self._store.clear()


api_cache = TTLCache(ttl_seconds=60)
