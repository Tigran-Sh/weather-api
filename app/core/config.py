from functools import lru_cache

from app.core.settings import (
    AppEnvTypes,
    AppSettings,
    DevAppSettings,
    LocalAppSettings,
    ProdAppSettings,
)

_ENVIRONMENTS: dict[AppEnvTypes, type[AppSettings]] = {
    AppEnvTypes.local: LocalAppSettings,
    AppEnvTypes.dev: DevAppSettings,
    AppEnvTypes.prod: ProdAppSettings,
}


@lru_cache
def get_app_settings() -> AppSettings:
    app_env = AppSettings().app_env
    return _ENVIRONMENTS[app_env]()


settings = get_app_settings()
