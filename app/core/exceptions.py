class WeatherAPIError(Exception):
    """Base class for domain errors raised by the weather service."""

    status_code: int = 500
    code: str = "internal_error"

    def __init__(self, message: str | None = None) -> None:
        self.message = message or self.__doc__ or "Unexpected error"
        super().__init__(self.message)


class CityNotFound(WeatherAPIError):
    """The requested city could not be found by the weather provider."""

    status_code = 404
    code = "city_not_found"


class RateLimited(WeatherAPIError):
    """Too many requests from this client."""

    status_code = 429
    code = "rate_limited"

    def __init__(self, retry_after: int | None = None, message: str | None = None) -> None:
        super().__init__(message or "Rate limit exceeded.")
        self.retry_after = retry_after


class ProviderAuthError(WeatherAPIError):
    """The weather provider rejected the API key."""

    status_code = 502
    code = "provider_auth_error"


class ProviderTimeout(WeatherAPIError):
    """The weather provider did not respond in time."""

    status_code = 504
    code = "provider_timeout"


class ProviderError(WeatherAPIError):
    """The weather provider returned an unexpected error."""

    status_code = 502
    code = "provider_error"
