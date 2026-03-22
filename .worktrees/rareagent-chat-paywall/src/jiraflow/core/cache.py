"""
Redis caching layer for scalable caching and distributed locking.
Supports connection pooling, serialization, and cache invalidation patterns.
"""

import hashlib
import json
from collections.abc import Callable
from contextlib import asynccontextmanager
from datetime import timedelta
from functools import wraps
from typing import Any, TypeVar

import redis.asyncio as redis
import structlog
from redis.asyncio.connection import ConnectionPool

from jiraflow.core.config import settings

logger = structlog.get_logger()

T = TypeVar("T")


class CacheManager:
    """
    Redis-based caching with connection pooling.

    Features:
    - Connection pooling for high throughput
    - JSON serialization (secure default)
    - Cache key namespacing
    - Distributed locking
    - Cache invalidation patterns
    - Health monitoring
    """

    def __init__(self):
        self._pool: ConnectionPool | None = None
        self._client: redis.Redis | None = None
        self._namespace: str = "jiraflow"

    @property
    def client(self) -> redis.Redis:
        """Get Redis client."""
        if self._client is None:
            raise RuntimeError("Cache not initialized. Call init() first.")
        return self._client

    def init(
        self,
        redis_url: str | None = None,
        max_connections: int = 50,
        namespace: str = "jiraflow",
    ) -> None:
        """
        Initialize Redis connection pool.

        Args:
            redis_url: Redis connection URL
            max_connections: Maximum connections in pool
            namespace: Key namespace prefix
        """
        url = redis_url or settings.redis.url
        # settings.redis.url is a pydantic SecretStr; ensure we use the real value.
        if hasattr(url, "get_secret_value"):
            url = url.get_secret_value()
        self._namespace = namespace

        self._pool = ConnectionPool.from_url(
            url,
            max_connections=max_connections,
            decode_responses=False,  # We handle encoding ourselves
        )

        self._client = redis.Redis(connection_pool=self._pool)

        logger.info(
            "cache_initialized",
            max_connections=max_connections,
            namespace=namespace,
        )

    async def close(self) -> None:
        """Close Redis connections."""
        if self._client:
            await self._client.close()
            self._client = None
        if self._pool:
            await self._pool.disconnect()
            self._pool = None
        logger.info("cache_closed")

    def _make_key(self, key: str) -> str:
        """Create namespaced cache key."""
        return f"{self._namespace}:{key}"

    async def get(
        self,
        key: str,
        default: T | None = None,
    ) -> T | None:
        """
        Get value from cache.

        Args:
            key: Cache key
            default: Default value if not found

        Returns:
            Cached value or default
        """
        try:
            data = await self.client.get(self._make_key(key))
            if data is None:
                return default
            return json.loads(data)
        except Exception as e:
            logger.warning("cache_get_error", key=key, error=str(e))
            return default

    async def set(
        self,
        key: str,
        value: Any,
        ttl: int | timedelta | None = None,
    ) -> bool:
        """
        Set value in cache.

        Args:
            key: Cache key
            value: Value to cache (must be JSON serializable)
            ttl: Time to live in seconds or timedelta

        Returns:
            True if successful
        """
        try:
            data = json.dumps(value)
            if isinstance(ttl, timedelta):
                ttl = int(ttl.total_seconds())

            await self.client.set(
                self._make_key(key),
                data,
                ex=ttl,
            )
            return True
        except Exception as e:
            logger.warning("cache_set_error", key=key, error=str(e))
            return False

    async def delete(self, key: str) -> bool:
        """Delete key from cache."""
        try:
            await self.client.delete(self._make_key(key))
            return True
        except Exception as e:
            logger.warning("cache_delete_error", key=key, error=str(e))
            return False

    async def delete_pattern(self, pattern: str) -> int:
        """
        Delete all keys matching pattern.

        Args:
            pattern: Glob pattern (e.g., "user:*")

        Returns:
            Number of keys deleted
        """
        try:
            full_pattern = self._make_key(pattern)
            keys = []
            async for key in self.client.scan_iter(match=full_pattern):
                keys.append(key)

            if keys:
                return await self.client.delete(*keys)
            return 0
        except Exception as e:
            logger.warning("cache_delete_pattern_error", pattern=pattern, error=str(e))
            return 0

    async def get_json(
        self,
        key: str,
        default: dict | list | None = None,
    ) -> dict | list | None:
        """Get JSON value from cache."""
        try:
            data = await self.client.get(self._make_key(key))
            if data is None:
                return default
            return json.loads(data)
        except Exception as e:
            logger.warning("cache_get_json_error", key=key, error=str(e))
            return default

    async def set_json(
        self,
        key: str,
        value: dict | list,
        ttl: int | timedelta | None = None,
    ) -> bool:
        """Set JSON value in cache."""
        try:
            data = json.dumps(value)
            if isinstance(ttl, timedelta):
                ttl = int(ttl.total_seconds())

            await self.client.set(
                self._make_key(key),
                data,
                ex=ttl,
            )
            return True
        except Exception as e:
            logger.warning("cache_set_json_error", key=key, error=str(e))
            return False

    async def incr(self, key: str, amount: int = 1) -> int:
        """Increment counter."""
        return await self.client.incrby(self._make_key(key), amount)

    async def decr(self, key: str, amount: int = 1) -> int:
        """Decrement counter."""
        return await self.client.decrby(self._make_key(key), amount)

    @asynccontextmanager
    async def lock(
        self,
        name: str,
        timeout: float = 10.0,
        blocking: bool = True,
        blocking_timeout: float = 5.0,
    ):
        """
        Distributed lock using Redis.

        Usage:
            async with cache.lock("my-lock"):
                # Critical section
                ...

        Args:
            name: Lock name
            timeout: Lock auto-release timeout
            blocking: Wait for lock if not available
            blocking_timeout: Max time to wait for lock
        """
        lock = self.client.lock(
            self._make_key(f"lock:{name}"),
            timeout=timeout,
            blocking=blocking,
            blocking_timeout=blocking_timeout,
        )

        acquired = await lock.acquire()
        if not acquired:
            raise RuntimeError(f"Could not acquire lock: {name}")

        try:
            yield lock
        finally:
            try:
                await lock.release()
            except Exception:
                pass  # Lock may have expired

    async def health_check(self) -> dict[str, Any]:
        """Check Redis health."""
        try:
            await self.client.ping()
            info = await self.client.info("memory")
            return {
                "status": "healthy",
                "used_memory": info.get("used_memory_human", "unknown"),
                "connected_clients": info.get("connected_clients", 0),
            }
        except Exception as e:
            logger.error("cache_health_check_failed", error=str(e))
            return {
                "status": "unhealthy",
                "error": str(e),
            }


# Global cache manager instance
cache = CacheManager()


# Global redis client instance for direct access
redis_client: redis.Redis | None = None


def get_redis_client() -> redis.Redis:
    """Get the global redis client instance."""
    if redis_client is None:
        raise RuntimeError("Redis client not initialized. Call cache.init() first.")
    return redis_client


def cached(
    ttl: int | timedelta = 300,
    key_prefix: str = "",
    key_builder: Callable[..., str] | None = None,
):
    """
    Decorator for caching function results.

    Usage:
        @cached(ttl=60)
        async def get_user(user_id: str) -> User:
            ...

        @cached(ttl=300, key_prefix="triage")
        async def analyze_ticket(ticket_id: str) -> TriageResult:
            ...

    Args:
        ttl: Cache TTL in seconds or timedelta
        key_prefix: Prefix for cache key
        key_builder: Custom function to build cache key
    """

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> T:
            # Build cache key
            if key_builder:
                cache_key = key_builder(*args, **kwargs)
            else:
                # Default key from function name and arguments
                key_parts = [key_prefix or func.__name__]
                key_parts.extend(str(arg) for arg in args)
                key_parts.extend(f"{k}={v}" for k, v in sorted(kwargs.items()))
                key_str = ":".join(key_parts)
                cache_key = hashlib.md5(key_str.encode()).hexdigest()

            # Try to get from cache
            result = await cache.get(cache_key)
            if result is not None:
                logger.debug("cache_hit", key=cache_key)
                return result

            # Call function and cache result
            logger.debug("cache_miss", key=cache_key)
            result = await func(*args, **kwargs)

            if result is not None:
                await cache.set(cache_key, result, ttl=ttl)

            return result

        return wrapper

    return decorator


def invalidate_cache(pattern: str):
    """
    Decorator to invalidate cache after function execution.

    Usage:
        @invalidate_cache("user:*")
        async def update_user(user_id: str, data: dict):
            ...
    """

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> T:
            result = await func(*args, **kwargs)
            await cache.delete_pattern(pattern)
            return result

        return wrapper

    return decorator
