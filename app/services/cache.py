import asyncio
import time
from typing import Any, Dict, Optional, Tuple
from app.config import settings
from app.core.logger import logger


class AsyncTTLCache:
    """
    Thread-safe Async TTL In-Memory LRU Cache.
    Stores cached audit results indexed by normalized URL.
    """

    def __init__(self, ttl_seconds: int = settings.CACHE_TTL_SECONDS, max_items: int = settings.CACHE_MAX_ITEMS):
        self.ttl_seconds = ttl_seconds
        self.max_items = max_items
        self._store: Dict[str, Tuple[Any, float]] = {}  # key -> (data, expire_at)
        self._lock = asyncio.Lock()
        self._hits = 0
        self._misses = 0

    async def get(self, key: str) -> Optional[Any]:
        async with self._lock:
            now = time.time()
            if key in self._store:
                data, expire_at = self._store[key]
                if now < expire_at:
                    self._hits += 1
                    logger.info("Cache HIT", extra={"cache_key": key})
                    return data
                else:
                    # Expired
                    del self._store[key]

            self._misses += 1
            logger.info("Cache MISS", extra={"cache_key": key})
            return None

    async def set(self, key: str, value: Any, custom_ttl: Optional[int] = None) -> None:
        async with self._lock:
            ttl = custom_ttl if custom_ttl is not None else self.ttl_seconds
            expire_at = time.time() + ttl

            # Simple eviction if full
            if len(self._store) >= self.max_items and key not in self._store:
                # Remove oldest expired or first item
                first_key = next(iter(self._store))
                del self._store[first_key]

            self._store[key] = (value, expire_at)
            logger.info("Cache SET", extra={"cache_key": key, "ttl": ttl})

    async def delete(self, key: str) -> bool:
        async with self._lock:
            if key in self._store:
                del self._store[key]
                return True
            return False

    async def clear(self) -> None:
        async with self._lock:
            self._store.clear()
            self._hits = 0
            self._misses = 0

    async def get_stats(self) -> Dict[str, Any]:
        async with self._lock:
            now = time.time()
            # Clean expired items
            active_items = sum(1 for _, exp in self._store.values() if now < exp)
            total_requests = self._hits + self._misses
            hit_ratio = round(self._hits / total_requests, 4) if total_requests > 0 else 0.0

            return {
                "hits": self._hits,
                "misses": self._misses,
                "hit_ratio": hit_ratio,
                "total_items": active_items,
                "max_items": self.max_items,
                "ttl_seconds": self.ttl_seconds,
            }


# Global singleton cache instance
audit_cache = AsyncTTLCache()
