"""
Distributed tracing and application performance monitoring.
"""

import asyncio
import time
from collections.abc import Callable
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import UTC, datetime
from enum import Enum
from functools import wraps
from typing import Any, TypeVar
from uuid import uuid4

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()

T = TypeVar("T")

# Context variable for current trace
_current_trace: ContextVar["Trace | None"] = ContextVar("current_trace", default=None)
_current_span: ContextVar["Span | None"] = ContextVar("current_span", default=None)


class SpanKind(str, Enum):
    """Type of span in the trace."""

    INTERNAL = "internal"
    SERVER = "server"
    CLIENT = "client"
    PRODUCER = "producer"
    CONSUMER = "consumer"


class SpanStatus(str, Enum):
    """Status of a span."""

    UNSET = "unset"
    OK = "ok"
    ERROR = "error"


class SpanEvent(BaseModel):
    """An event within a span."""

    name: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    attributes: dict[str, Any] = Field(default_factory=dict)


class Span(BaseModel):
    """
    A single span in a distributed trace.

    Represents a unit of work with timing and metadata.
    """

    trace_id: str
    span_id: str = Field(default_factory=lambda: uuid4().hex[:16])
    parent_span_id: str | None = None
    name: str
    kind: SpanKind = SpanKind.INTERNAL
    status: SpanStatus = SpanStatus.UNSET

    # Timing
    start_time: datetime = Field(default_factory=datetime.utcnow)
    end_time: datetime | None = None
    duration_ms: float | None = None

    # Context
    service_name: str = "jiraflow"
    operation: str = ""
    resource: str = ""

    # Attributes
    attributes: dict[str, Any] = Field(default_factory=dict)
    events: list[SpanEvent] = Field(default_factory=list)

    # Error info
    error: bool = False
    error_message: str | None = None
    error_type: str | None = None
    stack_trace: str | None = None

    def set_attribute(self, key: str, value: Any) -> None:
        """Set a span attribute."""
        self.attributes[key] = value

    def add_event(self, name: str, attributes: dict[str, Any] | None = None) -> None:
        """Add an event to the span."""
        self.events.append(
            SpanEvent(
                name=name,
                attributes=attributes or {},
            )
        )

    def set_status(self, status: SpanStatus, message: str | None = None) -> None:
        """Set span status."""
        self.status = status
        if status == SpanStatus.ERROR and message:
            self.error = True
            self.error_message = message

    def end(self) -> None:
        """End the span and calculate duration."""
        self.end_time = datetime.now(UTC)
        self.duration_ms = (self.end_time - self.start_time).total_seconds() * 1000


class Trace(BaseModel):
    """
    A distributed trace containing multiple spans.

    Tracks a request across services and operations.
    """

    trace_id: str = Field(default_factory=lambda: uuid4().hex)
    spans: list[Span] = Field(default_factory=list)
    root_span_id: str | None = None

    # Trace context
    baggage: dict[str, str] = Field(default_factory=dict)

    # Timing
    start_time: datetime = Field(default_factory=datetime.utcnow)
    end_time: datetime | None = None
    duration_ms: float | None = None

    def add_span(self, span: Span) -> None:
        """Add a span to the trace."""
        self.spans.append(span)
        if not self.root_span_id and not span.parent_span_id:
            self.root_span_id = span.span_id

    def end(self) -> None:
        """End the trace."""
        self.end_time = datetime.now(UTC)
        self.duration_ms = (self.end_time - self.start_time).total_seconds() * 1000


class MetricType(str, Enum):
    """Type of metric."""

    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    SUMMARY = "summary"


class Metric(BaseModel):
    """A performance metric."""

    name: str
    type: MetricType
    value: float
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    labels: dict[str, str] = Field(default_factory=dict)
    unit: str | None = None


class PerformanceMonitor:
    """
    Application performance monitoring.

    Features:
    - Distributed tracing
    - Metric collection
    - Performance profiling
    - Error tracking
    - SLA monitoring
    """

    def __init__(self):
        self._traces: dict[str, Trace] = {}
        self._metrics: list[Metric] = []
        self._metric_aggregates: dict[str, list[float]] = {}
        self._exporters: list[Callable[[Trace], Any]] = []

    def start_trace(
        self,
        name: str,
        kind: SpanKind = SpanKind.SERVER,
        attributes: dict[str, Any] | None = None,
    ) -> Trace:
        """Start a new trace."""
        trace = Trace()
        self._traces[trace.trace_id] = trace
        _current_trace.set(trace)

        # Create root span
        root_span = Span(
            trace_id=trace.trace_id,
            name=name,
            kind=kind,
            attributes=attributes or {},
        )
        trace.add_span(root_span)
        _current_span.set(root_span)

        logger.debug(
            "trace_started",
            trace_id=trace.trace_id,
            span_name=name,
        )

        return trace

    def start_span(
        self,
        name: str,
        kind: SpanKind = SpanKind.INTERNAL,
        attributes: dict[str, Any] | None = None,
    ) -> Span:
        """Start a new span within the current trace."""
        trace = _current_trace.get()
        parent_span = _current_span.get()

        if not trace:
            trace = self.start_trace(name, kind, attributes)
            return trace.spans[0]

        span = Span(
            trace_id=trace.trace_id,
            parent_span_id=parent_span.span_id if parent_span else None,
            name=name,
            kind=kind,
            attributes=attributes or {},
        )
        trace.add_span(span)
        _current_span.set(span)

        return span

    def end_span(self, span: Span, status: SpanStatus = SpanStatus.OK) -> None:
        """End a span."""
        span.set_status(status)
        span.end()

        # Restore parent span
        trace = _current_trace.get()
        if trace and span.parent_span_id:
            parent = next(
                (s for s in trace.spans if s.span_id == span.parent_span_id),
                None,
            )
            _current_span.set(parent)

        logger.debug(
            "span_ended",
            trace_id=span.trace_id,
            span_id=span.span_id,
            duration_ms=span.duration_ms,
        )

    def end_trace(self, trace: Trace) -> None:
        """End a trace and export."""
        trace.end()
        _current_trace.set(None)
        _current_span.set(None)

        # Export trace
        for exporter in self._exporters:
            try:
                exporter(trace)
            except Exception as e:
                logger.error("trace_export_error", error=str(e))

        logger.info(
            "trace_completed",
            trace_id=trace.trace_id,
            duration_ms=trace.duration_ms,
            span_count=len(trace.spans),
        )

    def record_metric(
        self,
        name: str,
        value: float,
        metric_type: MetricType = MetricType.GAUGE,
        labels: dict[str, str] | None = None,
        unit: str | None = None,
    ) -> None:
        """Record a metric value."""
        metric = Metric(
            name=name,
            type=metric_type,
            value=value,
            labels=labels or {},
            unit=unit,
        )
        self._metrics.append(metric)

        # Aggregate for histograms/summaries
        key = f"{name}:{','.join(f'{k}={v}' for k, v in (labels or {}).items())}"
        if key not in self._metric_aggregates:
            self._metric_aggregates[key] = []
        self._metric_aggregates[key].append(value)

    def increment_counter(
        self,
        name: str,
        value: float = 1,
        labels: dict[str, str] | None = None,
    ) -> None:
        """Increment a counter metric."""
        self.record_metric(name, value, MetricType.COUNTER, labels)

    def record_histogram(
        self,
        name: str,
        value: float,
        labels: dict[str, str] | None = None,
        unit: str | None = None,
    ) -> None:
        """Record a histogram value."""
        self.record_metric(name, value, MetricType.HISTOGRAM, labels, unit)

    def get_current_trace(self) -> Trace | None:
        """Get the current trace."""
        return _current_trace.get()

    def get_current_span(self) -> Span | None:
        """Get the current span."""
        return _current_span.get()

    def add_exporter(self, exporter: Callable[[Trace], Any]) -> None:
        """Add a trace exporter."""
        self._exporters.append(exporter)

    @contextmanager
    def trace_context(
        self,
        name: str,
        kind: SpanKind = SpanKind.INTERNAL,
        **attributes,
    ):
        """Context manager for tracing a block of code."""
        span = self.start_span(name, kind, attributes)
        try:
            yield span
            self.end_span(span, SpanStatus.OK)
        except Exception as e:
            span.error = True
            span.error_message = str(e)
            span.error_type = type(e).__name__
            self.end_span(span, SpanStatus.ERROR)
            raise

    def get_metric_stats(self, name: str) -> dict[str, float]:
        """Get statistics for a metric."""
        key = name
        values = self._metric_aggregates.get(key, [])

        if not values:
            return {}

        sorted_values = sorted(values)
        count = len(values)

        return {
            "count": count,
            "sum": sum(values),
            "min": min(values),
            "max": max(values),
            "avg": sum(values) / count,
            "p50": sorted_values[int(count * 0.5)] if count > 0 else 0,
            "p90": sorted_values[int(count * 0.9)] if count > 0 else 0,
            "p99": sorted_values[int(count * 0.99)] if count > 0 else 0,
        }


def trace(
    name: str | None = None,
    kind: SpanKind = SpanKind.INTERNAL,
    record_args: bool = False,
    record_result: bool = False,
):
    """
    Decorator to trace a function.

    Usage:
        @trace("process_ticket")
        async def process_ticket(ticket_id: str):
            ...
    """

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        span_name = name or func.__name__

        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> T:
            attributes = {}
            if record_args:
                attributes["args"] = str(args)[:200]
                attributes["kwargs"] = str(kwargs)[:200]

            with apm.trace_context(span_name, kind, **attributes) as span:
                result = await func(*args, **kwargs)

                if record_result:
                    span.set_attribute("result", str(result)[:200])

                return result

        @wraps(func)
        def sync_wrapper(*args, **kwargs) -> T:
            attributes = {}
            if record_args:
                attributes["args"] = str(args)[:200]
                attributes["kwargs"] = str(kwargs)[:200]

            with apm.trace_context(span_name, kind, **attributes) as span:
                result = func(*args, **kwargs)

                if record_result:
                    span.set_attribute("result", str(result)[:200])

                return result

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator


def timed(metric_name: str, labels: dict[str, str] | None = None):
    """
    Decorator to time function execution.

    Usage:
        @timed("ticket_processing_time")
        async def process_ticket(ticket_id: str):
            ...
    """

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> T:
            start = time.perf_counter()
            try:
                return await func(*args, **kwargs)
            finally:
                duration = (time.perf_counter() - start) * 1000
                apm.record_histogram(metric_name, duration, labels, unit="ms")

        @wraps(func)
        def sync_wrapper(*args, **kwargs) -> T:
            start = time.perf_counter()
            try:
                return func(*args, **kwargs)
            finally:
                duration = (time.perf_counter() - start) * 1000
                apm.record_histogram(metric_name, duration, labels, unit="ms")

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator


# Global APM instance
apm = PerformanceMonitor()
