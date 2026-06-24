import math
import time
import uuid

import redis.asyncio as redis
from fastapi import Request

from app.core.exceptions import RateLimited

_UNIT_SECONDS = {
    "second": 1,
    "sec": 1,
    "s": 1,
    "minute": 60,
    "min": 60,
    "m": 60,
    "hour": 3600,
    "h": 3600,
    "day": 86400,
    "d": 86400,
}

# Atomic sliding-window-log limiter. Old entries are trimmed, the window count
# is checked, and a new entry is added only when under the limit — all in one
# round trip so concurrent requests across pods cannot race.
_SLIDING_WINDOW_LUA = """
local key = KEYS[1]
local now = tonumber(ARGV[1])
local window = tonumber(ARGV[2])
local limit = tonumber(ARGV[3])
local member = ARGV[4]

redis.call('ZREMRANGEBYSCORE', key, 0, now - window)
local count = redis.call('ZCARD', key)

if count < limit then
    redis.call('ZADD', key, now, member)
    redis.call('PEXPIRE', key, window)
    return {1, limit - count - 1}
end

local oldest = redis.call('ZRANGE', key, 0, 0, 'WITHSCORES')
local retry = window
if oldest[2] ~= nil then
    retry = (tonumber(oldest[2]) + window) - now
    if retry < 0 then retry = 0 end
end
return {0, retry}
"""


def parse_rate(rate: str) -> tuple[int, int]:
    """Parse a ``"<count>/<unit>"`` string into ``(limit, window_seconds)``."""
    try:
        count_str, unit = rate.strip().split("/", 1)
        limit = int(count_str)
        window = _UNIT_SECONDS[unit.strip().lower()]
    except (ValueError, KeyError) as exc:
        raise ValueError(f"Invalid rate limit string: {rate!r}") from exc
    return limit, window


def client_identifier(request: Request) -> str:
    """Identify the caller by remote address."""
    if request.client and request.client.host:
        return request.client.host
    return "anonymous"


class RedisRateLimiter:
    """Async, distributed moving-window rate limiter backed by Redis."""

    def __init__(
        self,
        redis_url: str,
        rate: str,
        namespace: str = "ratelimit",
        client: redis.Redis | None = None,
    ) -> None:
        self._client = client or redis.from_url(redis_url, decode_responses=True)
        self._limit, window_seconds = parse_rate(rate)
        self._window_ms = window_seconds * 1000
        self._namespace = namespace
        self._script = self._client.register_script(_SLIDING_WINDOW_LUA)
        self.enabled = True

    async def check(self, identifier: str) -> None:
        if not self.enabled:
            return
        now_ms = int(time.time() * 1000)
        key = f"{self._namespace}:{identifier}"
        member = f"{now_ms}-{uuid.uuid4().hex}"
        allowed, info = await self._script(
            keys=[key],
            args=[now_ms, self._window_ms, self._limit, member],
        )
        if not int(allowed):
            retry_after = max(1, math.ceil(int(info) / 1000))
            raise RateLimited(retry_after=retry_after)

    async def close(self) -> None:
        await self._client.aclose()


async def enforce_rate_limit(request: Request) -> None:
    """FastAPI dependency that applies the shared limiter, if configured."""
    limiter: RedisRateLimiter | None = getattr(request.app.state, "rate_limiter", None)
    if limiter is None:
        return
    await limiter.check(client_identifier(request))
