"""
Metrics collection and export system.
"""

import asyncio
import time
from collections import defaultdict
from collections.abc import Callable
from datetime import datetime
from enum import Enum
from functools import wraps
from typing import Any, TypeVar

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()

T = TypeVar("T")


class MetricType(str, Enum):
    """Types of metrics."""

    COUNTER = "counter"  # Monotonically increasing
    GAUGE = "gauge"  # Can go up or down
    HISTOGRAM = "histogram"  # Distribution of values
    SUMMARY = "summary"  # Statistical summary


class MetricLabels(BaseModel):
    """Labels for a metric."""

    labels: dict[str, str] = Field(default_factory=dict)

    def key(self) -> str:
        """Generate a unique key from labels."""
        if not self.labels:
            return ""
        return ",".join(f"{k}={v}" for k, v in sorted(self.labels.items()))


class Metric(BaseModel):
    """Base metric model."""

    name: str
    type: MetricType
    description: str = ""
    labels: dict[str, str] = Field(default_factory=dict)
    value: float = 0.0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class Counter:
    """
    A counter metric that only increases.

    Usage:
        requests_total = Counter("requests_total", "Total requests")
        requests_total.inc()
        requests_total.inc(5)
    """

    def __init__(
        self,
        name: str,
        description: str = "",
        labels: list[str] | None = None,
    ):
        self.name = name
        self.description = description
        self.label_names = labels or []
        self._values: dict[str, float] = defaultdict(float)

    def _label_key(self, labels: dict[str, str]) -> str:
        """Generate key from label values."""
        if not labels:
            return ""
        return ",".join(f"{k}={labels.get(k, '')}" for k in self.label_names)

    def labels(self, **kwargs) -> "Counter":
        """Create labeled counter instance."""
        labeled = Counter(self.name, self.description, self.label_names)
        labeled._values = self._values
        labeled._current_labels = kwargs
        return labeled

    def inc(self, value: float = 1.0) -> None:
        """Increment the counter."""
        if value < 0:
            raise ValueError("Counter can only be incremented")

        labels = getattr(self, "_current_labels", {})
        key = self._label_key(labels)
        self._values[key] += value

    def get(self, labels: dict[str, str] | None = None) -> float:
        """Get current value."""
        key = self._label_key(labels or {})
        return self._values.get(key, 0.0)

    def collect(self) -> list[Metric]:
        """Collect all metric values."""
        metrics = []
        for key, value in self._values.items():
            label_dict = {}
            if key:
                for pair in key.split(","):
                    k, v = pair.split("=")
                    label_dict[k] = v

            metrics.append(
                Metric(
                    name=self.name,
                    type=MetricType.COUNTER,
                    description=self.description,
                    labels=label_dict,
                    value=value,
                )
            )
        return metrics


class Gauge:
    """
    A gauge metric that can go up or down.

    Usage:
        temperature = Gauge("temperature", "Current temperature")
        temperature.set(72.5)
        temperature.inc(2)
        temperature.dec(1)
    """

    def __init__(
        self,
        name: str,
        description: str = "",
        labels: list[str] | None = None,
    ):
        self.name = name
        self.description = description
        self.label_names = labels or []
        self._values: dict[str, float] = defaultdict(float)

    def _label_key(self, labels: dict[str, str]) -> str:
        """Generate key from label values."""
        if not labels:
            return ""
        return ",".join(f"{k}={labels.get(k, '')}" for k in self.label_names)

    def labels(self, **kwargs) -> "Gauge":
        """Create labeled gauge instance."""
        labeled = Gauge(self.name, self.description, self.label_names)
        labeled._values = self._values
        labeled._current_labels = kwargs
        return labeled

    def set(self, value: float) -> None:
        """Set the gauge value."""
        labels = getattr(self, "_current_labels", {})
        key = self._label_key(labels)
        self._values[key] = value

    def inc(self, value: float = 1.0) -> None:
        """Increment the gauge."""
        labels = getattr(self, "_current_labels", {})
        key = self._label_key(labels)
        self._values[key] += value

    def dec(self, value: float = 1.0) -> None:
        """Decrement the gauge."""
        labels = getattr(self, "_current_labels", {})
        key = self._label_key(labels)
        self._values[key] -= value

    def get(self, labels: dict[str, str] | None = None) -> float:
        """Get current value."""
        key = self._label_key(labels or {})
        return self._values.get(key, 0.0)

    def collect(self) -> list[Metric]:
        """Collect all metric values."""
        metrics = []
        for key, value in self._values.items():
            label_dict = {}
            if key:
                for pair in key.split(","):
                    k, v = pair.split("=")
                    label_dict[k] = v

            metrics.append(
                Metric(
                    name=self.name,
                    type=MetricType.GAUGE,
                    description=self.description,
                    labels=label_dict,
                    value=value,
                )
            )
        return metrics


class Histogram:
    """
    A histogram metric for tracking distributions.

    Usage:
        request_duration = Histogram(
            "request_duration_seconds",
            "Request duration in seconds",
            buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 5.0]
        )
        request_duration.observe(0.234)
    """

    DEFAULT_BUCKETS = (
        0.005,
        0.01,
        0.025,
        0.05,
        0.075,
        0.1,
        0.25,
        0.5,
        0.75,
        1.0,
        2.5,
        5.0,
        7.5,
        10.0,
    )

    def __init__(
        self,
        name: str,
        description: str = "",
        buckets: tuple[float, ...] | None = None,
        labels: list[str] | None = None,
    ):
        self.name = name
        self.description = description
        self.buckets = buckets or self.DEFAULT_BUCKETS
        self.label_names = labels or []

        self._bucket_counts: dict[str, dict[float, int]] = defaultdict(
            lambda: dict.fromkeys(self.buckets, 0)
        )
        self._sums: dict[str, float] = defaultdict(float)
        self._counts: dict[str, int] = defaultdict(int)

    def _label_key(self, labels: dict[str, str]) -> str:
        """Generate key from label values."""
        if not labels:
            return ""
        return ",".join(f"{k}={labels.get(k, '')}" for k in self.label_names)

    def labels(self, **kwargs) -> "Histogram":
        """Create labeled histogram instance."""
        labeled = Histogram(self.name, self.description, self.buckets, self.label_names)
        labeled._bucket_counts = self._bucket_counts
        labeled._sums = self._sums
        labeled._counts = self._counts
        labeled._current_labels = kwargs
        return labeled

    def observe(self, value: float) -> None:
        """Record a value."""
        labels = getattr(self, "_current_labels", {})
        key = self._label_key(labels)

        self._sums[key] += value
        self._counts[key] += 1

        for bucket in self.buckets:
            if value <= bucket:
                self._bucket_counts[key][bucket] += 1

    def time(self):
        """Context manager for timing operations."""

        class Timer:
            def __init__(self, histogram, labels):
                self.histogram = histogram
                self.labels = labels
                self.start = None

            def __enter__(self):
                self.start = time.time()
                return self

            def __exit__(self, *args):
                duration = time.time() - self.start
                self.histogram.observe(duration)

        return Timer(self, getattr(self, "_current_labels", {}))

    def collect(self) -> list[Metric]:
        """Collect all metric values."""
        metrics = []

        for key in set(self._counts.keys()) | set(self._sums.keys()):
            label_dict = {}
            if key:
                for pair in key.split(","):
                    k, v = pair.split("=")
                    label_dict[k] = v

            # Bucket metrics
            for bucket, count in sorted(self._bucket_counts[key].items()):
                metrics.append(
                    Metric(
                        name=f"{self.name}_bucket",
                        type=MetricType.HISTOGRAM,
                        description=self.description,
                        labels={**label_dict, "le": str(bucket)},
                        value=count,
                    )
                )

            # +Inf bucket
            metrics.append(
                Metric(
                    name=f"{self.name}_bucket",
                    type=MetricType.HISTOGRAM,
                    description=self.description,
                    labels={**label_dict, "le": "+Inf"},
                    value=self._counts[key],
                )
            )

            # Sum and count
            metrics.append(
                Metric(
                    name=f"{self.name}_sum",
                    type=MetricType.HISTOGRAM,
                    description=self.description,
                    labels=label_dict,
                    value=self._sums[key],
                )
            )
            metrics.append(
                Metric(
                    name=f"{self.name}_count",
                    type=MetricType.HISTOGRAM,
                    description=self.description,
                    labels=label_dict,
                    value=self._counts[key],
                )
            )

        return metrics


class MetricsRegistry:
    """
    Central registry for all metrics.

    Features:
    - Metric registration
    - Collection and export
    - Multiple export formats (Prometheus, JSON, StatsD)
    """

    def __init__(self, prefix: str = "jiraflow"):
        self.prefix = prefix
        self._metrics: dict[str, Counter | Gauge | Histogram] = {}

    def counter(
        self,
        name: str,
        description: str = "",
        labels: list[str] | None = None,
    ) -> Counter:
        """Create and register a counter."""
        full_name = f"{self.prefix}_{name}"
        if full_name not in self._metrics:
            self._metrics[full_name] = Counter(full_name, description, labels)
        return self._metrics[full_name]

    def gauge(
        self,
        name: str,
        description: str = "",
        labels: list[str] | None = None,
    ) -> Gauge:
        """Create and register a gauge."""
        full_name = f"{self.prefix}_{name}"
        if full_name not in self._metrics:
            self._metrics[full_name] = Gauge(full_name, description, labels)
        return self._metrics[full_name]

    def histogram(
        self,
        name: str,
        description: str = "",
        buckets: tuple[float, ...] | None = None,
        labels: list[str] | None = None,
    ) -> Histogram:
        """Create and register a histogram."""
        full_name = f"{self.prefix}_{name}"
        if full_name not in self._metrics:
            self._metrics[full_name] = Histogram(full_name, description, buckets, labels)
        return self._metrics[full_name]

    def collect(self) -> list[Metric]:
        """Collect all metrics."""
        all_metrics = []
        for metric in self._metrics.values():
            all_metrics.extend(metric.collect())
        return all_metrics

    def get(self, name: str) -> Counter | Gauge | Histogram | None:
        """Get a metric by name."""
        full_name = f"{self.prefix}_{name}"
        return self._metrics.get(full_name)


class MetricsExporter:
    """
    Export metrics in various formats.
    """

    def __init__(self, registry: MetricsRegistry):
        self.registry = registry

    def to_prometheus(self) -> str:
        """Export in Prometheus text format."""
        lines = []
        metrics = self.registry.collect()

        # Group by name
        by_name: dict[str, list[Metric]] = defaultdict(list)
        for metric in metrics:
            by_name[metric.name].append(metric)

        for name, group in sorted(by_name.items()):
            first = group[0]

            # HELP line
            if first.description:
                lines.append(f"# HELP {name} {first.description}")

            # TYPE line
            type_map = {
                MetricType.COUNTER: "counter",
                MetricType.GAUGE: "gauge",
                MetricType.HISTOGRAM: "histogram",
                MetricType.SUMMARY: "summary",
            }
            lines.append(f"# TYPE {name} {type_map[first.type]}")

            # Metric lines
            for metric in group:
                if metric.labels:
                    labels_str = ",".join(f'{k}="{v}"' for k, v in metric.labels.items())
                    lines.append(f"{name}{{{labels_str}}} {metric.value}")
                else:
                    lines.append(f"{name} {metric.value}")

        return "\n".join(lines)

    def to_json(self) -> list[dict[str, Any]]:
        """Export as JSON-serializable list."""
        metrics = self.registry.collect()
        return [m.model_dump() for m in metrics]

    def to_statsd(self) -> list[str]:
        """Export in StatsD format."""
        lines = []
        metrics = self.registry.collect()

        for metric in metrics:
            name = metric.name
            if metric.labels:
                tags = ",".join(f"{k}:{v}" for k, v in metric.labels.items())
                name = f"{name}|#{tags}"

            type_char = {
                MetricType.COUNTER: "c",
                MetricType.GAUGE: "g",
                MetricType.HISTOGRAM: "h",
                MetricType.SUMMARY: "ms",
            }[metric.type]

            lines.append(f"{name}:{metric.value}|{type_char}")

        return lines


def timed(
    metric: Histogram | None = None,
    registry: MetricsRegistry | None = None,
    name: str | None = None,
):
    """Decorator to time function execution."""

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        nonlocal metric

        if metric is None and registry is not None:
            metric_name = name or f"{func.__name__}_duration_seconds"
            metric = registry.histogram(metric_name, f"Duration of {func.__name__}")

        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> T:
            start = time.time()
            try:
                return await func(*args, **kwargs)
            finally:
                if metric:
                    metric.observe(time.time() - start)

        @wraps(func)
        def sync_wrapper(*args, **kwargs) -> T:
            start = time.time()
            try:
                return func(*args, **kwargs)
            finally:
                if metric:
                    metric.observe(time.time() - start)

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator


def counted(
    metric: Counter | None = None,
    registry: MetricsRegistry | None = None,
    name: str | None = None,
):
    """Decorator to count function calls."""

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        nonlocal metric

        if metric is None and registry is not None:
            metric_name = name or f"{func.__name__}_total"
            metric = registry.counter(metric_name, f"Total calls to {func.__name__}")

        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> T:
            if metric:
                metric.inc()
            return await func(*args, **kwargs)

        @wraps(func)
        def sync_wrapper(*args, **kwargs) -> T:
            if metric:
                metric.inc()
            return func(*args, **kwargs)

        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator


# Global metrics registry
metrics_registry = MetricsRegistry()

# Pre-defined metrics
http_requests_total = metrics_registry.counter(
    "http_requests_total",
    "Total HTTP requests",
    labels=["method", "path", "status"],
)

http_request_duration = metrics_registry.histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    labels=["method", "path"],
)

active_connections = metrics_registry.gauge(
    "active_connections",
    "Number of active connections",
)

task_queue_size = metrics_registry.gauge(
    "task_queue_size",
    "Number of tasks in queue",
    labels=["queue_name"],
)
