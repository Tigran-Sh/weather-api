from fastapi import APIRouter, Depends, Query

from app.api.deps import get_weather_service
from app.api.rate_limit import enforce_rate_limit
from app.schemas.weather import (
    BatchWeatherResponse,
    ErrorResponse,
    ForecastResponse,
    WeatherResponse,
)
from app.services.weather_service import WeatherService

router = APIRouter(tags=["weather"], dependencies=[Depends(enforce_rate_limit)])

_ERROR_RESPONSES: dict[int | str, dict] = {
    404: {"model": ErrorResponse, "description": "City not found"},
    429: {"model": ErrorResponse, "description": "Rate limit exceeded"},
    502: {"model": ErrorResponse, "description": "Upstream provider error"},
    504: {"model": ErrorResponse, "description": "Upstream provider timeout"},
}

_MAX_BATCH_CITIES = 10


@router.get(
    "/weather",
    response_model=WeatherResponse,
    summary="Current weather for a city",
    description="Fetch current weather for a city. Results are cached for 5 minutes.",
    responses=_ERROR_RESPONSES,
)
async def get_weather(
    city: str = Query(..., min_length=1, description="City name, e.g. London"),
    service: WeatherService = Depends(get_weather_service),
) -> WeatherResponse:
    return await service.get_weather(city)


@router.get(
    "/forecast",
    response_model=ForecastResponse,
    summary="Multi-day forecast for a city",
    description="Aggregated daily forecast (default 3 days, max 5). Cached for 5 minutes.",
    responses=_ERROR_RESPONSES,
)
async def get_forecast(
    city: str = Query(..., min_length=1, description="City name, e.g. London"),
    days: int = Query(3, ge=1, le=5, description="Number of days to forecast (1-5)"),
    service: WeatherService = Depends(get_weather_service),
) -> ForecastResponse:
    return await service.get_forecast(city, days)


@router.get(
    "/weather/batch",
    response_model=BatchWeatherResponse,
    summary="Current weather for multiple cities",
    description="Comma-separated cities fetched concurrently; per-city errors reported inline.",
    responses={429: _ERROR_RESPONSES[429]},
)
async def get_weather_batch(
    cities: str = Query(
        ...,
        min_length=1,
        description="Comma-separated city names, e.g. London,Paris,Tokyo",
    ),
    service: WeatherService = Depends(get_weather_service),
) -> BatchWeatherResponse:
    names: list[str] = []
    for raw in cities.split(","):
        name = raw.strip()
        if name and name.lower() not in {n.lower() for n in names}:
            names.append(name)
    names = names[:_MAX_BATCH_CITIES]
    return await service.get_weather_batch(names)
