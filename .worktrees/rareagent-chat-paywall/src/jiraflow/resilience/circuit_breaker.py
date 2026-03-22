"""
Circuit breaker pattern for preventing cascading failures.
"""

import asyncio
import time
from collections.abc import Callable
from datetime import UTC, datetime
from enum import Enum
from functools import wraps
from typing import Any, TypeVar

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()

T = TypeVar("T")


class CircuitState(str, Enum):
    """Circuit breaker states."""

    CLOSED = "closed"  # Normal operation
    OPEN = "open"  # Failing, rejecting calls
    HALF_OPEN = "half_open"  # Testing if service recovered


class CircuitBreakerConfig(BaseModel):
    """Configuration for a circuit breaker."""

    failure_threshold: int = 5  # Failures before opening
    success_threshold: int = 3  # Successes to close from half-open
    timeout: float = 30.0  # Seconds before trying half-open
    half_open_max_calls: int = 3  # Max calls in half-open state
    excluded_exceptions: list[str] = Field(default_factory=list)  # Don't count these


class CircuitBreakerStats(BaseModel):
    """Statistics for a circuit breaker."""

    state: CircuitState = CircuitState.CLOSED
    failure_count: int = 0
    success_count: int = 0
    last_failure_time: datetime | None = None
    last_success_time: datetime | None = None
    total_calls: int = 0
    total_failures: int = 0
    total_successes: int = 0
    state_changed_at: datetime = Field(default_factory=datetime.utcnow)
    consecutive_failures: int = 0
    consecutive_successes: int = 0


class CircuitBreakerError(Exception):
    """Raised when circuit breaker is open."""

    def __init__(self, name: str, state: CircuitState, retry_after: float | None = None):
        self.name = name
        self.state = state
        self.retry_after = retry_after
        super().__init__(f"Circuit breaker '{name}' is {state.value}")


class CircuitBreaker:
    """
    Circuit breaker for protecting against cascading failures.

    States:
    - CLOSED: Normal operation, requests pass through
    - OPEN: Failures exceeded threshold, requests are rejected
    - HALF_OPEN: Testing recovery, limited requests allowed

    Usage:
        breaker = CircuitBreaker("external_api")

        @breaker
        async def call_external_api():
            ...
    """

    def __init__(
        self,
        name: str,
        config: CircuitBreakerConfig | None = None,
        on_state_change: Callable[[str, CircuitState, CircuitState], Any] | None = None,
    ):
        self.name = name
        self.config = config or CircuitBreakerConfig()
        self._on_state_change = on_state_change

        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._success_count = 0
        self._last_failure_time: float | None = None
        self._half_open_calls = 0
        self._lock = asyncio.Lock()

        # Stats
        self._stats = CircuitBreakerStats()

    @property
    def state(self) -> CircuitState:
        """Get current state, transitioning from OPEN to HALF_OPEN if timeout elapsed."""
        if self._state == CircuitState.OPEN:
            if self._last_failure_time and self._should_try_reset():
                return CircuitState.HALF_OPEN
        return self._state

    def _should_try_reset(self) -> bool:
        """Check if enough time has passed to try resetting."""
        if self._last_failure_time is None:
            return True
        return time.time() - self._last_failure_time >= self.config.timeout

    async def _transition_to(self, new_state: CircuitState) -> None:
        """Transition to a new state."""
        old_state = self._state
        if old_state == new_state:
            return

        self._state = new_state
        self._stats.state = new_state
        self._stats.state_changed_at = datetime.now(UTC)

        if new_state == CircuitState.CLOSED:
            self._failure_count = 0
            self._success_count = 0
            self._stats.consecutive_failures = 0
        elif new_state == CircuitState.OPEN:
            self._last_failure_time = time.time()
            self._half_open_calls = 0
        elif new_state == CircuitState.HALF_OPEN:
            self._half_open_calls = 0
            self._success_count = 0

        logger.info(
            "circuit_breaker_state_change",
            name=self.name,
            from_state=old_state.value,
            to_state=new_state.value,
        )

        if self._on_state_change:
            try:
                result = self._on_state_change(self.name, old_state, new_state)
                if asyncio.iscoroutine(result):
                    await result
            except Exception as e:
                logger.error("state_change_callback_error", error=str(e))

    async def _record_success(self) -> None:
        """Record a successful call."""
        async with self._lock:
            self._stats.total_calls += 1
            self._stats.total_successes += 1
            self._stats.last_success_time = datetime.now(UTC)
            self._stats.consecutive_successes += 1
            self._stats.consecutive_failures = 0

            current_state = self.state

            if current_state == CircuitState.HALF_OPEN:
                self._success_count += 1
                if self._success_count >= self.config.success_threshold:
                    await self._transition_to(CircuitState.CLOSED)
            elif current_state == CircuitState.CLOSED:
                self._failure_count = 0

    async def _record_failure(self, exception: Exception) -> None:
        """Record a failed call."""
        # Check if exception should be excluded
        exc_name = type(exception).__name__
        if exc_name in self.config.excluded_exceptions:
            return

        async with self._lock:
            self._stats.total_calls += 1
            self._stats.total_failures += 1
            self._stats.last_failure_time = datetime.now(UTC)
            self._stats.consecutive_failures += 1
            self._stats.consecutive_successes = 0

            current_state = self.state

            if current_state == CircuitState.HALF_OPEN:
                # Any failure in half-open returns to open
                await self._transition_to(CircuitState.OPEN)
            elif current_state == CircuitState.CLOSED:
                self._failure_count += 1
                if self._failure_count >= self.config.failure_threshold:
                    await self._transition_to(CircuitState.OPEN)

    async def _can_execute(self) -> bool:
        """Check if a call can be executed."""
        current_state = self.state

        if current_state == CircuitState.CLOSED:
            return True

        if current_state == CircuitState.OPEN:
            if self._should_try_reset():
                await self._transition_to(CircuitState.HALF_OPEN)
                return True
            return False

        if current_state == CircuitState.HALF_OPEN:
            async with self._lock:
                if self._half_open_calls < self.config.half_open_max_calls:
                    self._half_open_calls += 1
                    return True
                return False

        return False

    def get_retry_after(self) -> float | None:
        """Get seconds until circuit might close."""
        if self._state != CircuitState.OPEN:
            return None
        if self._last_failure_time is None:
            return None
        elapsed = time.time() - self._last_failure_time
        remaining = self.config.timeout - elapsed
        return max(0, remaining)

    def get_stats(self) -> CircuitBreakerStats:
        """Get circuit breaker statistics."""
        self._stats.state = self.state
        self._stats.failure_count = self._failure_count
        self._stats.success_count = self._success_count
        return self._stats

    async def execute(self, func: Callable[..., T], *args, **kwargs) -> T:
        """Execute a function with circuit breaker protection."""
        if not await self._can_execute():
            raise CircuitBreakerError(
                self.name,
                self.state,
                self.get_retry_after(),
            )

        try:
            if asyncio.iscoroutinefunction(func):
                result = await func(*args, **kwargs)
            else:
                # Run sync functions in executor to avoid blocking event loop
                loop = asyncio.get_event_loop()
                result = await loop.run_in_executor(
                    None,  # Use default ThreadPoolExecutor
                    lambda: func(*args, **kwargs),
                )
            await self._record_success()
            return result
        except Exception as e:
            await self._record_failure(e)
            raise

    def __call__(self, func: Callable[..., T]) -> Callable[..., T]:
        """Decorator to wrap a function with circuit breaker."""

        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> T:
            return await self.execute(func, *args, **kwargs)

        @wraps(func)
        def sync_wrapper(*args, **kwargs) -> T:
            return asyncio.get_event_loop().run_until_complete(self.execute(func, *args, **kwargs))

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    async def reset(self) -> None:
        """Manually reset the circuit breaker to closed state."""
        async with self._lock:
            await self._transition_to(CircuitState.CLOSED)
            self._failure_count = 0
            self._success_count = 0
            self._last_failure_time = None

        logger.info("circuit_breaker_reset", name=self.name)

    async def force_open(self) -> None:
        """Manually force the circuit breaker to open state."""
        async with self._lock:
            await self._transition_to(CircuitState.OPEN)

        logger.info("circuit_breaker_forced_open", name=self.name)


class CircuitBreakerRegistry:
    """Registry for managing multiple circuit breakers."""

    def __init__(self):
        self._breakers: dict[str, CircuitBreaker] = {}

    def get_or_create(
        self,
        name: str,
        config: CircuitBreakerConfig | None = None,
    ) -> CircuitBreaker:
        """Get or create a circuit breaker."""
        if name not in self._breakers:
            self._breakers[name] = CircuitBreaker(name, config)
        return self._breakers[name]

    def get(self, name: str) -> CircuitBreaker | None:
        """Get a circuit breaker by name."""
        return self._breakers.get(name)

    def get_all_stats(self) -> dict[str, CircuitBreakerStats]:
        """Get stats for all circuit breakers."""
        return {name: cb.get_stats() for name, cb in self._breakers.items()}

    async def reset_all(self) -> None:
        """Reset all circuit breakers."""
        for breaker in self._breakers.values():
            await breaker.reset()


# Global registry
circuit_breakers = CircuitBreakerRegistry()


def circuit_breaker(
    name: str,
    failure_threshold: int = 5,
    timeout: float = 30.0,
):
    """
    Decorator to apply circuit breaker to a function.

    Usage:
        @circuit_breaker("external_api")
        async def call_api():
            ...
    """
    config = CircuitBreakerConfig(
        failure_threshold=failure_threshold,
        timeout=timeout,
    )
    breaker = circuit_breakers.get_or_create(name, config)
    return breaker
