from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class WeatherEvent:
    """A single recorded weather lookup."""

    city: str
    timestamp: datetime
    location: str  # file path or URL returned by Storage
    source: str  # "api" | "cache"


class EventLog(ABC):
    """Append-only log of weather lookups.

    Local impl uses SQLite; swap to ``DynamoDBEventLog`` without changing the
    service.
    """

    @abstractmethod
    async def init(self) -> None:
        """Create backing tables/resources if needed."""

    @abstractmethod
    async def record(self, event: WeatherEvent) -> None:
        """Persist a single event."""

    @abstractmethod
    async def list(self, limit: int = 50) -> list[WeatherEvent]:
        """Return the most recent events, newest first."""
