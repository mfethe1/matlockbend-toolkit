"""
Rate limiting middleware using Redis for distributed rate limiting.
Supports multiple rate limit tiers based on subscription plan.
"""

import time
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum

import structlog
from fastapi import HTTPException, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from jiraflow.core.cache import cache

logger = structlog.get_logger()


class RateLimitTier(str, Enum):
    """Rate limit tiers based on subscription plan."""

    FREE = "free"
    STARTER = "starter"
    TEAM = "team"
    ENTERPRISE = "enterprise"
    UNLIMITED = "unlimited"


@dataclass
class RateLimitConfig:
    """Rate limit configuration for a tier."""

    requests_per_minute: int
    requests_per_hour: int
    requests_per_day: int
    burst_size: int  # Max requests in short burst


# Default rate limits per tier
RATE_LIMITS: dict[RateLimitTier, RateLimitConfig] = {
    RateLimitTier.FREE: RateLimitConfig(
        requests_per_minute=10,
        requests_per_hour=100,
        requests_per_day=500,
        burst_size=5,
    ),
    RateLimitTier.STARTER: RateLimitConfig(
        requests_per_minute=60,
        requests_per_hour=1000,
        requests_per_day=10000,
        burst_size=20,
    ),
    RateLimitTier.TEAM: RateLimitConfig(
        requests_per_minute=120,
        requests_per_hour=5000,
        requests_per_day=50000,
        burst_size=50,
    ),
    RateLimitTier.ENTERPRISE: RateLimitConfig(
        requests_per_minute=300,
        requests_per_hour=20000,
        requests_per_day=200000,
        burst_size=100,
    ),
    RateLimitTier.UNLIMITED: RateLimitConfig(
        requests_per_minute=10000,
        requests_per_hour=1000000,
        requests_per_day=10000000,
        burst_size=1000,
    ),
}


class RateLimiter:
    """
    Distributed rate limiter using Redis sliding window.

    Features:
    - Sliding window algorithm for smooth rate limiting
    - Multiple time windows (minute, hour, day)
    - Burst protection
    - Per-user and per-IP rate limiting
    - Subscription tier awareness
    """

    def __init__(self, prefix: str = "ratelimit"):
        self.prefix = prefix

    def _make_key(self, identifier: str, window: str) -> str:
        """Create rate limit key."""
        return f"{self.prefix}:{identifier}:{window}"

    async def check_rate_limit(
        self,
        identifier: str,
        tier: RateLimitTier = RateLimitTier.FREE,
    ) -> tuple[bool, dict[str, int]]:
        """
        Check if request should be allowed.

        Args:
            identifier: User ID or IP address
            tier: Subscription tier

        Returns:
            Tuple of (allowed, headers) where headers contain rate limit info
        """
        config = RATE_LIMITS.get(tier, RATE_LIMITS[RateLimitTier.FREE])
        now = int(time.time())

        # Check each time window
        windows = [
            ("minute", 60, config.requests_per_minute),
            ("hour", 3600, config.requests_per_hour),
            ("day", 86400, config.requests_per_day),
        ]

        headers = {}
        allowed = True

        for window_name, window_size, limit in windows:
            key = self._make_key(identifier, window_name)
            window_start = now - window_size

            try:
                # Two-phase pipeline:
                #   1) prune + count (+ oldest) to decide allow/deny
                #   2) record the request only if allowed
                #
                # This avoids "count then add" races where a denied request still
                # increments the usage counters.
                pipe = cache.client.pipeline()
                pipe.zremrangebyscore(key, 0, window_start)
                pipe.zcard(key)
                pipe.zrange(key, 0, 0, withscores=True)  # oldest entry in window (if any)
                pipe.expire(key, window_size)
                results = await pipe.execute()

                current_count = int(results[1] or 0)
                oldest = results[2] or []

                # Compute reset timestamp based on the oldest request in the window.
                # If there is no history, fall back to a full window from "now".
                oldest_ts: int | None = None
                if oldest:
                    # fakeredis/redis-py returns: [(b"member", score)]
                    try:
                        oldest_ts = int(oldest[0][1])
                    except Exception:
                        oldest_ts = None

                reset_at = (oldest_ts + window_size) if oldest_ts is not None else (now + window_size)

                # Update headers with the most user-visible window (minute).
                if window_name == "minute":
                    headers["X-RateLimit-Limit"] = str(limit)
                    headers["X-RateLimit-Remaining"] = str(max(0, limit - current_count - 1))
                    headers["X-RateLimit-Reset"] = str(reset_at)

                if current_count >= limit:
                    allowed = False
                    retry_after = max(0, int(reset_at - now))
                    headers["Retry-After"] = str(retry_after)

                    logger.warning(
                        "rate_limit_exceeded",
                        identifier=identifier,
                        window=window_name,
                        current=current_count,
                        limit=limit,
                        retry_after_seconds=retry_after,
                        reset_at=reset_at,
                    )
                    break

                # Allowed: record the current request.
                pipe2 = cache.client.pipeline()
                pipe2.zadd(key, {str(now): now})
                pipe2.expire(key, window_size)
                await pipe2.execute()

            except (ConnectionError, TimeoutError, AttributeError, ValueError) as e:
                logger.error(
                    "rate_limit_check_error",
                    identifier=identifier,
                    error=str(e),
                )
                raise HTTPException(
                    status_code=503,
                    detail="Rate limiting service temporarily unavailable",
                ) from e

        return allowed, headers

    async def get_usage(
        self,
        identifier: str,
    ) -> dict[str, int]:
        """
        Get current rate limit usage.

        Args:
            identifier: User ID or IP address

        Returns:
            Dict with current counts per window
        """
        now = int(time.time())
        usage = {}

        windows = [
            ("minute", 60),
            ("hour", 3600),
            ("day", 86400),
        ]

        for window_name, window_size in windows:
            key = self._make_key(identifier, window_name)
            window_start = now - window_size

            try:
                count = await cache.client.zcount(key, window_start, now)
                usage[window_name] = count
            except (ConnectionError, TimeoutError, AttributeError):
                usage[window_name] = 0

        return usage


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    FastAPI middleware for rate limiting.

    Extracts user identity from JWT or uses IP address.
    Applies rate limits based on subscription tier.

    Security:
    - Auth endpoints fail closed (503) when rate limiting unavailable
    - Other endpoints fail open (allow) when rate limiting unavailable
    """

    def __init__(
        self,
        app,
        limiter: RateLimiter | None = None,
        get_tier: Callable[[Request], RateLimitTier] | None = None,
        exclude_paths: list[str] | None = None,
        fail_closed_paths: list[str] | None = None,
    ):
        super().__init__(app)
        self.limiter = limiter or RateLimiter()
        self.get_tier = get_tier or self._default_get_tier
        self.exclude_paths = exclude_paths or [
            # Liveness/readiness endpoints must never be rate limited.
            # We expose these both at root and under /api/v1 for frontend consistency.
            "/health",
            "/ready",
            "/status",
            "/version",
            "/startup",
            "/health/worker",
            "/api/v1/health",
            "/api/v1/ready",
            "/api/v1/status",
            "/api/v1/version",
            "/api/v1/startup",
            "/api/v1/health/worker",
            "/api/v1/memu",  # memU has dedicated key auth; avoid shared IP throttling on agent traffic
            "/metrics",
            "/docs",
            "/openapi.json",
        ]
        self.fail_closed_paths = fail_closed_paths or []

    def _default_get_tier(self, request: Request) -> RateLimitTier:
        """Default tier extraction from request."""
        # Check if user info is in request state (set by auth middleware)
        if hasattr(request.state, "user"):
            user = request.state.user
            plan = getattr(user, "subscription_plan", None)
            if plan:
                return RateLimitTier(plan)
        return RateLimitTier.FREE

    def _get_identifier(self, request: Request) -> str:
        """Get rate limit identifier (user ID or IP)."""
        # Prefer user ID if authenticated
        if hasattr(request.state, "user"):
            user = request.state.user
            user_id = getattr(user, "id", None)
            if user_id:
                return f"user:{user_id}"

        # Fall back to IP address
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            ip = forwarded.split(",")[0].strip()
        else:
            ip = request.client.host if request.client else "unknown"

        return f"ip:{ip}"

    async def dispatch(
        self,
        request: Request,
        call_next: Callable,
    ) -> Response:
        """Process request through rate limiter."""
        if any(request.url.path.startswith(path) for path in self.exclude_paths):
            return await call_next(request)

        identifier = self._get_identifier(request)
        tier = self.get_tier(request)

        is_fail_closed_path = any(
            request.url.path.startswith(path) for path in self.fail_closed_paths
        )

        try:
            allowed, headers = await self.limiter.check_rate_limit(identifier, tier)

            if not allowed:
                raise HTTPException(
                    status_code=429,
                    detail="Rate limit exceeded. Please try again later.",
                    headers={k: str(v) for k, v in headers.items()},
                )

            response = await call_next(request)

            for key, value in headers.items():
                response.headers[key] = str(value)

            return response

        except HTTPException:
            raise
        except (ConnectionError, TimeoutError, AttributeError, KeyError) as e:
            logger.error(
                "rate_limit_middleware_error",
                path=request.url.path,
                error=str(e),
                fail_closed=is_fail_closed_path,
            )

            if is_fail_closed_path:
                raise HTTPException(
                    status_code=503,
                    detail="Rate limiting service unavailable. Authentication endpoints are temporarily unavailable.",
                ) from e

            return await call_next(request)


# Convenience function for route-level rate limiting
def rate_limit(
    requests_per_minute: int = 60,
    requests_per_hour: int | None = None,
    key_func: Callable[[Request], str] | None = None,
):
    """
    Decorator for route-specific rate limiting.

    Usage:
        @router.get("/expensive-operation")
        @rate_limit(requests_per_minute=10)
        async def expensive_operation():
            ...

    Args:
        requests_per_minute: Max requests per minute
        requests_per_hour: Max requests per hour (optional)
        key_func: Custom function to generate rate limit key
    """
    from functools import wraps

    limiter = RateLimiter(prefix="ratelimit:route")

    def decorator(func):
        @wraps(func)
        async def wrapper(request: Request, *args, **kwargs):
            # Generate key
            if key_func:
                identifier = key_func(request)
            else:
                identifier = f"{request.url.path}"
                if hasattr(request.state, "user"):
                    identifier += f":{request.state.user.id}"

            # Manual rate limit check using minute window
            key = limiter._make_key(identifier, "route_minute")

            try:
                count = await cache.client.incr(key)
                if count == 1:
                    await cache.client.expire(key, 60)

                if count > requests_per_minute:
                    raise HTTPException(
                        status_code=429,
                        detail="Rate limit exceeded for this endpoint.",
                        headers={
                            "Retry-After": "60",
                            "X-RateLimit-Limit": str(requests_per_minute),
                            "X-RateLimit-Remaining": "0",
                        },
                    )
            except HTTPException:
                raise
            except (ConnectionError, TimeoutError, AttributeError) as e:
                logger.error("route_rate_limit_error", error=str(e))
                # Fail open

            return await func(request, *args, **kwargs)

        return wrapper

    return decorator
