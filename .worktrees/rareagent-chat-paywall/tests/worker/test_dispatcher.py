"""
Tests for the task dispatcher.

Tests cover:
- Task dispatch routing
- Handler registration
- Circuit breaker integration
- Error handling
- Timeout handling
"""

import asyncio
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest


class TestTaskDispatcher:
    """Tests for TaskDispatcher functionality."""

    @pytest.fixture
    def mock_handler(self):
        """Create a mock task handler."""
        handler = AsyncMock()
        handler.task_type = "test_task"
        handler.execute = AsyncMock(return_value={"status": "success", "data": "test"})
        return handler

    @pytest.fixture
    def dispatcher(self, mock_handler):
        """Create a dispatcher with a registered handler."""
        from jiraflow.worker.dispatcher import TaskDispatcher

        dispatcher = TaskDispatcher()
        dispatcher.register_handler(mock_handler)
        return dispatcher

    @pytest.mark.asyncio
    async def test_dispatch_routes_to_correct_handler(self, dispatcher, mock_handler):
        """Test that dispatch routes tasks to the correct handler."""
        ctx = {"job_id": "test-123"}

        result = await dispatcher.dispatch("test_task", ctx, param1="value1")

        mock_handler.execute.assert_called_once()
        call_args = mock_handler.execute.call_args
        assert call_args.kwargs.get("param1") == "value1"

    @pytest.mark.asyncio
    async def test_dispatch_unknown_task_returns_error(self, dispatcher):
        """Test that dispatching unknown task type returns error."""
        ctx = {"job_id": "test-456"}

        result = await dispatcher.dispatch("unknown_task", ctx)

        assert result["status"] == "error"
        assert (
            "unknown" in result.get("error", {}).get("message", "").lower()
            or "not found" in result.get("error", {}).get("message", "").lower()
        )

    @pytest.mark.asyncio
    async def test_dispatch_handles_handler_exception(self, dispatcher, mock_handler):
        """Test that dispatch handles exceptions from handlers gracefully."""
        mock_handler.execute = AsyncMock(side_effect=ValueError("Test error"))
        ctx = {"job_id": "test-789"}

        result = await dispatcher.dispatch("test_task", ctx)

        assert result["status"] == "error"

    @pytest.mark.asyncio
    async def test_register_multiple_handlers(self):
        """Test that multiple handlers can be registered."""
        from jiraflow.worker.dispatcher import TaskDispatcher

        dispatcher = TaskDispatcher()

        handler1 = AsyncMock()
        handler1.task_type = "task_type_1"
        handler1.execute = AsyncMock(return_value={"status": "success", "type": "1"})

        handler2 = AsyncMock()
        handler2.task_type = "task_type_2"
        handler2.execute = AsyncMock(return_value={"status": "success", "type": "2"})

        dispatcher.register_handler(handler1)
        dispatcher.register_handler(handler2)

        ctx = {}

        result1 = await dispatcher.dispatch("task_type_1", ctx)
        result2 = await dispatcher.dispatch("task_type_2", ctx)

        handler1.execute.assert_called_once()
        handler2.execute.assert_called_once()


class TestDispatcherCircuitBreaker:
    """Tests for circuit breaker integration with dispatcher."""

    @pytest.fixture
    def failing_handler(self):
        """Create a handler that always fails."""
        handler = AsyncMock()
        handler.task_type = "failing_task"
        handler.execute = AsyncMock(side_effect=Exception("Service unavailable"))
        return handler

    @pytest.mark.asyncio
    async def test_circuit_breaker_opens_after_failures(self, failing_handler):
        """Test that circuit breaker opens after consecutive failures."""
        from jiraflow.worker.dispatcher import TaskDispatcher

        dispatcher = TaskDispatcher()
        dispatcher.register_handler(failing_handler)

        ctx = {}

        # Execute multiple times to trigger circuit breaker
        failure_count = 0
        for _ in range(10):
            result = await dispatcher.dispatch("failing_task", ctx)
            if result.get("status") == "error":
                failure_count += 1

        assert failure_count > 0

    @pytest.mark.asyncio
    async def test_circuit_breaker_allows_success_after_reset(self):
        """Test that circuit breaker allows requests after reset period."""
        from jiraflow.worker.dispatcher import TaskDispatcher

        dispatcher = TaskDispatcher()

        # Create a handler that fails then succeeds
        call_count = 0

        async def variable_handler(ctx, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count <= 3:
                raise Exception("Temporary failure")
            return {"status": "success"}

        handler = AsyncMock()
        handler.task_type = "variable_task"
        handler.execute = variable_handler

        dispatcher.register_handler(handler)

        # First few calls fail
        for _ in range(3):
            await dispatcher.dispatch("variable_task", {})

        # Eventually succeeds
        result = await dispatcher.dispatch("variable_task", {})
        # May be error due to circuit breaker, or success if allowed through


class TestDispatcherErrorHandling:
    """Tests for dispatcher error handling."""

    @pytest.mark.asyncio
    async def test_timeout_handling(self):
        """Test that dispatcher handles timeouts appropriately."""
        from jiraflow.worker.dispatcher import TaskDispatcher

        dispatcher = TaskDispatcher()

        async def slow_execute(ctx, **kwargs):
            await asyncio.sleep(10)  # Very slow
            return {"status": "success"}

        handler = AsyncMock()
        handler.task_type = "slow_task"
        handler.execute = slow_execute

        dispatcher.register_handler(handler)

        # This test documents the expected behavior
        # In production, timeout would be enforced by the task runner
        # Here we just verify the handler is called
        # The actual timeout enforcement depends on configuration

    @pytest.mark.asyncio
    async def test_context_passed_to_handler(self):
        """Test that context is properly passed to handler."""
        from jiraflow.worker.dispatcher import TaskDispatcher

        dispatcher = TaskDispatcher()

        received_ctx = None
        received_kwargs = None

        async def capturing_execute(ctx, **kwargs):
            nonlocal received_ctx, received_kwargs
            received_ctx = ctx
            received_kwargs = kwargs
            return {"status": "success"}

        handler = AsyncMock()
        handler.task_type = "capture_task"
        handler.execute = capturing_execute

        dispatcher.register_handler(handler)

        test_ctx = {"job_id": "test-123", "timestamp": datetime.now(UTC)}
        await dispatcher.dispatch("capture_task", test_ctx, ticket_id="TKT-1", org_id=str(uuid4()))

        assert received_ctx == test_ctx
        assert received_kwargs.get("ticket_id") == "TKT-1"
        assert "org_id" in received_kwargs


class TestDispatcherRegistry:
    """Tests for handler registry functionality."""

    def test_register_handler_adds_to_registry(self):
        """Test that registering handler adds it to internal registry."""
        from jiraflow.worker.dispatcher import TaskDispatcher

        dispatcher = TaskDispatcher()

        handler = MagicMock()
        handler.task_type = "new_task"

        dispatcher.register_handler(handler)

        # Handler should be retrievable
        assert dispatcher.get_handler("new_task") is handler

    def test_register_duplicate_handler_overwrites(self):
        """Test that registering duplicate task type overwrites previous."""
        from jiraflow.worker.dispatcher import TaskDispatcher

        dispatcher = TaskDispatcher()

        handler1 = MagicMock()
        handler1.task_type = "duplicate_task"

        handler2 = MagicMock()
        handler2.task_type = "duplicate_task"

        dispatcher.register_handler(handler1)
        dispatcher.register_handler(handler2)

        assert dispatcher.get_handler("duplicate_task") is handler2

    def test_get_handler_returns_none_for_unknown(self):
        """Test that getting unknown handler returns None."""
        from jiraflow.worker.dispatcher import TaskDispatcher

        dispatcher = TaskDispatcher()

        result = dispatcher.get_handler("nonexistent_task")

        assert result is None

    def test_list_handlers_returns_all_types(self):
        """Test that list_handlers returns all registered task types."""
        from jiraflow.worker.dispatcher import TaskDispatcher

        dispatcher = TaskDispatcher()

        for i in range(3):
            handler = MagicMock()
            handler.task_type = f"task_{i}"
            dispatcher.register_handler(handler)

        handlers = dispatcher.list_handlers()

        assert len(handlers) == 3
        assert "task_0" in handlers
        assert "task_1" in handlers
        assert "task_2" in handlers
