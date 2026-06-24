import re
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any

_SAFE_CHARS = re.compile(r"[^a-zA-Z0-9._-]+")


class Storage(ABC):
    """Persists weather payloads and returns their location.

    ``save`` returns a location *string* — a filesystem path for local storage
    or an ``s3://`` URL for S3 — so callers (and the event log) stay backend
    agnostic.
    """

    @abstractmethod
    async def save(self, key: str, data: dict[str, Any]) -> str:
        """Persist ``data`` as JSON under ``key`` and return its location."""

    @staticmethod
    def build_key(city: str, when: datetime | None = None) -> str:
        """Build a filesystem-safe key: ``{city}_{timestamp}.json``."""
        when = when or datetime.now(timezone.utc)
        safe_city = _SAFE_CHARS.sub("-", city.strip().lower()).strip("-") or "unknown"
        timestamp = when.strftime("%Y%m%dT%H%M%SZ")
        return f"{safe_city}_{timestamp}.json"
