import app.cache.memory as memory_module
from app.cache.memory import InMemoryTTLCache


async def test_set_and_get_roundtrip():
    cache = InMemoryTTLCache()
    await cache.set("k", {"value": 1}, ttl=60)
    assert await cache.get("k") == {"value": 1}


async def test_missing_key_returns_none():
    cache = InMemoryTTLCache()
    assert await cache.get("missing") is None


async def test_entry_expires(monkeypatch):
    clock = {"now": 1000.0}
    monkeypatch.setattr(memory_module.time, "monotonic", lambda: clock["now"])
    cache = InMemoryTTLCache()

    await cache.set("k", {"value": 1}, ttl=10)

    clock["now"] = 1005.0
    assert await cache.get("k") == {"value": 1}

    clock["now"] = 1011.0
    assert await cache.get("k") is None
