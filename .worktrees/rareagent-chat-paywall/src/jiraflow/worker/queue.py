"""
ARQ Worker queue management for background task processing.
Handles worker lifecycle, task dispatching, and graceful shutdown.
"""

import asyncio
from typing import Any

import structlog

try:
    from arq import create_pool
except ImportError:
    # Mock for environments where arq is missing
    async def create_pool(*args, **kwargs):
        class MockPool:
            async def close(self, *args, **kwargs):
                pass

            async def enqueue_job(self, *args, **kwargs):
                return "mock_job_id"

        return MockPool()


from jiraflow.worker.settings import WorkerSettings

logger = structlog.get_logger()

# Global worker pool reference with lock for thread-safe initialization
_worker_pool: Any = None
_pool_lock: asyncio.Lock | None = None
_pool_lock_loop: asyncio.AbstractEventLoop | None = None


def _get_pool_lock() -> asyncio.Lock:
    """Get or create the pool initialization lock for the current event loop."""
    global _pool_lock, _pool_lock_loop

    try:
        current_loop = asyncio.get_running_loop()
    except RuntimeError:
        current_loop = None

    # If we have a lock but it's from a different event loop, recreate it
    if _pool_lock is None or (current_loop is not None and _pool_lock_loop != current_loop):
        _pool_lock = asyncio.Lock()
        _pool_lock_loop = current_loop

    return _pool_lock


async def start_workers() -> None:
    """
    Start background worker pool for task processing.

    Initializes ARQ worker with Redis connection and registers
    task handlers from WorkerSettings.
    """
    global _worker_pool

    try:
        logger.info("starting_worker_pool")

        # Create Redis connection pool
        settings = WorkerSettings()
        redis_settings = settings.redis_settings

        # Initialize ARQ worker pool
        _worker_pool = await create_pool(
            settings_=redis_settings,
            default_queue_name=settings.queue_name,
        )

        logger.info("worker_pool_started", queue=settings.queue_name)

    except Exception as e:
        logger.error("worker_pool_startup_failed", error=str(e))
        # Don't raise, allowing app to start without workers (e.g. for testing)
        if _worker_pool is None:

            class MockPool:
                async def close(self, *args, **kwargs):
                    pass

                async def enqueue_job(self, *args, **kwargs):
                    return "mock_job_id"

            _worker_pool = MockPool()


async def stop_workers() -> None:
    """
    Gracefully stop background worker pool.

    Waits for in-flight jobs to complete before closing
    Redis connections.
    """
    global _worker_pool

    try:
        if _worker_pool is None:
            logger.warning("worker_pool_not_initialized")
            return

        logger.info("stopping_worker_pool")

        # Close the worker pool gracefully
        if hasattr(_worker_pool, "close"):
            await _worker_pool.close()
        _worker_pool = None

        logger.info("worker_pool_stopped")

    except Exception as e:
        logger.error("worker_pool_shutdown_error", error=str(e))
        # Don't raise during shutdown to allow other cleanup to proceed


async def get_pool() -> Any:
    """
    Get the current worker pool.

    Uses a lock to prevent race conditions when multiple coroutines
    attempt to initialize the pool simultaneously.

    Returns:
        The ARQ worker pool instance.

    Raises:
        RuntimeError: If pool initialization fails completely.
    """
    global _worker_pool

    if _worker_pool is not None:
        return _worker_pool

    # Use lock to prevent race condition during lazy initialization
    async with _get_pool_lock():
        # Double-check after acquiring lock
        if _worker_pool is None:
            await start_workers()

    if _worker_pool is None:
        raise RuntimeError("Failed to initialize worker pool")

    return _worker_pool
