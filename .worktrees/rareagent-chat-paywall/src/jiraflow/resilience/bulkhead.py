"""
Bulkhead pattern for resource isolation and failure containment.
"""

import asyncio
import time
from collections import deque
from collections.abc import Callable
from functools import wraps
from typing import TypeVar

import structlog
from pydantic import BaseModel

logger = structlog.get_logger()

T = TypeVar("T")


class BulkheadStats(BaseModel):
    """Statistics for a bulkhead."""

    name: str
    max_concurrent: int
    current_concurrent: int = 0
    max_queue_size: int
    current_queue_size: int = 0
    total_accepted: int = 0
    total_rejected: int = 0
    total_completed: int = 0
    total_failed: int = 0
    total_timeout: int = 0
    avg_wait_time_ms: float = 0.0
    avg_execution_time_ms: float = 0.0


class BulkheadFullError(Exception):
    """Raised when bulkhead is at capacity."""

    def __init__(self, name: str, concurrent: int, queue_size: int):
        self.name = name
        self.concurrent = concurrent
        self.queue_size = queue_size
        super().__init__(f"Bulkhead '{name}' is full: {concurrent} concurrent, {queue_size} queued")


class Bulkhead:
    """
    Bulkhead for isolating resources and limiting concurrency.

    Prevents a single component from consuming all resources.

    Features:
    - Concurrent execution limiting
    - Queue with optional timeout
    - Fairness options
    - Statistics tracking
    """

    def __init__(
        self,
        name: str,
        max_concurrent: int = 10,
        max_queue_size: int = 100,
        queue_timeout: float | None = None,
    ):
        self.name = name
        self.max_concurrent = max_concurrent
        self.max_queue_size = max_queue_size
        self.queue_timeout = queue_timeout

        self._semaphore = asyncio.Semaphore(max_concurrent)
        self._current_concurrent = 0
        self._queue: deque = deque()
        self._lock = asyncio.Lock()

        # Stats
        self._total_accepted = 0
        self._total_rejected = 0
        self._total_completed = 0
        self._total_failed = 0
        self._total_timeout = 0
        self._wait_times: list[float] = []
        self._execution_times: list[float] = []

    async def acquire(self) -> bool:
        """
        Acquire a slot in the bulkhead.

        Returns True if acquired, False if rejected.
        """
        async with self._lock:
            # Check if we can execute immediately
            if self._current_concurrent < self.max_concurrent:
                self._current_concurrent += 1
                self._total_accepted += 1
                return True

            # Check queue capacity
            if len(self._queue) >= self.max_queue_size:
                self._total_rejected += 1
                return False

            # Add to queue
            event = asyncio.Event()
            entry_time = time.time()
            self._queue.append((event, entry_time))

        # Wait for slot
        try:
            if self.queue_timeout:
                await asyncio.wait_for(event.wait(), timeout=self.queue_timeout)
            else:
                await event.wait()

            wait_time = (time.time() - entry_time) * 1000
            self._wait_times.append(wait_time)

            return True

        except TimeoutError:
            async with self._lock:
                # Remove from queue
                self._queue = deque((e, t) for e, t in self._queue if e != event)
                self._total_timeout += 1
            return False

    async def release(self, success: bool = True) -> None:
        """Release a slot in the bulkhead."""
        async with self._lock:
            self._current_concurrent -= 1

            if success:
                self._total_completed += 1
            else:
                self._total_failed += 1

            # Wake up next in queue
            if self._queue:
                event, _ = self._queue.popleft()
                self._current_concurrent += 1
                event.set()

    async def execute(self, func: Callable[..., T], *args, **kwargs) -> T:
        """Execute a function within the bulkhead."""
        if not await self.acquire():
            raise BulkheadFullError(
                self.name,
                self._current_concurrent,
                len(self._queue),
            )

        start_time = time.time()
        success = False

        try:
            if asyncio.iscoroutinefunction(func):
                result = await func(*args, **kwargs)
            else:
                result = func(*args, **kwargs)
            success = True
            return result
        finally:
            execution_time = (time.time() - start_time) * 1000
            self._execution_times.append(execution_time)
            await self.release(success)

    def get_stats(self) -> BulkheadStats:
        """Get bulkhead statistics."""
        avg_wait = (
            sum(self._wait_times[-100:]) / len(self._wait_times[-100:]) if self._wait_times else 0
        )
        avg_exec = (
            sum(self._execution_times[-100:]) / len(self._execution_times[-100:])
            if self._execution_times
            else 0
        )

        return BulkheadStats(
            name=self.name,
            max_concurrent=self.max_concurrent,
            current_concurrent=self._current_concurrent,
            max_queue_size=self.max_queue_size,
            current_queue_size=len(self._queue),
            total_accepted=self._total_accepted,
            total_rejected=self._total_rejected,
            total_completed=self._total_completed,
            total_failed=self._total_failed,
            total_timeout=self._total_timeout,
            avg_wait_time_ms=avg_wait,
            avg_execution_time_ms=avg_exec,
        )

    def __call__(self, func: Callable[..., T]) -> Callable[..., T]:
        """Decorator to wrap a function with bulkhead."""

        @wraps(func)
        async def wrapper(*args, **kwargs) -> T:
            return await self.execute(func, *args, **kwargs)

        return wrapper


class ThreadPoolBulkhead:
    """
    Bulkhead using a thread pool for CPU-bound or blocking operations.

    Isolates blocking operations from the async event loop.
    """

    def __init__(
        self,
        name: str,
        max_workers: int = 4,
        max_queue_size: int = 100,
    ):
        self.name = name
        self.max_workers = max_workers
        self.max_queue_size = max_queue_size

        from concurrent.futures import ThreadPoolExecutor

        self._executor = ThreadPoolExecutor(
            max_workers=max_workers,
            thread_name_prefix=f"bulkhead_{name}_",
        )
        self._queue_size = 0
        self._lock = asyncio.Lock()

    async def execute(self, func: Callable[..., T], *args, **kwargs) -> T:
        """Execute a blocking function in the thread pool."""
        async with self._lock:
            if self._queue_size >= self.max_queue_size:
                raise BulkheadFullError(self.name, self.max_workers, self._queue_size)
            self._queue_size += 1

        try:
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                self._executor,
                lambda: func(*args, **kwargs),
            )
            return result
        finally:
            async with self._lock:
                self._queue_size -= 1

    def shutdown(self, wait: bool = True) -> None:
        """Shutdown the thread pool."""
        self._executor.shutdown(wait=wait)


class BulkheadGroup:
    """
    Group of bulkheads for hierarchical resource isolation.

    Example:
        group = BulkheadGroup("api")
        group.add("jira", max_concurrent=10)
        group.add("github", max_concurrent=10)

        async with group.acquire("jira"):
            ...
    """

    def __init__(self, name: str, max_total_concurrent: int | None = None):
        self.name = name
        self.max_total_concurrent = max_total_concurrent
        self._bulkheads: dict[str, Bulkhead] = {}
        self._total_semaphore: asyncio.Semaphore | None = None

        if max_total_concurrent:
            self._total_semaphore = asyncio.Semaphore(max_total_concurrent)

    def add(
        self,
        name: str,
        max_concurrent: int = 10,
        max_queue_size: int = 100,
        queue_timeout: float | None = None,
    ) -> Bulkhead:
        """Add a bulkhead to the group."""
        bulkhead = Bulkhead(
            name=f"{self.name}.{name}",
            max_concurrent=max_concurrent,
            max_queue_size=max_queue_size,
            queue_timeout=queue_timeout,
        )
        self._bulkheads[name] = bulkhead
        return bulkhead

    def get(self, name: str) -> Bulkhead | None:
        """Get a bulkhead by name."""
        return self._bulkheads.get(name)

    async def execute(
        self,
        bulkhead_name: str,
        func: Callable[..., T],
        *args,
        **kwargs,
    ) -> T:
        """Execute a function within a specific bulkhead."""
        bulkhead = self._bulkheads.get(bulkhead_name)
        if not bulkhead:
            raise ValueError(f"Unknown bulkhead: {bulkhead_name}")

        # Check total limit
        if self._total_semaphore:
            async with self._total_semaphore:
                return await bulkhead.execute(func, *args, **kwargs)
        else:
            return await bulkhead.execute(func, *args, **kwargs)

    def get_all_stats(self) -> dict[str, BulkheadStats]:
        """Get stats for all bulkheads in the group."""
        return {name: bh.get_stats() for name, bh in self._bulkheads.items()}


def bulkhead(
    name: str,
    max_concurrent: int = 10,
    max_queue_size: int = 100,
    queue_timeout: float | None = None,
):
    """
    Decorator to apply bulkhead to a function.

    Usage:
        @bulkhead("external_api", max_concurrent=5)
        async def call_api():
            ...
    """
    bh = Bulkhead(
        name=name,
        max_concurrent=max_concurrent,
        max_queue_size=max_queue_size,
        queue_timeout=queue_timeout,
    )
    return bh
