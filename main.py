from contextlib import asynccontextmanager

from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from app.api.errors import register_exception_handlers
from app.api.rate_limit import RedisRateLimiter
from app.api.routes import weather
from app.cache.redis import RedisCache
from app.clients.openweather import OpenWeatherClient
from app.core.config import settings
from app.eventlog.sqlite import SQLiteEventLog
from app.services.weather_service import WeatherService
from app.storage.factory import build_storage


@asynccontextmanager
async def lifespan(application: FastAPI):
    """Start shared resources on boot, release them on shutdown."""
    cache = RedisCache(settings.redis_url)
    client = OpenWeatherClient(
        base_url=settings.openweather_base_url,
        api_key=settings.openweather_api_key.get_secret_value(),
        units=settings.openweather_units,
        timeout=settings.http_timeout_seconds,
    )
    rate_limiter = RedisRateLimiter(settings.redis_url, settings.rate_limit)
    eventlog = SQLiteEventLog(settings.eventlog_db_path)

    try:
        await eventlog.init()
        application.state.rate_limiter = rate_limiter
        application.state.weather_service = WeatherService(
            client=client,
            storage=build_storage(settings),
            eventlog=eventlog,
            cache=cache,
            cache_ttl=settings.cache_ttl_seconds,
            units=settings.openweather_units,
        )
        yield
    finally:
        await client.aclose()
        await cache.close()
        await rate_limiter.close()


def create_application() -> FastAPI:
    settings.configure_logging()

    application = FastAPI(lifespan=lifespan, **settings.fastapi_kwargs)

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_hosts,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(application)

    application.include_router(weather.router)

    return application


app = create_application()
