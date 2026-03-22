"""
Graceful degradation and fallback strategies.
"""

import asyncio
from collections.abc import Callable
from datetime import UTC, datetime
from enum import Enum
from functools import wraps
from typing import Any, Generic, TypeVar

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()

T = TypeVar("T")


class DegradationLevel(str, Enum):
    """System degradation levels."""

    NORMAL = "normal"  # Full functionality
    DEGRADED = "degraded"  # Reduced functionality
    MINIMAL = "minimal"  # Essential functions only
    MAINTENANCE = "maintenance"  # System unavailable


class FallbackType(str, Enum):
    """Types of fallback strategies."""

    CACHED = "cached"  # Return cached value
    DEFAULT = "default"  # Return default value
    ALTERNATIVE = "alternative"  # Call alternative function
    PARTIAL = "partial"  # Return partial result
    QUEUE = "queue"  # Queue for later processing


class FallbackResult(BaseModel, Generic[T]):
    """Result of a fallback operation."""

    value: Any  # Can't use T directly in Pydantic
    fallback_used: bool = False
    fallback_type: FallbackType | None = None
    original_error: str | None = None
    degradation_level: DegradationLevel = DegradationLevel.NORMAL
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    stale: bool = False  # True if cached value is stale


class CacheEntry(BaseModel):
    """A cached value with metadata."""

    value: Any
    created_at: datetime = Field(default_factory=datetime.utcnow)
    ttl_seconds: int = 300
    stale_ttl_seconds: int = 3600  # Allow stale for longer

    def is_fresh(self) -> bool:
        """Check if cache entry is fresh."""
        age = (datetime.now(UTC) - self.created_at).total_seconds()
        return age < self.ttl_seconds

    def is_usable(self) -> bool:
        """Check if cache entry is usable (even if stale)."""
        age = (datetime.now(UTC) - self.created_at).total_seconds()
        return age < self.stale_ttl_seconds


class FallbackStrategy:
    """
    Configurable fallback strategy for graceful degradation.

    Supports:
    - Multiple fallback options in priority order
    - Cached fallbacks with TTL
    - Default values
    - Alternative implementations
    - Partial results
    """

    def __init__(
        self,
        name: str,
        cache_ttl: int = 300,
        stale_ttl: int = 3600,
        default_value: Any = None,
        alternative_func: Callable | None = None,
        on_fallback: Callable[[str, FallbackType, Exception], Any] | None = None,
    ):
        self.name = name
        self.cache_ttl = cache_ttl
        self.stale_ttl = stale_ttl
        self.default_value = default_value
        self.alternative_func = alternative_func
        self.on_fallback = on_fallback

        self._cache: dict[str, CacheEntry] = {}
        self._degradation_level = DegradationLevel.NORMAL
        self._fallback_count = 0
        self._success_count = 0

    def cache_key(self, *args, **kwargs) -> str:
        """Generate cache key from arguments."""
        key_parts = [str(a) for a in args]
        key_parts.extend(f"{k}={v}" for k, v in sorted(kwargs.items()))
        return f"{self.name}:{':'.join(key_parts)}"

    async def execute(
        self,
        func: Callable[..., T],
        *args,
        **kwargs,
    ) -> FallbackResult[T]:
        """
        Execute function with fallback support.

        Tries in order:
        1. Primary function
        2. Fresh cache
        3. Alternative function
        4. Stale cache
        5. Default value
        """
        cache_key = self.cache_key(*args, **kwargs)
        original_error: Exception | None = None

        # Try primary function
        try:
            if asyncio.iscoroutinefunction(func):
                result = await func(*args, **kwargs)
            else:
                result = func(*args, **kwargs)

            # Update cache
            self._cache[cache_key] = CacheEntry(
                value=result,
                ttl_seconds=self.cache_ttl,
                stale_ttl_seconds=self.stale_ttl,
            )
            self._success_count += 1

            return FallbackResult(
                value=result,
                fallback_used=False,
                degradation_level=self._degradation_level,
            )

        except Exception as e:
            original_error = e
            logger.warning(
                "primary_function_failed",
                name=self.name,
                error=str(e),
            )

        # Try fresh cache
        cached = self._cache.get(cache_key)
        if cached and cached.is_fresh():
            self._record_fallback(FallbackType.CACHED, original_error)
            return FallbackResult(
                value=cached.value,
                fallback_used=True,
                fallback_type=FallbackType.CACHED,
                original_error=str(original_error),
                degradation_level=DegradationLevel.DEGRADED,
                stale=False,
            )

        # Try alternative function
        if self.alternative_func:
            try:
                if asyncio.iscoroutinefunction(self.alternative_func):
                    result = await self.alternative_func(*args, **kwargs)
                else:
                    result = self.alternative_func(*args, **kwargs)

                self._record_fallback(FallbackType.ALTERNATIVE, original_error)
                return FallbackResult(
                    value=result,
                    fallback_used=True,
                    fallback_type=FallbackType.ALTERNATIVE,
                    original_error=str(original_error),
                    degradation_level=DegradationLevel.DEGRADED,
                )

            except Exception as alt_error:
                logger.warning(
                    "alternative_function_failed",
                    name=self.name,
                    error=str(alt_error),
                )

        # Try stale cache
        if cached and cached.is_usable():
            self._record_fallback(FallbackType.CACHED, original_error)
            return FallbackResult(
                value=cached.value,
                fallback_used=True,
                fallback_type=FallbackType.CACHED,
                original_error=str(original_error),
                degradation_level=DegradationLevel.MINIMAL,
                stale=True,
            )

        # Use default value
        if self.default_value is not None:
            self._record_fallback(FallbackType.DEFAULT, original_error)
            return FallbackResult(
                value=self.default_value,
                fallback_used=True,
                fallback_type=FallbackType.DEFAULT,
                original_error=str(original_error),
                degradation_level=DegradationLevel.MINIMAL,
            )

        # No fallback available
        raise original_error

    def _record_fallback(self, fallback_type: FallbackType, error: Exception) -> None:
        """Record fallback usage."""
        self._fallback_count += 1

        if self.on_fallback:
            try:
                self.on_fallback(self.name, fallback_type, error)
            except Exception:
                pass

        logger.info(
            "fallback_used",
            name=self.name,
            fallback_type=fallback_type.value,
            error=str(error),
        )

    def set_degradation_level(self, level: DegradationLevel) -> None:
        """Manually set degradation level."""
        old_level = self._degradation_level
        self._degradation_level = level

        if old_level != level:
            logger.warning(
                "degradation_level_changed",
                name=self.name,
                from_level=old_level.value,
                to_level=level.value,
            )

    def clear_cache(self) -> None:
        """Clear all cached values."""
        self._cache.clear()

    def get_stats(self) -> dict[str, Any]:
        """Get fallback statistics."""
        total = self._success_count + self._fallback_count
        return {
            "name": self.name,
            "degradation_level": self._degradation_level.value,
            "success_count": self._success_count,
            "fallback_count": self._fallback_count,
            "fallback_rate": self._fallback_count / total if total > 0 else 0,
            "cache_size": len(self._cache),
        }


class DegradationManager:
    """
    Centralized manager for system-wide degradation.

    Coordinates degradation across multiple components.
    """

    def __init__(self):
        self._strategies: dict[str, FallbackStrategy] = {}
        self._global_level = DegradationLevel.NORMAL
        self._feature_states: dict[str, bool] = {}

    def register(self, strategy: FallbackStrategy) -> None:
        """Register a fallback strategy."""
        self._strategies[strategy.name] = strategy

    def get(self, name: str) -> FallbackStrategy | None:
        """Get a fallback strategy by name."""
        return self._strategies.get(name)

    def set_global_degradation(self, level: DegradationLevel) -> None:
        """Set global degradation level for all strategies."""
        self._global_level = level

        for strategy in self._strategies.values():
            strategy.set_degradation_level(level)

        logger.warning(
            "global_degradation_changed",
            level=level.value,
            affected_strategies=len(self._strategies),
        )

    def disable_feature(self, feature: str) -> None:
        """Disable a specific feature."""
        self._feature_states[feature] = False
        logger.info("feature_disabled", feature=feature)

    def enable_feature(self, feature: str) -> None:
        """Enable a specific feature."""
        self._feature_states[feature] = True
        logger.info("feature_enabled", feature=feature)

    def is_feature_enabled(self, feature: str, default: bool = True) -> bool:
        """Check if a feature is enabled."""
        return self._feature_states.get(feature, default)

    def get_system_status(self) -> dict[str, Any]:
        """Get overall system degradation status."""
        return {
            "global_level": self._global_level.value,
            "strategies": {
                name: strategy.get_stats() for name, strategy in self._strategies.items()
            },
            "disabled_features": [f for f, enabled in self._feature_states.items() if not enabled],
        }


def with_fallback(
    default: Any = None,
    cache_ttl: int = 300,
    alternative: Callable | None = None,
):
    """
    Decorator to add fallback behavior to a function.

    Usage:
        @with_fallback(default=[], cache_ttl=600)
        async def get_items():
            ...
    """

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        strategy = FallbackStrategy(
            name=func.__name__,
            cache_ttl=cache_ttl,
            default_value=default,
            alternative_func=alternative,
        )

        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> T:
            result = await strategy.execute(func, *args, **kwargs)
            return result.value

        @wraps(func)
        def sync_wrapper(*args, **kwargs) -> T:
            result = asyncio.get_event_loop().run_until_complete(
                strategy.execute(func, *args, **kwargs)
            )
            return result.value

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator


# Global degradation manager
degradation_manager = DegradationManager()
