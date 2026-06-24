from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

import httpx

from app.core.exceptions import (
    CityNotFound,
    ProviderAuthError,
    ProviderError,
    ProviderTimeout,
)
from app.schemas.weather import (
    DataSource,
    ForecastDay,
    ForecastResponse,
    WeatherResponse,
)


class OpenWeatherClient:
    """Thin async wrapper around the OpenWeatherMap 2.5 API."""

    def __init__(
        self,
        base_url: str,
        api_key: str,
        units: str = "metric",
        timeout: float = 10.0,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._units = units
        self._client = client or httpx.AsyncClient(timeout=timeout)

    async def get_current_weather(self, city: str) -> dict[str, Any]:
        return await self._get("/weather", city)

    async def get_forecast(self, city: str) -> dict[str, Any]:
        return await self._get("/forecast", city)

    async def _get(self, path: str, city: str) -> dict[str, Any]:
        params = {"q": city, "appid": self._api_key, "units": self._units}
        try:
            response = await self._client.get(f"{self._base_url}{path}", params=params)
        except httpx.TimeoutException as exc:
            raise ProviderTimeout(f"Weather provider timed out for '{city}'.") from exc
        except httpx.HTTPError as exc:
            raise ProviderError(f"Could not reach the weather provider: {exc}") from exc

        if response.status_code == 404:
            raise CityNotFound(f"City '{city}' not found.")
        if response.status_code == 401:
            raise ProviderAuthError("Weather provider rejected the API key.")
        if response.status_code >= 400:
            raise ProviderError(
                f"Weather provider error (status {response.status_code})."
            )
        return response.json()

    async def aclose(self) -> None:
        await self._client.aclose()


def parse_current_weather(raw: dict[str, Any], units: str, source: DataSource) -> WeatherResponse:
    """Normalize an OpenWeather /weather payload into our response schema."""
    main = raw.get("main", {})
    weather = (raw.get("weather") or [{}])[0]
    wind = raw.get("wind", {})
    dt = raw.get("dt")
    observed_at = datetime.fromtimestamp(dt, tz=timezone.utc) if dt else None

    return WeatherResponse(
        city=raw.get("name") or "",
        country=(raw.get("sys") or {}).get("country"),
        temperature=main.get("temp"),
        feels_like=main.get("feels_like"),
        humidity=main.get("humidity"),
        pressure=main.get("pressure"),
        wind_speed=wind.get("speed"),
        description=weather.get("description"),
        units=units,
        observed_at=observed_at,
        source=source,
    )


def parse_forecast(
    raw: dict[str, Any],
    units: str,
    days: int,
    source: DataSource,
) -> ForecastResponse:
    """Aggregate the 3-hourly /forecast payload into daily summaries."""
    city_block = raw.get("city", {})
    buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for entry in raw.get("list", []):
        dt = entry.get("dt")
        if dt is None:
            continue
        day = datetime.fromtimestamp(dt, tz=timezone.utc).strftime("%Y-%m-%d")
        buckets[day].append(entry)

    daily: list[ForecastDay] = []
    for day in sorted(buckets)[:days]:
        entries = buckets[day]
        temps = [e.get("main", {}).get("temp") for e in entries if e.get("main")]
        temps = [t for t in temps if t is not None]
        if not temps:
            continue
        midday = min(
            entries,
            key=lambda e: abs(
                datetime.fromtimestamp(e["dt"], tz=timezone.utc).hour - 12
            ),
        )
        description = (midday.get("weather") or [{}])[0].get("description")
        daily.append(
            ForecastDay(
                date=day,
                temp_min=min(temps),
                temp_max=max(temps),
                description=description,
            )
        )

    return ForecastResponse(
        city=city_block.get("name") or "",
        country=city_block.get("country"),
        units=units,
        days=daily,
        source=source,
    )
