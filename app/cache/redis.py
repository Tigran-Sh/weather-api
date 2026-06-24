import json
from typing import Any

import redis.asyncio as redis

from app.cache.base import Cache


class RedisCache(Cache):
    """Redis-backed cache using native per-key TTL (swap to ElastiCache via URL)."""

    def __init__(self, redis_url: str, namespace: str = "") -> None:
        self._client = redis.from_url(redis_url, decode_responses=True)
        self._namespace = namespace

    def _key(self, key: str) -> str:
        return f"{self._namespace}:{key}" if self._namespace else key

    async def get(self, key: str) -> dict[str, Any] | None:
        raw = await self._client.get(self._key(key))
        if raw is None:
            return None
        return json.loads(raw)

    async def set(self, key: str, value: dict[str, Any], ttl: int) -> None:
        await self._client.set(self._key(key), json.dumps(value), ex=ttl)

    async def close(self) -> None:
        await self._client.aclose()
