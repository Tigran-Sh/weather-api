from fastapi import Request

from app.services.weather_service import WeatherService


def get_weather_service(request: Request) -> WeatherService:
    """Provide the shared WeatherService built during app startup."""
    return request.app.state.weather_service
