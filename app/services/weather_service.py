import asyncio
from datetime import datetime, timezone
from typing import Any

from loguru import logger

from app.cache.base import Cache
from app.clients.openweather import (
    OpenWeatherClient,
    parse_current_weather,
    parse_forecast,
)
from app.core.exceptions import WeatherAPIError
from app.eventlog.base import EventLog, WeatherEvent
from app.schemas.weather import (
    BatchItem,
    BatchWeatherResponse,
    DataSource,
    ForecastResponse,
    WeatherResponse,
)
from app.storage.base import Storage


class WeatherService:
    """Coordinates cache, provider, storage and event log for weather lookups."""

    def __init__(
        self,
        client: OpenWeatherClient,
        storage: Storage,
        eventlog: EventLog,
        cache: Cache,
        cache_ttl: int,
        units: str,
    ) -> None:
        self._client = client
        self._storage = storage
        self._eventlog = eventlog
        self._cache = cache
        self._cache_ttl = cache_ttl
        self._units = units

    async def get_weather(self, city: str) -> WeatherResponse:
        cache_key = self._weather_key(city)

        cached = await self._cache.get(cache_key)
        if cached is not None:
            logger.debug("Cache hit for weather '{}'", city)
            return parse_current_weather(cached, self._units, DataSource.cache)

        logger.debug("Cache miss for weather '{}'; calling provider", city)
        raw = await self._client.get_current_weather(city)

        location = await self._persist(city, raw)
        await self._cache.set(cache_key, raw, self._cache_ttl)
        logger.info("Stored weather for '{}' at {}", city, location)

        return parse_current_weather(raw, self._units, DataSource.api)

    async def get_forecast(self, city: str, days: int = 3) -> ForecastResponse:
        cache_key = self._forecast_key(city, days)

        cached = await self._cache.get(cache_key)
        if cached is not None:
            logger.debug("Cache hit for forecast '{}'", city)
            return parse_forecast(cached, self._units, days, DataSource.cache)

        logger.debug("Cache miss for forecast '{}'; calling provider", city)
        raw = await self._client.get_forecast(city)

        location = await self._persist(f"{city}-forecast", raw)
        await self._cache.set(cache_key, raw, self._cache_ttl)
        logger.info("Stored forecast for '{}' at {}", city, location)

        return parse_forecast(raw, self._units, days, DataSource.api)

    async def get_weather_batch(self, cities: list[str]) -> BatchWeatherResponse:
        tasks = [self.get_weather(city) for city in cities]
        outcomes = await asyncio.gather(*tasks, return_exceptions=True)

        results: list[BatchItem] = []
        for city, outcome in zip(cities, outcomes):
            if isinstance(outcome, WeatherResponse):
                results.append(BatchItem(city=city, weather=outcome))
            elif isinstance(outcome, WeatherAPIError):
                results.append(BatchItem(city=city, error=outcome.message))
            else:
                logger.opt(exception=outcome).error("Unexpected batch error for '{}'", city)
                results.append(BatchItem(city=city, error="Unexpected error."))
        return BatchWeatherResponse(results=results)

    async def _persist(self, city: str, raw: dict[str, Any]) -> str:
        now = datetime.now(timezone.utc)
        key = Storage.build_key(city, now)
        location = await self._storage.save(key, raw)
        await self._eventlog.record(
            WeatherEvent(city=city, timestamp=now, location=location, source="api")
        )
        return location

    @staticmethod
    def _weather_key(city: str) -> str:
        return f"weather:{city.strip().lower()}"

    @staticmethod
    def _forecast_key(city: str, days: int) -> str:
        return f"forecast:{city.strip().lower()}:{days}"
