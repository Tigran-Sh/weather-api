async def test_weather_endpoint_returns_data(api_client):
    response = await api_client.get("/weather", params={"city": "London"})
    assert response.status_code == 200
    body = response.json()
    assert body["city"] == "London"
    assert body["source"] == "api"


async def test_weather_endpoint_uses_cache_on_second_call(api_client):
    await api_client.get("/weather", params={"city": "London"})
    second = await api_client.get("/weather", params={"city": "London"})
    assert second.json()["source"] == "cache"


async def test_unknown_city_returns_404(api_client):
    response = await api_client.get("/weather", params={"city": "Atlantis"})
    assert response.status_code == 404
    assert response.json()["code"] == "city_not_found"


async def test_missing_city_returns_422(api_client):
    response = await api_client.get("/weather")
    assert response.status_code == 422


async def test_forecast_endpoint(api_client):
    response = await api_client.get("/forecast", params={"city": "London", "days": 2})
    assert response.status_code == 200
    assert len(response.json()["days"]) == 2


async def test_batch_endpoint_reports_errors(api_client):
    response = await api_client.get("/weather/batch", params={"cities": "London,Atlantis"})
    assert response.status_code == 200
    results = {item["city"]: item for item in response.json()["results"]}
    assert results["London"]["weather"] is not None
    assert results["Atlantis"]["error"] is not None
