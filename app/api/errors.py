from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from loguru import logger

from app.core.exceptions import WeatherAPIError
from app.schemas.weather import ErrorResponse


async def weather_api_error_handler(request: Request, exc: WeatherAPIError) -> JSONResponse:
    logger.warning("Domain error on {} {}: {}", request.method, request.url.path, exc.message)
    payload = ErrorResponse(code=exc.code, detail=exc.message)
    headers: dict[str, str] = {}
    retry_after = getattr(exc, "retry_after", None)
    if retry_after is not None:
        headers["Retry-After"] = str(retry_after)
    return JSONResponse(
        status_code=exc.status_code,
        content=payload.model_dump(),
        headers=headers or None,
    )


async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error on {} {}", request.method, request.url.path)
    payload = ErrorResponse(code="internal_error", detail="Internal server error.")
    return JSONResponse(status_code=500, content=payload.model_dump())


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(WeatherAPIError, weather_api_error_handler)
    app.add_exception_handler(Exception, unhandled_error_handler)
