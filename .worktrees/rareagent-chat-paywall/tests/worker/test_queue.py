"""
Tests for worker queue management.

Tests cover:
- Pool initialization and lifecycle
- Race condition prevention in lazy initialization
- Graceful shutdown
- Error handling during pool operations
"""

import asyncio
from unittest.mock import AsyncMock, patch

import pytest


class TestWorkerQueue:
    """Tests for worker queue operations."""

    @pytest.fixture(autouse=True)
    def reset_pool(self):
        """Reset the global pool state before each test."""
        import jiraflow.worker.queue as queue_module

        queue_module._worker_pool = None
        queue_module._pool_lock = None
        yield
        queue_module._worker_pool = None
        queue_module._pool_lock = None

    @pytest.mark.asyncio
    async def test_start_workers_initializes_pool(self):
        """Test that start_workers creates a pool successfully."""
        with patch("jiraflow.worker.queue.create_pool") as mock_create:
            mock_pool = AsyncMock()
            mock_create.return_value = mock_pool

            import jiraflow.worker.queue as queue_module
            from jiraflow.worker.queue import start_workers

            await start_workers()

            assert queue_module._worker_pool is not None
            mock_create.assert_called_once()

    @pytest.mark.asyncio
    async def test_stop_workers_closes_pool(self):
        """Test that stop_workers gracefully shuts down the pool."""
        with patch("jiraflow.worker.queue.create_pool") as mock_create:
            mock_pool = AsyncMock()
            mock_pool.close = AsyncMock()
            mock_create.return_value = mock_pool

            import jiraflow.worker.queue as queue_module
            from jiraflow.worker.queue import start_workers, stop_workers

            await start_workers()
            await stop_workers()

            mock_pool.close.assert_called_once()
            assert queue_module._worker_pool is None

    @pytest.mark.asyncio
    async def test_stop_workers_handles_uninitialized_pool(self):
        """Test that stop_workers handles case when pool was never started."""
        from jiraflow.worker.queue import stop_workers

        # Should not raise
        await stop_workers()

    @pytest.mark.asyncio
    async def test_get_pool_lazy_initializes(self):
        """Test that get_pool lazily initializes the pool if not started."""
        with patch("jiraflow.worker.queue.create_pool") as mock_create:
            mock_pool = AsyncMock()
            mock_pool.enqueue_job = AsyncMock(return_value="job_123")
            mock_create.return_value = mock_pool

            from jiraflow.worker.queue import get_pool

            pool = await get_pool()

            assert pool is not None
            mock_create.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_pool_returns_existing_pool(self):
        """Test that get_pool returns the same pool instance."""
        with patch("jiraflow.worker.queue.create_pool") as mock_create:
            mock_pool = AsyncMock()
            mock_create.return_value = mock_pool

            from jiraflow.worker.queue import get_pool, start_workers

            await start_workers()

            pool1 = await get_pool()
            pool2 = await get_pool()

            assert pool1 is pool2
            # create_pool should only be called once (during start_workers)
            assert mock_create.call_count == 1

    @pytest.mark.asyncio
    async def test_get_pool_race_condition_prevention(self):
        """Test that concurrent get_pool calls don't create multiple pools."""
        call_count = 0

        async def slow_create_pool(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            # Simulate slow pool creation
            await asyncio.sleep(0.1)
            return AsyncMock()

        with patch("jiraflow.worker.queue.create_pool", side_effect=slow_create_pool):
            from jiraflow.worker.queue import get_pool

            # Start multiple concurrent calls
            results = await asyncio.gather(
                get_pool(),
                get_pool(),
                get_pool(),
                get_pool(),
            )

            # All should return the same pool
            assert all(r is results[0] for r in results)
            # create_pool should only be called once due to lock
            assert call_count == 1

    @pytest.mark.asyncio
    async def test_start_workers_handles_creation_failure(self):
        """Test that start_workers handles pool creation failures gracefully."""
        with patch(
            "jiraflow.worker.queue.create_pool", side_effect=Exception("Redis connection failed")
        ):
            from jiraflow.worker.queue import get_pool, start_workers

            # Should not raise, but should set up a mock pool
            await start_workers()

            # Pool should still be usable (mock)
            pool = await get_pool()
            assert pool is not None

    @pytest.mark.asyncio
    async def test_enqueue_job_through_pool(self):
        """Test that jobs can be enqueued through the pool."""
        with patch("jiraflow.worker.queue.create_pool") as mock_create:
            mock_pool = AsyncMock()
            mock_pool.enqueue_job = AsyncMock(return_value="job_123")
            mock_create.return_value = mock_pool

            from jiraflow.worker.queue import get_pool

            pool = await get_pool()
            job_id = await pool.enqueue_job("test_task", "arg1", arg2="value")

            assert job_id == "job_123"
            mock_pool.enqueue_job.assert_called_once_with("test_task", "arg1", arg2="value")


class TestPoolLockCreation:
    """Tests for the pool lock helper function."""

    @pytest.fixture(autouse=True)
    def reset_lock(self):
        """Reset the global lock state before each test."""
        import jiraflow.worker.queue as queue_module

        queue_module._pool_lock = None
        yield
        queue_module._pool_lock = None

    def test_get_pool_lock_creates_lock(self):
        """Test that _get_pool_lock creates a lock if none exists."""
        import jiraflow.worker.queue as queue_module
        from jiraflow.worker.queue import _get_pool_lock

        assert queue_module._pool_lock is None

        lock = _get_pool_lock()

        assert lock is not None
        assert isinstance(lock, asyncio.Lock)

    def test_get_pool_lock_returns_same_lock(self):
        """Test that _get_pool_lock returns the same lock instance."""
        from jiraflow.worker.queue import _get_pool_lock

        lock1 = _get_pool_lock()
        lock2 = _get_pool_lock()

        assert lock1 is lock2


class TestWorkerQueueIntegration:
    """Integration tests for worker queue with Redis mocking."""

    @pytest.fixture(autouse=True)
    def reset_state(self):
        """Reset global state before each test."""
        import jiraflow.worker.queue as queue_module

        queue_module._worker_pool = None
        queue_module._pool_lock = None
        yield
        queue_module._worker_pool = None
        queue_module._pool_lock = None

    @pytest.mark.asyncio
    async def test_full_lifecycle(self):
        """Test full pool lifecycle: start -> use -> stop."""
        with patch("jiraflow.worker.queue.create_pool") as mock_create:
            mock_pool = AsyncMock()
            mock_pool.close = AsyncMock()
            mock_pool.enqueue_job = AsyncMock(return_value="job_456")
            mock_create.return_value = mock_pool

            import jiraflow.worker.queue as queue_module
            from jiraflow.worker.queue import get_pool, start_workers, stop_workers

            # Start
            await start_workers()
            assert queue_module._worker_pool is not None

            # Use
            pool = await get_pool()
            job_id = await pool.enqueue_job("process_ticket", "ticket-123")
            assert job_id == "job_456"

            # Stop
            await stop_workers()
            assert queue_module._worker_pool is None
            mock_pool.close.assert_called_once()

    @pytest.mark.asyncio
    async def test_multiple_start_stop_cycles(self):
        """Test that pool can be started and stopped multiple times."""
        with patch("jiraflow.worker.queue.create_pool") as mock_create:
            mock_pool = AsyncMock()
            mock_pool.close = AsyncMock()
            mock_create.return_value = mock_pool

            from jiraflow.worker.queue import start_workers, stop_workers

            # First cycle
            await start_workers()
            await stop_workers()

            # Second cycle
            mock_pool_2 = AsyncMock()
            mock_pool_2.close = AsyncMock()
            mock_create.return_value = mock_pool_2

            await start_workers()
            await stop_workers()

            assert mock_create.call_count == 2
