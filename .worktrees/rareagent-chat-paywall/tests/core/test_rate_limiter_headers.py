import time

import pytest

from jiraflow.api.middleware.rate_limit import RATE_LIMITS, RateLimitTier, RateLimiter
from jiraflow.core.cache import cache


@pytest.mark.asyncio
async def test_retry_after_is_time_until_reset_not_full_window():
    """Retry-After should be seconds until reset, not always the full window."""

    limiter = RateLimiter(prefix="testratelimit")

    original = RATE_LIMITS[RateLimitTier.FREE]
    RATE_LIMITS[RateLimitTier.FREE] = type(original)(
        requests_per_minute=2,
        requests_per_hour=100,
        requests_per_day=500,
        burst_size=5,
    )

    try:
        now = int(time.time())
        window_size = 60
        oldest_ts = now - 20
        second_ts = now - 10

        # Pre-populate the minute window with 2 requests so the next check denies.
        key = limiter._make_key("user-1", "minute")
        await cache.client.zadd(key, {str(oldest_ts): oldest_ts, str(second_ts): second_ts})

        allowed, headers = await limiter.check_rate_limit("user-1", tier=RateLimitTier.FREE)
        assert allowed is False

        # Reset = oldest + window
        assert headers["X-RateLimit-Reset"] == str(oldest_ts + window_size)

        # Retry-After = reset_at - now
        assert headers["Retry-After"] == "40"

    finally:
        RATE_LIMITS[RateLimitTier.FREE] = original
