"""
Observability Helpers for Worker Tasks.
"""

import asyncio
import random
import time
from collections.abc import Callable
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any, TypeVar
from uuid import uuid4

import structlog

from jiraflow.worker.config import TaskConfig

logger = structlog.get_logger()
_T = TypeVar("_T")

# Context variables for trace propagation
# NOTE: Don't use a mutable object (like {}) as a ContextVar default.
# ContextVar defaults are effectively shared, which can lead to accidental cross-task mutation.
_trace_context: ContextVar[dict[str, Any] | None] = ContextVar("trace_context", default=None)


class TraceContext:
    """Distributed tracing context."""

    def __init__(
        self,
        trace_id: str | None = None,
        span_id: str | None = None,
        parent_span_id: str | None = None,
        correlation_id: str | None = None,
    ):
        self.trace_id = trace_id or self._generate_trace_id()
        self.span_id = span_id or self._generate_span_id()
        self.parent_span_id = parent_span_id
        self.correlation_id = correlation_id
        self.start_time = time.perf_counter()
        self.attributes: dict[str, Any] = {}
        self._spans: list[SpanContext] = []

    @staticmethod
    def _generate_trace_id() -> str:
        return uuid4().hex

    @staticmethod
    def _generate_span_id() -> str:
        return uuid4().hex[:16]

    @classmethod
    def get_current(cls) -> "TraceContext | None":
        ctx_dict = _trace_context.get()
        if not ctx_dict:
            return None
        return ctx_dict.get("trace")

    @classmethod
    @contextmanager
    def start_trace(cls, correlation_id: str | None = None, trace_id: str | None = None):
        if not TaskConfig.ENABLE_TRACING:
            yield cls(correlation_id=correlation_id)
            return

        if random.random() > TaskConfig.TRACE_SAMPLE_RATE:
            yield cls(correlation_id=correlation_id, trace_id=trace_id)
            return

        ctx = cls(trace_id=trace_id, correlation_id=correlation_id)
        token = _trace_context.set({"trace": ctx})

        logger.info("trace_started", trace_id=ctx.trace_id, correlation_id=ctx.correlation_id)

        try:
            yield ctx
        finally:
            duration_ms = (time.perf_counter() - ctx.start_time) * 1000
            logger.info(
                "trace_completed",
                trace_id=ctx.trace_id,
                duration_ms=round(duration_ms, 2),
                span_count=len(ctx._spans),
            )
            _trace_context.reset(token)

    def start_span(self, name: str) -> "SpanContext":
        span = SpanContext(
            name=name,
            trace_id=self.trace_id,
            parent_span_id=self.span_id,
            correlation_id=self.correlation_id,
        )
        self._spans.append(span)
        return span

    def set_attribute(self, key: str, value: Any) -> None:
        self.attributes[key] = value

    def get_context_dict(self) -> dict[str, Any]:
        """Get the current trace context as a dictionary."""
        return {
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "parent_span_id": self.parent_span_id,
            "correlation_id": self.correlation_id,
        }


class SpanContext:
    """Context for a single span within a trace."""

    def __init__(
        self,
        name: str,
        trace_id: str,
        parent_span_id: str | None = None,
        correlation_id: str | None = None,
    ):
        self.name = name
        self.trace_id = trace_id
        self.span_id = TraceContext._generate_span_id()
        self.parent_span_id = parent_span_id
        self.correlation_id = correlation_id
        self.start_time: float = 0.0
        self.end_time: float = 0.0
        self.attributes: dict[str, Any] = {}
        self.status: str = "ok"
        self.error: str | None = None

    def __enter__(self) -> "SpanContext":
        self.start_time = time.perf_counter()
        if TaskConfig.ENABLE_PERFORMANCE_LOGGING:
            logger.debug("span_started", span_name=self.name, trace_id=self.trace_id)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.end_time = time.perf_counter()
        duration_ms = (self.end_time - self.start_time) * 1000

        if exc_type:
            self.status = "error"
            self.error = str(exc_val)

        log_level = "info"
        if duration_ms > TaskConfig.SLOW_OPERATION_THRESHOLD_MS:
            log_level = "warning"

        log_fn = getattr(logger, log_level)
        log_fn(
            "span_completed",
            span_name=self.name,
            trace_id=self.trace_id,
            duration_ms=round(duration_ms, 2),
            status=self.status,
            error=self.error,
        )

    async def __aenter__(self) -> "SpanContext":
        return self.__enter__()

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        self.__exit__(exc_type, exc_val, exc_tb)

    def set_attribute(self, key: str, value: Any) -> None:
        self.attributes[key] = value


class TimerContext:
    """Async context manager for timing operations."""

    def __init__(self, name: str, labels: dict[str, str] | None = None):
        self.name = name
        self.labels = labels or {}
        self.start_time = 0.0

    async def __aenter__(self):
        self.start_time = time.perf_counter()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        duration_ms = (time.perf_counter() - self.start_time) * 1000
        MetricsCollector.histogram(self.name, duration_ms, labels=self.labels)


class MetricsCollector:
    """Collects and emits metrics."""

    @staticmethod
    def increment(name: str, value: int = 1, labels: dict[str, str] | None = None) -> None:
        metric_name = f"{TaskConfig.METRIC_PREFIX}_{name}"
        logger.info(
            "metric", metric_name=metric_name, metric_type="counter", value=value, **(labels or {})
        )

    @staticmethod
    def histogram(
        name: str, value: float, unit: str = "ms", labels: dict[str, str] | None = None
    ) -> None:
        metric_name = f"{TaskConfig.METRIC_PREFIX}_{name}"
        logger.info(
            "metric",
            metric_name=metric_name,
            metric_type="histogram",
            value=value,
            unit=unit,
            **(labels or {}),
        )

    @staticmethod
    def gauge(
        name: str, value: float, unit: str = "count", labels: dict[str, str] | None = None
    ) -> None:
        metric_name = f"{TaskConfig.METRIC_PREFIX}_{name}"
        logger.info(
            "metric",
            metric_name=metric_name,
            metric_type="gauge",
            value=value,
            unit=unit,
            **(labels or {}),
        )

    @staticmethod
    def timing(name: str, labels: dict[str, str] | None = None) -> TimerContext:
        return TimerContext(name, labels)


def _emit_task_metric(
    task_name: str, status: str, duration_ms: float | None = None, **labels: Any
) -> None:
    """Emit a task metric for observability."""
    base_labels = {"task": task_name, "status": status}
    base_labels.update(labels)

    MetricsCollector.increment("task_executions", labels=base_labels)

    if duration_ms is not None:
        MetricsCollector.histogram("task_duration", duration_ms, labels=base_labels)


async def retry_with_backoff(
    operation: Callable[[], Any],
    operation_name: str | None = None,
    max_attempts: int | None = None,
    base_delay: float | None = None,
    max_delay: float | None = None,
    retryable_exceptions: tuple[type[Exception], ...] | None = None,
) -> Any:
    """Retry an async operation with exponential backoff."""
    max_attempts = max_attempts or TaskConfig.RETRY_MAX_ATTEMPTS
    base_delay = base_delay or TaskConfig.RETRY_BASE_DELAY
    max_delay = max_delay or TaskConfig.RETRY_MAX_DELAY
    retryable_exceptions = retryable_exceptions or (Exception,)
    operation_name = operation_name or "unknown_operation"

    for attempt in range(1, max_attempts + 1):
        try:
            return await operation()
        except retryable_exceptions:
            if attempt == max_attempts:
                raise
            delay = min(
                base_delay * (TaskConfig.RETRY_EXPONENTIAL_BASE ** (attempt - 1)), max_delay
            )
            await asyncio.sleep(delay)
