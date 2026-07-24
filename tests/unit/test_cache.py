import pytest
import asyncio
from app.services.cache import AsyncTTLCache


@pytest.mark.asyncio
async def test_cache_set_and_get():
    cache = AsyncTTLCache(ttl_seconds=10, max_items=10)
    await cache.set("https://example.com", {"score": 85})

    val = await cache.get("https://example.com")
    assert val == {"score": 85}

    stats = await cache.get_stats()
    assert stats["hits"] == 1
    assert stats["misses"] == 0
    assert stats["total_items"] == 1


@pytest.mark.asyncio
async def test_cache_expiration():
    cache = AsyncTTLCache(ttl_seconds=1, max_items=10)
    await cache.set("https://test.com", "data", custom_ttl=1)

    val1 = await cache.get("https://test.com")
    assert val1 == "data"

    await asyncio.sleep(1.1)

    val2 = await cache.get("https://test.com")
    assert val2 is None


@pytest.mark.asyncio
async def test_cache_clear():
    cache = AsyncTTLCache(ttl_seconds=10, max_items=10)
    await cache.set("k1", "v1")
    await cache.clear()

    stats = await cache.get_stats()
    assert stats["total_items"] == 0
    assert stats["hits"] == 0
