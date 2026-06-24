import logging
import sys
from enum import Enum
from typing import Any

from loguru import logger
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.logging import InterceptHandler


class AppEnvTypes(str, Enum):
    local = "local"
    dev = "dev"
    prod = "prod"


class AppSettings(BaseSettings):
    """Application configuration sourced from environment / .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        validate_assignment=True,
    )

    app_env: AppEnvTypes = AppEnvTypes.local
    debug: bool = False
    title: str = "Weather API"
    description: str = (
        "Async weather service that fetches data from OpenWeatherMap, stores "
        "each response as JSON, logs the event, and caches results for 5 minutes."
    )
    version: str = "1.0.0"
    docs_url: str = "/docs"
    redoc_url: str = "/redoc"
    openapi_url: str = "/openapi.json"
    allowed_hosts: list[str] = ["*"]

    logging_level: int = logging.INFO
    loggers: tuple[str, ...] = ("uvicorn.asgi", "uvicorn.access")

    openweather_api_key: SecretStr = SecretStr("")
    openweather_base_url: str = "https://api.openweathermap.org/data/2.5"
    openweather_units: str = "metric"
    http_timeout_seconds: float = 10.0

    cache_ttl_seconds: int = 300
    redis_url: str = "redis://redis:6379/0"

    storage_backend: str = "local"  # "local" | "s3"
    data_dir: str = "data"
    s3_bucket: str = ""
    s3_region: str = ""

    eventlog_db_path: str = "data/events.db"

    rate_limit: str = "60/minute"

    @property
    def fastapi_kwargs(self) -> dict[str, Any]:
        return {
            "debug": self.debug,
            "title": self.title,
            "description": self.description,
            "version": self.version,
            "docs_url": self.docs_url,
            "redoc_url": self.redoc_url,
            "openapi_url": self.openapi_url,
        }

    def configure_logging(self) -> None:
        logging.getLogger().handlers = [InterceptHandler()]
        for logger_name in self.loggers:
            logging_logger = logging.getLogger(logger_name)
            logging_logger.handlers = [InterceptHandler(level=self.logging_level)]

        logger.configure(handlers=[{"sink": sys.stderr, "level": self.logging_level}])


class LocalAppSettings(AppSettings):
    debug: bool = True
    logging_level: int = logging.DEBUG


class DevAppSettings(AppSettings):
    debug: bool = False
    logging_level: int = logging.DEBUG


class ProdAppSettings(AppSettings):
    debug: bool = False
    logging_level: int = logging.INFO
