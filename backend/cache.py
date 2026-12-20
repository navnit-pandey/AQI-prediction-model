from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from threading import Lock
from typing import Generic, TypeVar

T = TypeVar("T")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


@dataclass
class _CacheEntry(Generic[T]):
    expires_at: datetime
    value: T


class TTLCache(Generic[T]):
    def __init__(self, max_entries: int = 256) -> None:
        if max_entries < 1:
            raise ValueError("max_entries must be positive")
        self._max_entries = max_entries
        self._store: OrderedDict[str, _CacheEntry[T]] = OrderedDict()
        self._lock = Lock()

    def get(self, key: str) -> T | None:
        with self._lock:
            entry = self._store.get(key)
            if not entry:
                return None
            if _utcnow() >= entry.expires_at:
                self._store.pop(key, None)
                return None
            self._store.move_to_end(key)
            return entry.value

    def set(self, key: str, value: T, ttl_seconds: int) -> None:
        with self._lock:
            now = _utcnow()
            expired = [k for k, entry in self._store.items() if now >= entry.expires_at]
            for expired_key in expired:
                self._store.pop(expired_key)
            self._store.pop(key, None)
            if len(self._store) >= self._max_entries:
                self._store.popitem(last=False)
            self._store[key] = _CacheEntry(
                expires_at=now + timedelta(seconds=max(1, ttl_seconds)),
                value=value,
            )
