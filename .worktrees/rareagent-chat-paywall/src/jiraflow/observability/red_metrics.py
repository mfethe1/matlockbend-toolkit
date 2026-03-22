"""
RED Method Metrics (Rate, Errors, Duration).

Implements the RED method for microservices monitoring:
- Rate: Request throughput (requests/second)
- Errors: Error rate (errors/second, error percentage)
- Duration: Latency distribution (p50, p95, p99)

Compatible with Prometheus metrics format.
"""

import time
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from typing import Any

import structlog

logger = structlog.get_logger()


class MetricType(str, Enum):
    """Prometheus metric types."""

    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"
    SUMMARY = "summary"


@dataclass
class MetricLabels:
    """Standard labels for RED metrics."""

    service: str = "jiraflow"
    endpoint: str = ""
    method: str = ""
    status_code: int = 0
    error_type: str = ""

    def to_dict(self) -> dict[str, str]:
        """Convert to label dict."""
        labels = {"service": self.service}
        if self.endpoint:
            labels["endpoint"] = self.endpoint
        if self.method:
            labels["method"] = self.method
        if self.status_code:
            labels["status_code"] = str(self.status_code)
        if self.error_type:
            labels["error_type"] = self.error_type
        return labels


@dataclass
class HistogramBucket:
    """Histogram bucket with upper bound and count."""

    le: float  # Less than or equal
    count: int = 0


class Counter:
    """
    Prometheus-style counter metric.

    Only increases, never decreases. Reset on restart.
    """

    def __init__(self, name: str, help_text: str, labels: list[str] | None = None):
        self.name = name
        self.help_text = help_text
        self.label_names = labels or []
        self._values: dict[tuple, float] = defaultdict(float)

    def inc(self, value: float = 1, labels: dict[str, str] | None = None) -> None:
        """Increment counter."""
        key = self._make_key(labels or {})
        self._values[key] += value

    def get(self, labels: dict[str, str] | None = None) -> float:
        """Get current value."""
        key = self._make_key(labels or {})
        return self._values[key]

    def _make_key(self, labels: dict[str, str]) -> tuple:
        """Create hashable key from labels."""
        return tuple(sorted(labels.items()))

    def collect(self) -> list[dict[str, Any]]:
        """Collect all metric values."""
        metrics = []
        for key, value in self._values.items():
            labels = dict(key)
            metrics.append(
                {
                    "name": self.name,
                    "type": MetricType.COUNTER.value,
                    "value": value,
                    "labels": labels,
                }
            )
        return metrics


class Histogram:
    """
    Prometheus-style histogram metric.

    Tracks value distributions in configurable buckets.
    """

    # Default buckets for latency (seconds)
    DEFAULT_BUCKETS = [0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0]

    def __init__(
        self,
        name: str,
        help_text: str,
        labels: list[str] | None = None,
        buckets: list[float] | None = None,
    ):
        self.name = name
        self.help_text = help_text
        self.label_names = labels or []
        self.buckets = sorted(buckets or self.DEFAULT_BUCKETS)

        # Per-label-set data
        self._bucket_counts: dict[tuple, list[int]] = defaultdict(
            lambda: [0] * (len(self.buckets) + 1)  # +1 for +Inf
        )
        self._sums: dict[tuple, float] = defaultdict(float)
        self._counts: dict[tuple, int] = defaultdict(int)

    def observe(self, value: float, labels: dict[str, str] | None = None) -> None:
        """Record an observation."""
        key = self._make_key(labels or {})

        # Increment appropriate buckets
        bucket_counts = self._bucket_counts[key]
        for i, bound in enumerate(self.buckets):
            if value <= bound:
                bucket_counts[i] += 1
        # Always increment +Inf bucket
        bucket_counts[-1] += 1

        self._sums[key] += value
        self._counts[key] += 1

    def _make_key(self, labels: dict[str, str]) -> tuple:
        return tuple(sorted(labels.items()))

    def get_percentile(self, percentile: float, labels: dict[str, str] | None = None) -> float:
        """Estimate percentile from histogram buckets."""
        key = self._make_key(labels or {})
        counts = self._bucket_counts[key]
        total = self._counts[key]

        if total == 0:
            return 0.0

        target = total * (percentile / 100.0)
        cumulative = 0

        for i, count in enumerate(counts[:-1]):  # Exclude +Inf
            cumulative += count
            if cumulative >= target:
                if i == 0:
                    return self.buckets[0]
                # Linear interpolation
                prev_cumulative = cumulative - count
                prev_bound = 0 if i == 0 else self.buckets[i - 1]
                curr_bound = self.buckets[i]
                fraction = (target - prev_cumulative) / count if count > 0 else 0
                return prev_bound + fraction * (curr_bound - prev_bound)

        return self.buckets[-1] if self.buckets else 0.0

    def collect(self) -> list[dict[str, Any]]:
        """Collect all metric values."""
        metrics = []

        for key in self._counts.keys():
            labels = dict(key)
            counts = self._bucket_counts[key]

            # Bucket metrics
            cumulative = 0
            for i, bound in enumerate(self.buckets):
                cumulative += counts[i]
                metrics.append(
                    {
                        "name": f"{self.name}_bucket",
                        "type": MetricType.HISTOGRAM.value,
                        "value": cumulative,
                        "labels": {**labels, "le": str(bound)},
                    }
                )
            # +Inf bucket
            cumulative += counts[-1]
            metrics.append(
                {
                    "name": f"{self.name}_bucket",
                    "type": MetricType.HISTOGRAM.value,
                    "value": cumulative,
                    "labels": {**labels, "le": "+Inf"},
                }
            )

            # Sum and count
            metrics.append(
                {
                    "name": f"{self.name}_sum",
                    "type": MetricType.HISTOGRAM.value,
                    "value": self._sums[key],
                    "labels": labels,
                }
            )
            metrics.append(
                {
                    "name": f"{self.name}_count",
                    "type": MetricType.HISTOGRAM.value,
                    "value": self._counts[key],
                    "labels": labels,
                }
            )

        return metrics


class REDMetrics:
    """
    RED Method metrics for service monitoring.

    Provides:
    - http_requests_total: Counter of total requests
    - http_request_errors_total: Counter of error responses
    - http_request_duration_seconds: Histogram of request latency

    Usage:
        red = REDMetrics()

        # Record a request
        with red.track_request(endpoint="/api/tickets", method="GET") as tracker:
            response = await handle_request()
            tracker.set_status(response.status_code)

        # Or manually
        red.record_request(
            endpoint="/api/tickets",
            method="POST",
            status_code=201,
            duration_seconds=0.15,
        )

        # Get metrics
        print(f"P99 latency: {red.get_latency_p99('/api/tickets')}s")
        print(f"Error rate: {red.get_error_rate('/api/tickets')}%")
    """

    def __init__(self, service_name: str = "jiraflow"):
        self.service = service_name

        # Rate: Request throughput
        self.http_requests_total = Counter(
            name="jiraflow_http_requests_total",
            help_text="Total number of HTTP requests",
            labels=["service", "endpoint", "method", "status_code"],
        )

        # Errors: Error rate
        self.http_errors_total = Counter(
            name="jiraflow_http_errors_total",
            help_text="Total number of HTTP errors (4xx, 5xx)",
            labels=["service", "endpoint", "method", "status_code", "error_type"],
        )

        # Duration: Latency distribution
        self.http_request_duration = Histogram(
            name="jiraflow_http_request_duration_seconds",
            help_text="HTTP request duration in seconds",
            labels=["service", "endpoint", "method"],
            buckets=[0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
        )

        # AI-specific metrics
        self.llm_requests_total = Counter(
            name="jiraflow_llm_requests_total",
            help_text="Total number of LLM API requests",
            labels=["service", "model", "operation"],
        )

        self.llm_tokens_total = Counter(
            name="jiraflow_llm_tokens_total",
            help_text="Total LLM tokens used",
            labels=["service", "model", "direction"],  # direction: input/output
        )

        self.llm_request_duration = Histogram(
            name="jiraflow_llm_request_duration_seconds",
            help_text="LLM request duration in seconds",
            labels=["service", "model"],
            buckets=[0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0],
        )

    def record_request(
        self,
        endpoint: str,
        method: str,
        status_code: int,
        duration_seconds: float,
        error_type: str = "",
    ) -> None:
        """Record a completed HTTP request."""
        labels = {
            "service": self.service,
            "endpoint": endpoint,
            "method": method,
            "status_code": str(status_code),
        }

        # Rate
        self.http_requests_total.inc(labels=labels)

        # Duration
        duration_labels = {k: v for k, v in labels.items() if k != "status_code"}
        self.http_request_duration.observe(duration_seconds, labels=duration_labels)

        # Errors (4xx and 5xx)
        if status_code >= 400:
            error_labels = {**labels, "error_type": error_type or self._classify_error(status_code)}
            self.http_errors_total.inc(labels=error_labels)

    def _classify_error(self, status_code: int) -> str:
        """Classify HTTP error by status code."""
        if status_code == 400:
            return "bad_request"
        elif status_code == 401:
            return "unauthorized"
        elif status_code == 403:
            return "forbidden"
        elif status_code == 404:
            return "not_found"
        elif status_code == 429:
            return "rate_limited"
        elif status_code >= 500:
            return "server_error"
        return "client_error"

    def record_llm_request(
        self,
        model: str,
        operation: str,
        tokens_in: int,
        tokens_out: int,
        duration_seconds: float,
    ) -> None:
        """Record an LLM API request."""
        labels = {"service": self.service, "model": model, "operation": operation}

        self.llm_requests_total.inc(labels=labels)

        self.llm_tokens_total.inc(
            tokens_in,
            labels={"service": self.service, "model": model, "direction": "input"},
        )
        self.llm_tokens_total.inc(
            tokens_out,
            labels={"service": self.service, "model": model, "direction": "output"},
        )

        self.llm_request_duration.observe(
            duration_seconds,
            labels={"service": self.service, "model": model},
        )

    def track_request(self, endpoint: str, method: str) -> "RequestTracker":
        """Context manager for tracking requests."""
        return RequestTracker(self, endpoint, method)

    def get_request_rate(self, endpoint: str | None = None, window_seconds: int = 60) -> float:
        """Get request rate (requests per second)."""
        # Simplified: would need time-series data for accurate rate
        labels = {"service": self.service}
        if endpoint:
            labels["endpoint"] = endpoint
        total = self.http_requests_total.get(labels)
        return total / window_seconds  # Approximate

    def get_error_rate(self, endpoint: str | None = None) -> float:
        """Get error rate as percentage."""
        labels = {"service": self.service}
        if endpoint:
            labels["endpoint"] = endpoint

        total_requests = self.http_requests_total.get(labels)
        total_errors = self.http_errors_total.get(labels)

        if total_requests == 0:
            return 0.0

        return (total_errors / total_requests) * 100

    def get_latency_p50(self, endpoint: str | None = None) -> float:
        """Get median (P50) latency in seconds."""
        labels = {"service": self.service}
        if endpoint:
            labels["endpoint"] = endpoint
        return self.http_request_duration.get_percentile(50, labels)

    def get_latency_p95(self, endpoint: str | None = None) -> float:
        """Get P95 latency in seconds."""
        labels = {"service": self.service}
        if endpoint:
            labels["endpoint"] = endpoint
        return self.http_request_duration.get_percentile(95, labels)

    def get_latency_p99(self, endpoint: str | None = None) -> float:
        """Get P99 latency in seconds."""
        labels = {"service": self.service}
        if endpoint:
            labels["endpoint"] = endpoint
        return self.http_request_duration.get_percentile(99, labels)

    def collect_all(self) -> list[dict[str, Any]]:
        """Collect all metrics for export."""
        metrics = []
        metrics.extend(self.http_requests_total.collect())
        metrics.extend(self.http_errors_total.collect())
        metrics.extend(self.http_request_duration.collect())
        metrics.extend(self.llm_requests_total.collect())
        metrics.extend(self.llm_tokens_total.collect())
        metrics.extend(self.llm_request_duration.collect())
        return metrics

    def to_prometheus_format(self) -> str:
        """Export metrics in Prometheus text format."""
        lines = []

        # Group by metric name
        metrics_by_name: dict[str, list[dict]] = defaultdict(list)
        for metric in self.collect_all():
            metrics_by_name[metric["name"]].append(metric)

        for name, values in metrics_by_name.items():
            if not values:
                continue

            # Add TYPE line
            metric_type = values[0]["type"]
            lines.append(f"# TYPE {name} {metric_type}")

            # Add values
            for v in values:
                label_str = ",".join(f'{k}="{v}"' for k, v in v["labels"].items())
                if label_str:
                    lines.append(f"{name}{{{label_str}}} {v['value']}")
                else:
                    lines.append(f"{name} {v['value']}")

        return "\n".join(lines)


class RequestTracker:
    """Context manager for tracking individual requests."""

    def __init__(self, metrics: REDMetrics, endpoint: str, method: str):
        self.metrics = metrics
        self.endpoint = endpoint
        self.method = method
        self.status_code = 200
        self.error_type = ""
        self.start_time: float = 0

    def __enter__(self) -> "RequestTracker":
        self.start_time = time.time()
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        duration = time.time() - self.start_time

        if exc_type is not None:
            self.status_code = 500
            self.error_type = exc_type.__name__

        self.metrics.record_request(
            endpoint=self.endpoint,
            method=self.method,
            status_code=self.status_code,
            duration_seconds=duration,
            error_type=self.error_type,
        )

    def set_status(self, status_code: int, error_type: str = "") -> None:
        """Set response status code."""
        self.status_code = status_code
        self.error_type = error_type


def create_metrics_endpoint(red: REDMetrics) -> Callable:
    """
    Create a /metrics endpoint handler for Prometheus scraping.

    Usage with FastAPI:
        from fastapi import FastAPI, Response
        from jiraflow.observability.red_metrics import REDMetrics, create_metrics_endpoint

        app = FastAPI()
        red = REDMetrics()

        @app.get("/metrics")
        async def metrics():
            return Response(
                content=red.to_prometheus_format(),
                media_type="text/plain",
            )
    """

    def metrics_handler() -> str:
        return red.to_prometheus_format()

    return metrics_handler


# Global RED metrics instance
_red_metrics: REDMetrics | None = None


def get_red_metrics(service_name: str = "jiraflow") -> REDMetrics:
    """Get or create global RED metrics instance."""
    global _red_metrics
    if _red_metrics is None:
        _red_metrics = REDMetrics(service_name)
    return _red_metrics
