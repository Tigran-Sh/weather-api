from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class DataSource(str, Enum):
    """Where a response was served from."""

    api = "api"
    cache = "cache"


class WeatherResponse(BaseModel):
    """Normalized current-weather payload returned to clients."""

    city: str = Field(..., description="Resolved city name from the provider.")
    country: str | None = Field(None, description="ISO country code.")
    temperature: float = Field(..., description="Current temperature.")
    feels_like: float | None = Field(None, description="Perceived temperature.")
    humidity: int | None = Field(None, description="Relative humidity (%).")
    pressure: int | None = Field(None, description="Atmospheric pressure (hPa).")
    wind_speed: float | None = Field(None, description="Wind speed.")
    description: str | None = Field(None, description="Human-readable conditions.")
    units: str = Field("metric", description="Unit system used for the values.")
    observed_at: datetime | None = Field(None, description="Provider observation time (UTC).")
    source: DataSource = Field(..., description="Whether served from the API or cache.")

    model_config = {
        "json_schema_extra": {
            "example": {
                "city": "London",
                "country": "GB",
                "temperature": 14.2,
                "feels_like": 13.5,
                "humidity": 72,
                "pressure": 1013,
                "wind_speed": 4.1,
                "description": "broken clouds",
                "units": "metric",
                "observed_at": "2026-06-23T18:00:00Z",
                "source": "api",
            }
        }
    }


class ForecastDay(BaseModel):
    """Aggregated daily forecast entry."""

    date: str = Field(..., description="Calendar date (YYYY-MM-DD, UTC).")
    temp_min: float = Field(..., description="Minimum temperature for the day.")
    temp_max: float = Field(..., description="Maximum temperature for the day.")
    description: str | None = Field(None, description="Representative conditions.")


class ForecastResponse(BaseModel):
    """Multi-day forecast for a single city."""

    city: str
    country: str | None = None
    units: str = "metric"
    days: list[ForecastDay]
    source: DataSource


class BatchItem(BaseModel):
    """One city's result within a batch lookup."""

    city: str
    weather: WeatherResponse | None = None
    error: str | None = None


class BatchWeatherResponse(BaseModel):
    """Weather results for multiple cities in one request."""

    results: list[BatchItem]


class ErrorResponse(BaseModel):
    """Consistent error envelope for all failures."""

    code: str = Field(..., description="Machine-readable error code.")
    detail: str = Field(..., description="Human-readable error message.")

    model_config = {
        "json_schema_extra": {
            "example": {"code": "city_not_found", "detail": "City 'Atlantis' not found."}
        }
    }
