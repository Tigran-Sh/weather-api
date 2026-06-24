import pytest

from app.core.exceptions import CityNotFound
from app.schemas.weather import DataSource


async def test_get_weather_fetches_stores_and_logs(service_ctx):
    result = await service_ctx.service.get_weather("London")

    assert result.city == "London"
    assert result.source == DataSource.api
    assert service_ctx.client.weather_calls == 1

    events = await service_ctx.eventlog.list()
    assert len(events) == 1
    assert events[0].city == "London"
    assert events[0].source == "api"


async def test_second_call_served_from_cache(service_ctx):
    first = await service_ctx.service.get_weather("London")
    second = await service_ctx.service.get_weather("London")

    assert first.source == DataSource.api
    assert second.source == DataSource.cache
    assert service_ctx.client.weather_calls == 1  # provider hit only once


async def test_unknown_city_raises(service_ctx):
    with pytest.raises(CityNotFound):
        await service_ctx.service.get_weather("Atlantis")


async def test_forecast_limits_days(service_ctx):
    result = await service_ctx.service.get_forecast("London", days=2)
    assert len(result.days) == 2
    assert result.source == DataSource.api


async def test_batch_reports_per_city_errors(service_ctx):
    result = await service_ctx.service.get_weather_batch(["London", "Atlantis"])

    by_city = {item.city: item for item in result.results}
    assert by_city["London"].weather is not None
    assert by_city["Atlantis"].error is not None
