import asyncio
import time
from typing import Any

from app.cache.base import Cache


class InMemoryTTLCache(Cache):
    """In-memory ``Cache`` implementation used by tests (production uses Redis)."""

    def __init__(self) -> None:
        self._store: dict[str, tuple[float, dict[str, Any]]] = {}
        self._lock = asyncio.Lock()

    async def get(self, key: str) -> dict[str, Any] | None:
        async with self._lock:
            entry = self._store.get(key)
            if entry is None:
                return None
            expires_at, value = entry
            if expires_at < time.monotonic():
                self._store.pop(key, None)
                return None
            return value

    async def set(self, key: str, value: dict[str, Any], ttl: int) -> None:
        async with self._lock:
            self._store[key] = (time.monotonic() + ttl, value)
