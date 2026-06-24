import fakeredis.aioredis
import pytest

from app.api.rate_limit import RedisRateLimiter, parse_rate
from app.core.exceptions import RateLimited


def test_parse_rate_units():
    assert parse_rate("60/minute") == (60, 60)
    assert parse_rate("5/second") == (5, 1)
    assert parse_rate("1000/hour") == (1000, 3600)
    assert parse_rate("10/day") == (10, 86400)


def test_parse_rate_invalid():
    with pytest.raises(ValueError):
        parse_rate("not-a-rate")
    with pytest.raises(ValueError):
        parse_rate("5/fortnight")


async def test_limiter_allows_then_blocks():
    pytest.importorskip("lupa")  # fakeredis needs lupa to run the Lua script

    client = fakeredis.aioredis.FakeRedis(decode_responses=True)
    limiter = RedisRateLimiter(redis_url="", rate="2/minute", client=client)

    await limiter.check("1.2.3.4")
    await limiter.check("1.2.3.4")
    with pytest.raises(RateLimited):
        await limiter.check("1.2.3.4")

    # a different client is tracked independently
    await limiter.check("5.6.7.8")

    await client.aclose()
