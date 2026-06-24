import httpx
import pytest
import respx

from app.clients.openweather import (
    OpenWeatherClient,
    parse_current_weather,
    parse_forecast,
)
from app.core.exceptions import (
    CityNotFound,
    ProviderAuthError,
    ProviderError,
    ProviderTimeout,
)
from app.schemas.weather import DataSource
from tests.conftest import BASE_URL, SAMPLE_FORECAST, SAMPLE_WEATHER


@respx.mock
async def test_get_current_weather_ok():
    respx.get(f"{BASE_URL}/weather").mock(return_value=httpx.Response(200, json=SAMPLE_WEATHER))
    client = OpenWeatherClient(BASE_URL, "key")
    raw = await client.get_current_weather("London")
    assert raw["name"] == "London"
    await client.aclose()


@respx.mock
async def test_city_not_found_maps_to_404():
    respx.get(f"{BASE_URL}/weather").mock(return_value=httpx.Response(404, json={}))
    client = OpenWeatherClient(BASE_URL, "key")
    with pytest.raises(CityNotFound):
        await client.get_current_weather("Nowhere")
    await client.aclose()


@respx.mock
async def test_invalid_key_maps_to_auth_error():
    respx.get(f"{BASE_URL}/weather").mock(return_value=httpx.Response(401, json={}))
    client = OpenWeatherClient(BASE_URL, "bad")
    with pytest.raises(ProviderAuthError):
        await client.get_current_weather("London")
    await client.aclose()


@respx.mock
async def test_server_error_maps_to_provider_error():
    respx.get(f"{BASE_URL}/weather").mock(return_value=httpx.Response(500, json={}))
    client = OpenWeatherClient(BASE_URL, "key")
    with pytest.raises(ProviderError):
        await client.get_current_weather("London")
    await client.aclose()


@respx.mock
async def test_timeout_maps_to_provider_timeout():
    respx.get(f"{BASE_URL}/weather").mock(side_effect=httpx.ConnectTimeout("slow"))
    client = OpenWeatherClient(BASE_URL, "key")
    with pytest.raises(ProviderTimeout):
        await client.get_current_weather("London")
    await client.aclose()


def test_parse_current_weather():
    result = parse_current_weather(SAMPLE_WEATHER, "metric", DataSource.api)
    assert result.city == "London"
    assert result.country == "GB"
    assert result.temperature == 14.2
    assert result.source == DataSource.api


def test_parse_forecast_aggregates_days():
    result = parse_forecast(SAMPLE_FORECAST, "metric", days=3, source=DataSource.api)
    assert len(result.days) == 3
    assert result.days[0].temp_min <= result.days[0].temp_max
