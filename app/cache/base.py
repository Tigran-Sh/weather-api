from abc import ABC, abstractmethod
from typing import Any


class Cache(ABC):
    """Key/value cache with per-entry TTL.

    Implementations must store JSON-serializable values and expire them after
    ``ttl`` seconds. Swap the concrete class (Redis, in-memory, ElastiCache)
    without touching callers.
    """

    @abstractmethod
    async def get(self, key: str) -> dict[str, Any] | None:
        """Return the cached value for ``key`` or ``None`` if missing/expired."""

    @abstractmethod
    async def set(self, key: str, value: dict[str, Any], ttl: int) -> None:
        """Store ``value`` under ``key`` for ``ttl`` seconds."""

    async def close(self) -> None:  # pragma: no cover - optional override
        """Release any backend resources."""
