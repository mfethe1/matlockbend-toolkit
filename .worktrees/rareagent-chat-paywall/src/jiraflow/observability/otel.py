"""
OpenTelemetry integration with W3C trace context propagation.

Provides distributed tracing across services with:
- Automatic span creation
- Context propagation (W3C traceparent/tracestate)
- Exporter configuration (Jaeger, OTLP, Console)
- Integration with FastAPI middleware
"""

import os
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any

import structlog

logger = structlog.get_logger()

# Context variable for current span
_current_span: ContextVar["OTelSpan | None"] = ContextVar("current_span", default=None)


@dataclass
class TraceContext:
    """W3C Trace Context (traceparent + tracestate)."""

    trace_id: str
    span_id: str
    trace_flags: int = 1  # 1 = sampled
    trace_state: str = ""

    @classmethod
    def from_traceparent(cls, traceparent: str) -> "TraceContext | None":
        """
        Parse W3C traceparent header.

        Format: {version}-{trace_id}-{span_id}-{trace_flags}
        Example: 00-0af7651916cd43dd8448eb211c80319c-b7ad6b7169203331-01
        """
        try:
            parts = traceparent.split("-")
            if len(parts) != 4:
                return None

            version, trace_id, span_id, trace_flags = parts

            if version != "00":
                return None

            return cls(
                trace_id=trace_id,
                span_id=span_id,
                trace_flags=int(trace_flags, 16),
            )
        except Exception:
            return None

    def to_traceparent(self) -> str:
        """Generate W3C traceparent header value."""
        return f"00-{self.trace_id}-{self.span_id}-{self.trace_flags:02x}"

    @property
    def is_sampled(self) -> bool:
        """Check if trace is sampled."""
        return bool(self.trace_flags & 0x01)


class OTelSpan:
    """
    OpenTelemetry-compatible span.

    Wraps the official OTel SDK when available, falls back to
    lightweight implementation for development.
    """

    def __init__(
        self,
        name: str,
        trace_context: TraceContext | None = None,
        attributes: dict[str, Any] | None = None,
        parent: "OTelSpan | None" = None,
    ):
        self.name = name
        self.attributes = attributes or {}
        self.parent = parent
        self.events: list[dict[str, Any]] = []
        self._ended = False

        # Generate or inherit trace context
        if trace_context:
            self.trace_context = trace_context
        elif parent:
            self.trace_context = TraceContext(
                trace_id=parent.trace_context.trace_id,
                span_id=self._generate_span_id(),
                trace_flags=parent.trace_context.trace_flags,
            )
        else:
            self.trace_context = TraceContext(
                trace_id=self._generate_trace_id(),
                span_id=self._generate_span_id(),
            )

        # Timing
        import time

        self.start_time = time.time_ns()
        self.end_time: int | None = None

        # Try to use real OTel SDK
        self._otel_span = self._create_otel_span()

    def _generate_trace_id(self) -> str:
        """Generate random trace ID (32 hex chars)."""
        import secrets

        return secrets.token_hex(16)

    def _generate_span_id(self) -> str:
        """Generate random span ID (16 hex chars)."""
        import secrets

        return secrets.token_hex(8)

    def _create_otel_span(self) -> Any:
        """Try to create real OTel span if SDK available."""
        try:
            from opentelemetry import trace
            from opentelemetry.trace import SpanKind

            tracer = trace.get_tracer(__name__)
            return tracer.start_span(
                self.name,
                attributes=self.attributes,
            )
        except ImportError:
            return None

    def set_attribute(self, key: str, value: Any) -> None:
        """Set span attribute."""
        self.attributes[key] = value
        if self._otel_span:
            self._otel_span.set_attribute(key, value)

    def set_status(self, status: str, description: str = "") -> None:
        """Set span status (ok, error)."""
        self.attributes["status"] = status
        self.attributes["status_description"] = description

        if self._otel_span:
            try:
                from opentelemetry.trace import StatusCode

                code = StatusCode.OK if status == "ok" else StatusCode.ERROR
                self._otel_span.set_status(code, description)
            except ImportError:
                pass

    def add_event(self, name: str, attributes: dict[str, Any] | None = None) -> None:
        """Add span event."""
        import time

        event = {
            "name": name,
            "timestamp": time.time_ns(),
            "attributes": attributes or {},
        }
        self.events.append(event)

        if self._otel_span:
            self._otel_span.add_event(name, attributes)

    def record_exception(self, exception: Exception) -> None:
        """Record exception on span."""
        self.set_status("error", str(exception))
        self.add_event(
            "exception",
            {
                "exception.type": type(exception).__name__,
                "exception.message": str(exception),
            },
        )

        if self._otel_span:
            self._otel_span.record_exception(exception)

    def end(self) -> None:
        """End the span."""
        if self._ended:
            return

        import time

        self.end_time = time.time_ns()
        self._ended = True

        if self._otel_span:
            self._otel_span.end()

        # Log span for development
        duration_ms = (self.end_time - self.start_time) / 1_000_000
        logger.debug(
            "span_ended",
            span_name=self.name,
            trace_id=self.trace_context.trace_id,
            span_id=self.trace_context.span_id,
            duration_ms=round(duration_ms, 2),
            attributes=self.attributes,
        )

    @property
    def duration_ns(self) -> int:
        """Get span duration in nanoseconds."""
        if self.end_time:
            return self.end_time - self.start_time
        import time

        return time.time_ns() - self.start_time


class OTelTracer:
    """
    OpenTelemetry tracer with automatic context propagation.

    Usage:
        tracer = OTelTracer("jiraflow")

        with tracer.start_span("process_ticket") as span:
            span.set_attribute("ticket_id", "PROJ-123")
            # ... do work ...

        # Or use decorator
        @tracer.trace("analyze_ticket")
        async def analyze(ticket_id: str):
            ...
    """

    def __init__(self, service_name: str = "jiraflow"):
        self.service_name = service_name
        self._configure_exporter()

    def _configure_exporter(self) -> None:
        """Configure OTel exporter based on environment."""
        try:
            from opentelemetry import trace
            from opentelemetry.sdk.resources import Resource
            from opentelemetry.sdk.trace import TracerProvider

            resource = Resource.create({"service.name": self.service_name})
            provider = TracerProvider(resource=resource)

            # Configure exporter based on env
            exporter_type = os.getenv("OTEL_EXPORTER", "console")

            if exporter_type == "otlp":
                from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
                from opentelemetry.sdk.trace.export import BatchSpanProcessor

                endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "localhost:4317")
                exporter = OTLPSpanExporter(endpoint=endpoint)
                provider.add_span_processor(BatchSpanProcessor(exporter))

            elif exporter_type == "jaeger":
                from opentelemetry.exporter.jaeger.thrift import JaegerExporter
                from opentelemetry.sdk.trace.export import BatchSpanProcessor

                exporter = JaegerExporter(
                    agent_host_name=os.getenv("JAEGER_AGENT_HOST", "localhost"),
                    agent_port=int(os.getenv("JAEGER_AGENT_PORT", "6831")),
                )
                provider.add_span_processor(BatchSpanProcessor(exporter))

            else:  # console
                from opentelemetry.sdk.trace.export import ConsoleSpanExporter, SimpleSpanProcessor

                provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))

            trace.set_tracer_provider(provider)
            logger.info("otel_configured", exporter=exporter_type)

        except ImportError:
            logger.debug("otel_sdk_not_available", message="Using lightweight tracing")

    @contextmanager
    def start_span(
        self,
        name: str,
        attributes: dict[str, Any] | None = None,
        trace_context: TraceContext | None = None,
    ) -> Iterator[OTelSpan]:
        """
        Start a new span.

        Args:
            name: Span name
            attributes: Initial attributes
            trace_context: Incoming trace context (for propagation)

        Yields:
            The active span
        """
        parent = _current_span.get()

        span = OTelSpan(
            name=name,
            trace_context=trace_context,
            attributes=attributes,
            parent=parent,
        )

        token = _current_span.set(span)

        try:
            yield span
        except Exception as e:
            span.record_exception(e)
            raise
        finally:
            span.end()
            _current_span.reset(token)

    def trace(
        self,
        name: str | None = None,
        attributes: dict[str, Any] | None = None,
    ) -> Callable:
        """
        Decorator for automatic span creation.

        Usage:
            @tracer.trace("my_operation")
            def my_function():
                ...
        """

        def decorator(func: Callable) -> Callable:
            span_name = name or func.__name__

            if asyncio.iscoroutinefunction(func):
                import functools

                @functools.wraps(func)
                async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
                    with self.start_span(span_name, attributes):
                        return await func(*args, **kwargs)

                return async_wrapper
            else:
                import functools

                @functools.wraps(func)
                def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
                    with self.start_span(span_name, attributes):
                        return func(*args, **kwargs)

                return sync_wrapper

        return decorator

    def get_current_span(self) -> OTelSpan | None:
        """Get the current active span."""
        return _current_span.get()

    def inject_context(self, headers: dict[str, str]) -> dict[str, str]:
        """
        Inject trace context into outgoing headers.

        For HTTP client calls to propagate context.
        """
        span = self.get_current_span()
        if span:
            headers["traceparent"] = span.trace_context.to_traceparent()
            if span.trace_context.trace_state:
                headers["tracestate"] = span.trace_context.trace_state
        return headers

    def extract_context(self, headers: dict[str, str]) -> TraceContext | None:
        """
        Extract trace context from incoming headers.

        For HTTP server to continue trace.
        """
        traceparent = headers.get("traceparent")
        if traceparent:
            ctx = TraceContext.from_traceparent(traceparent)
            if ctx:
                ctx.trace_state = headers.get("tracestate", "")
            return ctx
        return None


# Need asyncio import for the decorator
import asyncio


def create_fastapi_middleware(tracer: OTelTracer) -> Callable:
    """
    Create FastAPI middleware for automatic tracing.

    Usage:
        from fastapi import FastAPI
        from jiraflow.observability.otel import OTelTracer, create_fastapi_middleware

        app = FastAPI()
        tracer = OTelTracer("jiraflow-api")
        app.middleware("http")(create_fastapi_middleware(tracer))
    """

    async def middleware(request: Any, call_next: Callable) -> Any:
        # Extract incoming context
        headers = dict(request.headers)
        trace_context = tracer.extract_context(headers)

        # Create span for request
        span_name = f"{request.method} {request.url.path}"

        with tracer.start_span(span_name, trace_context=trace_context) as span:
            span.set_attribute("http.method", request.method)
            span.set_attribute("http.url", str(request.url))
            span.set_attribute("http.route", request.url.path)

            try:
                response = await call_next(request)

                span.set_attribute("http.status_code", response.status_code)

                if response.status_code >= 400:
                    span.set_status("error", f"HTTP {response.status_code}")
                else:
                    span.set_status("ok")

                # Add trace ID to response headers
                response.headers["x-trace-id"] = span.trace_context.trace_id

                return response

            except Exception as e:
                span.record_exception(e)
                raise

    return middleware


# Global tracer instance
_tracer: OTelTracer | None = None


def get_tracer(service_name: str = "jiraflow") -> OTelTracer:
    """Get or create global tracer instance."""
    global _tracer
    if _tracer is None:
        _tracer = OTelTracer(service_name)
    return _tracer
