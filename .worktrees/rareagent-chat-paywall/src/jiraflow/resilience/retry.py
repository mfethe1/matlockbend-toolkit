"""
Retry policies with configurable backoff strategies.
"""

import asyncio
import random
import time
from abc import ABC, abstractmethod
from collections.abc import Callable
from functools import wraps
from typing import Any, TypeVar

import structlog
from pydantic import BaseModel

logger = structlog.get_logger()

T = TypeVar("T")


class RetryStats(BaseModel):
    """Statistics for retry operations."""

    total_attempts: int = 0
    successful_attempts: int = 0
    failed_attempts: int = 0
    total_retries: int = 0
    total_delay_seconds: float = 0.0
    last_error: str | None = None


class BackoffStrategy(ABC):
    """Base class for backoff strategies."""

    @abstractmethod
    def get_delay(self, attempt: int) -> float:
        """Get delay in seconds for the given attempt number."""
        pass

    @abstractmethod
    def reset(self) -> None:
        """Reset the backoff state."""
        pass


class ConstantBackoff(BackoffStrategy):
    """Constant delay between retries."""

    def __init__(self, delay: float = 1.0):
        self.delay = delay

    def get_delay(self, attempt: int) -> float:
        return self.delay

    def reset(self) -> None:
        pass


class LinearBackoff(BackoffStrategy):
    """Linearly increasing delay between retries."""

    def __init__(self, initial_delay: float = 1.0, increment: float = 1.0, max_delay: float = 60.0):
        self.initial_delay = initial_delay
        self.increment = increment
        self.max_delay = max_delay

    def get_delay(self, attempt: int) -> float:
        delay = self.initial_delay + (attempt - 1) * self.increment
        return min(delay, self.max_delay)

    def reset(self) -> None:
        pass


class ExponentialBackoff(BackoffStrategy):
    """Exponentially increasing delay between retries."""

    def __init__(
        self,
        initial_delay: float = 1.0,
        multiplier: float = 2.0,
        max_delay: float = 60.0,
        jitter: bool = True,
    ):
        self.initial_delay = initial_delay
        self.multiplier = multiplier
        self.max_delay = max_delay
        self.jitter = jitter

    def get_delay(self, attempt: int) -> float:
        delay = self.initial_delay * (self.multiplier ** (attempt - 1))
        delay = min(delay, self.max_delay)

        if self.jitter:
            # Add random jitter (0-25% of delay)
            delay = delay * (1 + random.random() * 0.25)

        return delay

    def reset(self) -> None:
        pass


class DecorrelatedJitterBackoff(BackoffStrategy):
    """
    Decorrelated jitter backoff (AWS recommended).

    Better distribution than exponential backoff for high contention.
    """

    def __init__(
        self,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
    ):
        self.base_delay = base_delay
        self.max_delay = max_delay
        self._last_delay = base_delay

    def get_delay(self, attempt: int) -> float:
        if attempt == 1:
            self._last_delay = self.base_delay
        else:
            self._last_delay = min(
                self.max_delay,
                random.uniform(self.base_delay, self._last_delay * 3),
            )
        return self._last_delay

    def reset(self) -> None:
        self._last_delay = self.base_delay


class RetryPolicy:
    """
    Configurable retry policy.

    Features:
    - Multiple backoff strategies
    - Exception filtering
    - Retry conditions
    - Callbacks for retry events
    - Statistics tracking
    """

    def __init__(
        self,
        max_retries: int = 3,
        backoff: BackoffStrategy | None = None,
        retryable_exceptions: tuple[type[Exception], ...] | None = None,
        non_retryable_exceptions: tuple[type[Exception], ...] | None = None,
        retry_condition: Callable[[Exception], bool] | None = None,
        on_retry: Callable[[int, Exception, float], Any] | None = None,
        on_success: Callable[[int], Any] | None = None,
        on_failure: Callable[[int, Exception], Any] | None = None,
    ):
        self.max_retries = max_retries
        self.backoff = backoff or ExponentialBackoff()
        self.retryable_exceptions = retryable_exceptions or (Exception,)
        self.non_retryable_exceptions = non_retryable_exceptions or ()
        self.retry_condition = retry_condition
        self.on_retry = on_retry
        self.on_success = on_success
        self.on_failure = on_failure

        self._stats = RetryStats()

    def should_retry(self, exception: Exception, attempt: int) -> bool:
        """Determine if the operation should be retried."""
        # Check max retries
        if attempt >= self.max_retries:
            return False

        # Check non-retryable exceptions
        if isinstance(exception, self.non_retryable_exceptions):
            return False

        # Check retryable exceptions
        if not isinstance(exception, self.retryable_exceptions):
            return False

        # Check custom condition
        if self.retry_condition and not self.retry_condition(exception):
            return False

        return True

    async def execute(self, func: Callable[..., T], *args, **kwargs) -> T:
        """Execute a function with retry logic."""
        self.backoff.reset()
        attempt = 0

        while True:
            attempt += 1
            self._stats.total_attempts += 1

            try:
                if asyncio.iscoroutinefunction(func):
                    result = await func(*args, **kwargs)
                else:
                    result = func(*args, **kwargs)

                self._stats.successful_attempts += 1

                if self.on_success:
                    callback_result = self.on_success(attempt)
                    if asyncio.iscoroutine(callback_result):
                        await callback_result

                return result

            except Exception as e:
                self._stats.last_error = str(e)

                if not self.should_retry(e, attempt):
                    self._stats.failed_attempts += 1

                    if self.on_failure:
                        callback_result = self.on_failure(attempt, e)
                        if asyncio.iscoroutine(callback_result):
                            await callback_result

                    raise

                # Calculate delay
                delay = self.backoff.get_delay(attempt)
                self._stats.total_retries += 1
                self._stats.total_delay_seconds += delay

                logger.warning(
                    "retry_attempt",
                    attempt=attempt,
                    max_retries=self.max_retries,
                    delay=delay,
                    error=str(e),
                    error_type=type(e).__name__,
                )

                if self.on_retry:
                    callback_result = self.on_retry(attempt, e, delay)
                    if asyncio.iscoroutine(callback_result):
                        await callback_result

                # Wait before retry
                await asyncio.sleep(delay)

    def get_stats(self) -> RetryStats:
        """Get retry statistics."""
        return self._stats

    def reset_stats(self) -> None:
        """Reset statistics."""
        self._stats = RetryStats()


def retry(
    max_retries: int = 3,
    backoff: BackoffStrategy | None = None,
    retryable_exceptions: tuple[type[Exception], ...] | None = None,
    on_retry: Callable[[int, Exception, float], Any] | None = None,
):
    """
    Decorator to apply retry logic to a function.

    Usage:
        @retry(max_retries=3, backoff=ExponentialBackoff())
        async def call_api():
            ...
    """
    policy = RetryPolicy(
        max_retries=max_retries,
        backoff=backoff,
        retryable_exceptions=retryable_exceptions,
        on_retry=on_retry,
    )

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> T:
            return await policy.execute(func, *args, **kwargs)

        @wraps(func)
        def sync_wrapper(*args, **kwargs) -> T:
            return asyncio.get_event_loop().run_until_complete(
                policy.execute(func, *args, **kwargs)
            )

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator


class RetryBudget:
    """
    Retry budget to limit retries across a system.

    Prevents retry storms by limiting total retries per time window.
    """

    def __init__(
        self,
        max_retries_per_second: float = 10.0,
        window_seconds: float = 10.0,
    ):
        self.max_retries_per_second = max_retries_per_second
        self.window_seconds = window_seconds
        self._retry_times: list[float] = []
        self._lock = asyncio.Lock()

    async def can_retry(self) -> bool:
        """Check if a retry is allowed within the budget."""
        async with self._lock:
            now = time.time()
            cutoff = now - self.window_seconds

            # Remove old entries
            self._retry_times = [t for t in self._retry_times if t > cutoff]

            # Check budget
            max_retries = int(self.max_retries_per_second * self.window_seconds)
            return len(self._retry_times) < max_retries

    async def record_retry(self) -> None:
        """Record a retry attempt."""
        async with self._lock:
            self._retry_times.append(time.time())

    def get_utilization(self) -> float:
        """Get current budget utilization (0.0 to 1.0)."""
        now = time.time()
        cutoff = now - self.window_seconds
        recent_retries = len([t for t in self._retry_times if t > cutoff])
        max_retries = int(self.max_retries_per_second * self.window_seconds)
        return recent_retries / max_retries if max_retries > 0 else 0.0


# Common retry policies
DEFAULT_RETRY = RetryPolicy(
    max_retries=3,
    backoff=ExponentialBackoff(initial_delay=1.0, max_delay=30.0),
)

AGGRESSIVE_RETRY = RetryPolicy(
    max_retries=5,
    backoff=ExponentialBackoff(initial_delay=0.5, max_delay=60.0),
)

CONSERVATIVE_RETRY = RetryPolicy(
    max_retries=2,
    backoff=ConstantBackoff(delay=5.0),
)
