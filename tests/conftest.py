from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from typing import Any

import httpx
import pytest_asyncio
from httpx import ASGITransport

import main
from app.api import deps
from app.cache.memory import InMemoryTTLCache
from app.core.exceptions import CityNotFound
from app.eventlog.sqlite import SQLiteEventLog
from app.services.weather_service import WeatherService
from app.storage.local import LocalFileStorage

BASE_URL = "https://api.openweathermap.org/data/2.5"

SAMPLE_WEATHER: dict[str, Any] = {
    "name": "London",
    "sys": {"country": "GB"},
    "main": {"temp": 14.2, "feels_like": 13.5, "humidity": 72, "pressure": 1013},
    "wind": {"speed": 4.1},
    "weather": [{"description": "broken clouds"}],
    "dt": 1750000000,
}


def _build_forecast() -> dict[str, Any]:
    base = datetime(2026, 6, 23, tzinfo=timezone.utc)
    entries = []
    for day in range(4):
        for hour in (9, 12, 15):
            moment = base + timedelta(days=day, hours=hour)
            entries.append(
                {
                    "dt": int(moment.timestamp()),
                    "main": {"temp": 10 + day + hour * 0.1},
                    "weather": [{"description": f"day{day}-{hour}h"}],
                }
            )
    return {"city": {"name": "London", "country": "GB"}, "list": entries}


SAMPLE_FORECAST = _build_forecast()


class FakeOpenWeatherClient:
    """Stand-in provider that returns canned data and counts API calls."""

    def __init__(self, unknown: tuple[str, ...] = ("atlantis",)) -> None:
        self._unknown = {u.lower() for u in unknown}
        self.weather_calls = 0
        self.forecast_calls = 0

    async def get_current_weather(self, city: str) -> dict[str, Any]:
        if city.lower() in self._unknown:
            raise CityNotFound(f"City '{city}' not found.")
        self.weather_calls += 1
        return {**SAMPLE_WEATHER, "name": city}

    async def get_forecast(self, city: str) -> dict[str, Any]:
        if city.lower() in self._unknown:
            raise CityNotFound(f"City '{city}' not found.")
        self.forecast_calls += 1
        return {**SAMPLE_FORECAST, "city": {"name": city, "country": "GB"}}

    async def aclose(self) -> None:
        pass


@pytest_asyncio.fixture
async def service_ctx(tmp_path):
    cache = InMemoryTTLCache()
    storage = LocalFileStorage(str(tmp_path / "data"))
    eventlog = SQLiteEventLog(str(tmp_path / "events.db"))
    await eventlog.init()
    client = FakeOpenWeatherClient()
    service = WeatherService(
        client=client,
        storage=storage,
        eventlog=eventlog,
        cache=cache,
        cache_ttl=300,
        units="metric",
    )
    return SimpleNamespace(
        service=service,
        eventlog=eventlog,
        client=client,
    )


@pytest_asyncio.fixture
async def api_client(service_ctx):
    app = main.create_application()
    app.dependency_overrides[deps.get_weather_service] = lambda: service_ctx.service
    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()
