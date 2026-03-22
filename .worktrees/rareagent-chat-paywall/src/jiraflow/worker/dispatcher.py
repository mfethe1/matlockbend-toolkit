# Imports
from typing import Any

import structlog

from jiraflow.resilience.circuit_breaker import (
    CircuitBreakerConfig,
    CircuitBreakerError,
    circuit_breakers,
)
from jiraflow.worker.base import TaskHandler
from jiraflow.worker.types import TaskResult, TaskStatus

logger = structlog.get_logger()


class TaskDispatcher:
    """
    Registry and dispatcher for task handlers.
    """

    def __init__(self):
        self._handlers: dict[str, TaskHandler] = {}

    def register(self, handler_cls: type[TaskHandler]) -> None:
        """Register a task handler class."""
        handler = handler_cls()
        self._handlers[handler.task_type] = handler
        logger.info("task_handler_registered", task_type=handler.task_type)

    def register_handler(self, handler: TaskHandler) -> None:
        """Register a task handler instance (for testing/backwards compatibility)."""
        task_type = getattr(handler, "task_type", None)
        if task_type:
            self._handlers[task_type] = handler
            logger.info("task_handler_registered", task_type=task_type)

    def get_handler(self, task_type: str) -> TaskHandler | None:
        """Get handler instance for a task type."""
        return self._handlers.get(task_type)

    def list_handlers(self) -> list[str]:
        """List all registered task types."""
        return list(self._handlers.keys())

    async def dispatch(
        self,
        task_type_or_ctx: str | dict[str, Any],
        ctx_or_task_type: dict[str, Any] | str = None,
        **kwargs: Any,
    ) -> TaskResult:
        """
        Dispatch a task to its registered handler.

        Supports two call signatures for backwards compatibility:
        - dispatch(task_type, ctx, **kwargs) - new style
        - dispatch(ctx, task_type, **kwargs) - old style
        """
        # Handle both parameter orderings
        if isinstance(task_type_or_ctx, str):
            # New style: dispatch(task_type, ctx, **kwargs)
            task_type = task_type_or_ctx
            ctx = ctx_or_task_type if isinstance(ctx_or_task_type, dict) else {}
        else:
            # Old style: dispatch(ctx, task_type, **kwargs)
            ctx = task_type_or_ctx if isinstance(task_type_or_ctx, dict) else {}
            task_type = ctx_or_task_type if isinstance(ctx_or_task_type, str) else ""

        handler = self.get_handler(task_type)
        if not handler:
            logger.error("unknown_task_type", task_type=task_type)
            return {
                "status": TaskStatus.ERROR.value,
                "status_message": f"Unknown task type: {task_type}",
                "error": {"code": "UNKNOWN_TASK", "message": f"No handler for {task_type}"},
            }

        logger.info("dispatching_task", task_type=task_type)

        # Get or create circuit breaker for this task type
        # Default config: 5 failures, 30s timeout
        breaker = circuit_breakers.get_or_create(
            f"task:{task_type}", CircuitBreakerConfig(failure_threshold=5, timeout=30.0)
        )

        try:
            return await breaker.execute(handler.execute, ctx, **kwargs)
        except CircuitBreakerError as e:
            logger.warning("task_circuit_open", task_type=task_type, retry_after=e.retry_after)
            return {
                "status": TaskStatus.ERROR.value,
                "status_message": "Circuit breaker open",
                "error": {"code": "CIRCUIT_OPEN", "message": str(e), "retry_after": e.retry_after},
            }
        except Exception as e:
            logger.exception("task_dispatch_failed", task_type=task_type, error=str(e))
            return {
                "status": TaskStatus.ERROR.value,
                "status_message": "Task execution failed",
                "error": {"code": "RUNTIME_ERROR", "message": str(e)},
            }


# Global dispatcher instance
dispatcher = TaskDispatcher()
