"""
Performance Optimization Engine.

Intelligent performance monitoring, bottleneck detection,
auto-tuning, and optimization recommendations.
"""

from __future__ import annotations

import statistics
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

# =============================================================================
# Enums
# =============================================================================


class MetricType(str, Enum):
    """Performance metric types."""

    LATENCY = "latency"
    THROUGHPUT = "throughput"
    ERROR_RATE = "error_rate"
    CPU_USAGE = "cpu_usage"
    MEMORY_USAGE = "memory_usage"
    DISK_IO = "disk_io"
    NETWORK_IO = "network_io"
    QUEUE_DEPTH = "queue_depth"
    CONNECTION_POOL = "connection_pool"
    CACHE_HIT_RATE = "cache_hit_rate"


class BottleneckType(str, Enum):
    """Bottleneck types."""

    CPU_BOUND = "cpu_bound"
    MEMORY_BOUND = "memory_bound"
    IO_BOUND = "io_bound"
    NETWORK_BOUND = "network_bound"
    DATABASE_BOUND = "database_bound"
    LOCK_CONTENTION = "lock_contention"
    QUEUE_SATURATION = "queue_saturation"
    RESOURCE_EXHAUSTION = "resource_exhaustion"


class OptimizationCategory(str, Enum):
    """Optimization categories."""

    CACHING = "caching"
    POOLING = "pooling"
    BATCHING = "batching"
    INDEXING = "indexing"
    PARALLELIZATION = "parallelization"
    COMPRESSION = "compression"
    LAZY_LOADING = "lazy_loading"
    PREFETCHING = "prefetching"
    SCALING = "scaling"


class SeverityLevel(str, Enum):
    """Issue severity levels."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


# =============================================================================
# Models
# =============================================================================


class PerformanceMetric(BaseModel):
    """Performance metric measurement."""

    metric_id: str = Field(default_factory=lambda: str(uuid4()))
    metric_type: MetricType
    name: str
    value: float
    unit: str = ""
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    tags: dict[str, str] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)


class MetricSeries(BaseModel):
    """Time series of metrics."""

    series_id: str = Field(default_factory=lambda: str(uuid4()))
    metric_type: MetricType
    name: str
    measurements: list[PerformanceMetric] = Field(default_factory=list)
    aggregation_interval: int = 60  # seconds
    retention_hours: int = 168  # 7 days

    def get_values(self) -> list[float]:
        """Get measurement values."""
        return [m.value for m in sorted(self.measurements, key=lambda x: x.timestamp)]

    def get_latest(self, n: int = 1) -> list[PerformanceMetric]:
        """Get latest n measurements."""
        sorted_metrics = sorted(self.measurements, key=lambda x: x.timestamp, reverse=True)
        return sorted_metrics[:n]


class PerformanceBaseline(BaseModel):
    """Performance baseline for comparison."""

    baseline_id: str = Field(default_factory=lambda: str(uuid4()))
    metric_type: MetricType
    name: str
    mean: float = 0.0
    std_dev: float = 0.0
    p50: float = 0.0
    p90: float = 0.0
    p95: float = 0.0
    p99: float = 0.0
    min_value: float = 0.0
    max_value: float = 0.0
    sample_count: int = 0
    calculated_at: datetime = Field(default_factory=datetime.utcnow)


class Bottleneck(BaseModel):
    """Detected performance bottleneck."""

    bottleneck_id: str = Field(default_factory=lambda: str(uuid4()))
    bottleneck_type: BottleneckType
    severity: SeverityLevel = SeverityLevel.WARNING
    component: str
    description: str
    impact_score: float = 0.0  # 0-100
    metrics: list[str] = Field(default_factory=list)
    detected_at: datetime = Field(default_factory=datetime.utcnow)
    resolved_at: datetime | None = None
    is_resolved: bool = False


class OptimizationRecommendation(BaseModel):
    """Performance optimization recommendation."""

    recommendation_id: str = Field(default_factory=lambda: str(uuid4()))
    category: OptimizationCategory
    title: str
    description: str
    rationale: str = ""
    expected_improvement: str = ""
    effort: str = "medium"  # low, medium, high
    priority: int = 0
    implementation_steps: list[str] = Field(default_factory=list)
    related_bottlenecks: list[str] = Field(default_factory=list)
    auto_applicable: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)


class TuningParameter(BaseModel):
    """Auto-tunable parameter."""

    param_id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    current_value: float
    recommended_value: float
    min_value: float
    max_value: float
    step: float = 1.0
    unit: str = ""
    description: str = ""
    auto_tune: bool = True


class PerformanceReport(BaseModel):
    """Performance analysis report."""

    report_id: str = Field(default_factory=lambda: str(uuid4()))
    period_start: datetime
    period_end: datetime
    summary: dict[str, Any] = Field(default_factory=dict)
    baselines: list[PerformanceBaseline] = Field(default_factory=list)
    bottlenecks: list[Bottleneck] = Field(default_factory=list)
    recommendations: list[OptimizationRecommendation] = Field(default_factory=list)
    health_score: float = 0.0  # 0-100
    created_at: datetime = Field(default_factory=datetime.utcnow)


# =============================================================================
# Metric Collector
# =============================================================================


@dataclass
class MetricCollector:
    """Collects performance metrics."""

    series: dict[str, MetricSeries] = field(default_factory=dict)
    collectors: dict[str, Callable[[], float]] = field(default_factory=dict)

    def register_collector(
        self,
        name: str,
        metric_type: MetricType,
        collector_fn: Callable[[], float],
    ) -> None:
        """Register a metric collector."""
        self.collectors[name] = collector_fn

        if name not in self.series:
            self.series[name] = MetricSeries(
                metric_type=metric_type,
                name=name,
            )

    def collect(self, name: str, value: float, **tags: str) -> PerformanceMetric:
        """Collect a metric value."""
        if name not in self.series:
            self.series[name] = MetricSeries(
                metric_type=MetricType.LATENCY,
                name=name,
            )

        metric = PerformanceMetric(
            metric_type=self.series[name].metric_type,
            name=name,
            value=value,
            tags=tags,
        )

        self.series[name].measurements.append(metric)

        # Trim old measurements
        retention = timedelta(hours=self.series[name].retention_hours)
        cutoff = datetime.now(UTC) - retention
        self.series[name].measurements = [
            m for m in self.series[name].measurements if m.timestamp > cutoff
        ]

        return metric

    def collect_all(self) -> list[PerformanceMetric]:
        """Collect all registered metrics."""
        metrics = []
        for name, collector_fn in self.collectors.items():
            try:
                value = collector_fn()
                metric = self.collect(name, value)
                metrics.append(metric)
            except Exception:
                pass
        return metrics

    def get_series(self, name: str) -> MetricSeries | None:
        """Get metric series."""
        return self.series.get(name)


# =============================================================================
# Baseline Calculator
# =============================================================================


@dataclass
class BaselineCalculator:
    """Calculates performance baselines."""

    def calculate(self, series: MetricSeries) -> PerformanceBaseline:
        """Calculate baseline from metric series."""
        values = series.get_values()

        if not values:
            return PerformanceBaseline(
                metric_type=series.metric_type,
                name=series.name,
            )

        sorted_values = sorted(values)
        n = len(sorted_values)

        return PerformanceBaseline(
            metric_type=series.metric_type,
            name=series.name,
            mean=statistics.mean(values),
            std_dev=statistics.stdev(values) if n > 1 else 0,
            p50=sorted_values[int(n * 0.50)],
            p90=sorted_values[int(n * 0.90)] if n >= 10 else sorted_values[-1],
            p95=sorted_values[int(n * 0.95)] if n >= 20 else sorted_values[-1],
            p99=sorted_values[int(n * 0.99)] if n >= 100 else sorted_values[-1],
            min_value=min(values),
            max_value=max(values),
            sample_count=n,
        )

    def detect_regression(
        self,
        current: PerformanceBaseline,
        previous: PerformanceBaseline,
        threshold_percent: float = 20.0,
    ) -> dict[str, Any] | None:
        """Detect performance regression."""
        if previous.mean == 0:
            return None

        change_percent = ((current.mean - previous.mean) / previous.mean) * 100

        # For latency/error metrics, increase is bad
        if current.metric_type in (MetricType.LATENCY, MetricType.ERROR_RATE):
            if change_percent > threshold_percent:
                return {
                    "metric": current.name,
                    "type": "regression",
                    "change_percent": change_percent,
                    "previous_mean": previous.mean,
                    "current_mean": current.mean,
                }
        # For throughput/cache hit, decrease is bad
        elif current.metric_type in (MetricType.THROUGHPUT, MetricType.CACHE_HIT_RATE):
            if change_percent < -threshold_percent:
                return {
                    "metric": current.name,
                    "type": "regression",
                    "change_percent": change_percent,
                    "previous_mean": previous.mean,
                    "current_mean": current.mean,
                }

        return None


# =============================================================================
# Bottleneck Detector
# =============================================================================


@dataclass
class BottleneckDetector:
    """Detects performance bottlenecks."""

    thresholds: dict[str, float] = field(
        default_factory=lambda: {
            "cpu_high": 80.0,
            "memory_high": 85.0,
            "latency_p99_ms": 1000.0,
            "error_rate_percent": 1.0,
            "queue_depth_high": 100,
            "cache_hit_low": 0.7,
        }
    )

    def detect(
        self,
        metrics: dict[str, MetricSeries],
        baselines: dict[str, PerformanceBaseline],
    ) -> list[Bottleneck]:
        """Detect bottlenecks from metrics."""
        bottlenecks = []

        # CPU bottleneck
        cpu_series = metrics.get("cpu_usage")
        if cpu_series:
            recent = cpu_series.get_latest(5)
            avg_cpu = statistics.mean([m.value for m in recent]) if recent else 0
            if avg_cpu > self.thresholds["cpu_high"]:
                bottlenecks.append(
                    Bottleneck(
                        bottleneck_type=BottleneckType.CPU_BOUND,
                        severity=SeverityLevel.WARNING if avg_cpu < 90 else SeverityLevel.CRITICAL,
                        component="compute",
                        description=f"CPU usage is at {avg_cpu:.1f}%",
                        impact_score=min(100, avg_cpu),
                        metrics=["cpu_usage"],
                    )
                )

        # Memory bottleneck
        memory_series = metrics.get("memory_usage")
        if memory_series:
            recent = memory_series.get_latest(5)
            avg_memory = statistics.mean([m.value for m in recent]) if recent else 0
            if avg_memory > self.thresholds["memory_high"]:
                bottlenecks.append(
                    Bottleneck(
                        bottleneck_type=BottleneckType.MEMORY_BOUND,
                        severity=SeverityLevel.WARNING
                        if avg_memory < 95
                        else SeverityLevel.CRITICAL,
                        component="memory",
                        description=f"Memory usage is at {avg_memory:.1f}%",
                        impact_score=min(100, avg_memory),
                        metrics=["memory_usage"],
                    )
                )

        # Latency bottleneck
        latency_baseline = baselines.get("api_latency")
        if latency_baseline and latency_baseline.p99 > self.thresholds["latency_p99_ms"]:
            bottlenecks.append(
                Bottleneck(
                    bottleneck_type=BottleneckType.IO_BOUND,
                    severity=SeverityLevel.WARNING,
                    component="api",
                    description=f"API P99 latency is {latency_baseline.p99:.0f}ms",
                    impact_score=min(100, latency_baseline.p99 / 10),
                    metrics=["api_latency"],
                )
            )

        # Queue saturation
        queue_series = metrics.get("queue_depth")
        if queue_series:
            recent = queue_series.get_latest(5)
            avg_depth = statistics.mean([m.value for m in recent]) if recent else 0
            if avg_depth > self.thresholds["queue_depth_high"]:
                bottlenecks.append(
                    Bottleneck(
                        bottleneck_type=BottleneckType.QUEUE_SATURATION,
                        severity=SeverityLevel.WARNING,
                        component="queue",
                        description=f"Queue depth is {avg_depth:.0f}",
                        impact_score=min(100, avg_depth / 2),
                        metrics=["queue_depth"],
                    )
                )

        # Cache inefficiency
        cache_series = metrics.get("cache_hit_rate")
        if cache_series:
            recent = cache_series.get_latest(10)
            avg_hit_rate = statistics.mean([m.value for m in recent]) if recent else 1.0
            if avg_hit_rate < self.thresholds["cache_hit_low"]:
                bottlenecks.append(
                    Bottleneck(
                        bottleneck_type=BottleneckType.DATABASE_BOUND,
                        severity=SeverityLevel.INFO,
                        component="cache",
                        description=f"Cache hit rate is {avg_hit_rate * 100:.1f}%",
                        impact_score=max(
                            0, (self.thresholds["cache_hit_low"] - avg_hit_rate) * 100
                        ),
                        metrics=["cache_hit_rate"],
                    )
                )

        return sorted(bottlenecks, key=lambda b: b.impact_score, reverse=True)


# =============================================================================
# Optimization Advisor
# =============================================================================


@dataclass
class OptimizationAdvisor:
    """Generates optimization recommendations."""

    def analyze(
        self,
        bottlenecks: list[Bottleneck],
        baselines: dict[str, PerformanceBaseline],
    ) -> list[OptimizationRecommendation]:
        """Generate optimization recommendations."""
        recommendations = []

        for bottleneck in bottlenecks:
            recs = self._get_recommendations_for_bottleneck(bottleneck, baselines)
            recommendations.extend(recs)

        # Deduplicate and prioritize
        seen_titles: set[str] = set()
        unique_recs = []
        for rec in recommendations:
            if rec.title not in seen_titles:
                seen_titles.add(rec.title)
                unique_recs.append(rec)

        return sorted(unique_recs, key=lambda r: r.priority, reverse=True)

    def _get_recommendations_for_bottleneck(
        self,
        bottleneck: Bottleneck,
        baselines: dict[str, PerformanceBaseline],
    ) -> list[OptimizationRecommendation]:
        """Get recommendations for a specific bottleneck."""
        recommendations = []

        if bottleneck.bottleneck_type == BottleneckType.CPU_BOUND:
            recommendations.append(
                OptimizationRecommendation(
                    category=OptimizationCategory.PARALLELIZATION,
                    title="Optimize CPU-intensive Operations",
                    description="High CPU usage detected. Consider parallelizing workloads.",
                    rationale="Distributing work across cores can reduce processing time.",
                    expected_improvement="20-40% reduction in CPU-bound latency",
                    effort="medium",
                    priority=80,
                    implementation_steps=[
                        "Profile CPU-intensive functions",
                        "Identify parallelizable operations",
                        "Implement async/multiprocessing",
                        "Monitor CPU distribution across cores",
                    ],
                    related_bottlenecks=[bottleneck.bottleneck_id],
                )
            )

            recommendations.append(
                OptimizationRecommendation(
                    category=OptimizationCategory.SCALING,
                    title="Horizontal Scaling",
                    description="Add more compute instances to handle load.",
                    expected_improvement="Linear throughput increase with instances",
                    effort="low",
                    priority=70,
                    auto_applicable=True,
                    related_bottlenecks=[bottleneck.bottleneck_id],
                )
            )

        elif bottleneck.bottleneck_type == BottleneckType.MEMORY_BOUND:
            recommendations.append(
                OptimizationRecommendation(
                    category=OptimizationCategory.CACHING,
                    title="Optimize Memory Usage",
                    description="High memory usage detected. Review caching strategy.",
                    expected_improvement="10-30% memory reduction",
                    effort="medium",
                    priority=75,
                    implementation_steps=[
                        "Profile memory allocations",
                        "Implement LRU cache eviction",
                        "Review data structure sizes",
                        "Consider streaming for large datasets",
                    ],
                    related_bottlenecks=[bottleneck.bottleneck_id],
                )
            )

        elif bottleneck.bottleneck_type == BottleneckType.DATABASE_BOUND:
            recommendations.append(
                OptimizationRecommendation(
                    category=OptimizationCategory.CACHING,
                    title="Improve Cache Hit Rate",
                    description="Low cache hit rate is causing database pressure.",
                    expected_improvement="50-80% reduction in database queries",
                    effort="low",
                    priority=85,
                    implementation_steps=[
                        "Analyze cache miss patterns",
                        "Increase cache TTL for stable data",
                        "Implement cache warming on startup",
                        "Add caching for repeated queries",
                    ],
                    related_bottlenecks=[bottleneck.bottleneck_id],
                    auto_applicable=True,
                )
            )

            recommendations.append(
                OptimizationRecommendation(
                    category=OptimizationCategory.INDEXING,
                    title="Review Database Indexes",
                    description="Add or optimize database indexes.",
                    expected_improvement="10-100x query performance improvement",
                    effort="medium",
                    priority=80,
                    implementation_steps=[
                        "Identify slow queries",
                        "Analyze query execution plans",
                        "Add composite indexes for common filters",
                        "Remove unused indexes",
                    ],
                    related_bottlenecks=[bottleneck.bottleneck_id],
                )
            )

        elif bottleneck.bottleneck_type == BottleneckType.QUEUE_SATURATION:
            recommendations.append(
                OptimizationRecommendation(
                    category=OptimizationCategory.BATCHING,
                    title="Implement Request Batching",
                    description="Queue saturation detected. Batch similar requests.",
                    expected_improvement="3-5x throughput improvement",
                    effort="medium",
                    priority=70,
                    implementation_steps=[
                        "Identify batchable operations",
                        "Implement batch accumulator",
                        "Add batch size limits",
                        "Monitor batch latency",
                    ],
                    related_bottlenecks=[bottleneck.bottleneck_id],
                )
            )

            recommendations.append(
                OptimizationRecommendation(
                    category=OptimizationCategory.SCALING,
                    title="Add Queue Workers",
                    description="Scale queue consumers to handle load.",
                    expected_improvement="Linear throughput increase",
                    effort="low",
                    priority=75,
                    auto_applicable=True,
                    related_bottlenecks=[bottleneck.bottleneck_id],
                )
            )

        elif bottleneck.bottleneck_type == BottleneckType.IO_BOUND:
            recommendations.append(
                OptimizationRecommendation(
                    category=OptimizationCategory.PREFETCHING,
                    title="Implement Data Prefetching",
                    description="I/O latency is high. Prefetch predictable data.",
                    expected_improvement="30-50% latency reduction for predicted paths",
                    effort="medium",
                    priority=65,
                    implementation_steps=[
                        "Analyze access patterns",
                        "Implement predictive prefetching",
                        "Add prefetch hints to API",
                        "Monitor prefetch accuracy",
                    ],
                    related_bottlenecks=[bottleneck.bottleneck_id],
                )
            )

            recommendations.append(
                OptimizationRecommendation(
                    category=OptimizationCategory.COMPRESSION,
                    title="Enable Response Compression",
                    description="Compress API responses to reduce transfer time.",
                    expected_improvement="50-80% bandwidth reduction",
                    effort="low",
                    priority=60,
                    auto_applicable=True,
                    related_bottlenecks=[bottleneck.bottleneck_id],
                )
            )

        return recommendations


# =============================================================================
# Auto Tuner
# =============================================================================


@dataclass
class AutoTuner:
    """Auto-tunes performance parameters."""

    parameters: dict[str, TuningParameter] = field(default_factory=dict)
    history: list[dict[str, Any]] = field(default_factory=list)

    def register_parameter(self, param: TuningParameter) -> None:
        """Register tunable parameter."""
        self.parameters[param.name] = param

    def tune(
        self,
        metrics: dict[str, MetricSeries],
        bottlenecks: list[Bottleneck],
    ) -> list[TuningParameter]:
        """Auto-tune parameters based on metrics."""
        adjusted = []

        for param in self.parameters.values():
            if not param.auto_tune:
                continue

            new_value = self._calculate_optimal_value(param, metrics, bottlenecks)
            if new_value != param.current_value:
                param.recommended_value = new_value
                adjusted.append(param)

                self.history.append(
                    {
                        "param": param.name,
                        "old_value": param.current_value,
                        "new_value": new_value,
                        "timestamp": datetime.now(UTC).isoformat(),
                    }
                )

        return adjusted

    def _calculate_optimal_value(
        self,
        param: TuningParameter,
        metrics: dict[str, MetricSeries],
        bottlenecks: list[Bottleneck],
    ) -> float:
        """Calculate optimal parameter value."""
        current = param.current_value

        # Example: Pool size tuning
        if "pool_size" in param.name:
            queue_series = metrics.get("queue_depth")
            if queue_series:
                recent = queue_series.get_latest(10)
                avg_depth = statistics.mean([m.value for m in recent]) if recent else 0

                if avg_depth > 50:
                    return min(param.max_value, current + param.step)
                elif avg_depth < 5:
                    return max(param.min_value, current - param.step)

        # Example: Cache TTL tuning
        if "cache_ttl" in param.name:
            hit_series = metrics.get("cache_hit_rate")
            if hit_series:
                recent = hit_series.get_latest(10)
                avg_hit = statistics.mean([m.value for m in recent]) if recent else 0.5

                if avg_hit < 0.7:
                    return min(param.max_value, current * 1.5)
                elif avg_hit > 0.95:
                    return max(param.min_value, current * 0.8)

        return current

    def apply_tuning(self, param_name: str) -> bool:
        """Apply tuned value."""
        if param_name not in self.parameters:
            return False

        param = self.parameters[param_name]
        param.current_value = param.recommended_value
        return True


# =============================================================================
# Performance Engine (Main Interface)
# =============================================================================


@dataclass
class PerformanceEngine:
    """Main performance optimization interface."""

    collector: MetricCollector = field(default_factory=MetricCollector)
    baseline_calculator: BaselineCalculator = field(default_factory=BaselineCalculator)
    bottleneck_detector: BottleneckDetector = field(default_factory=BottleneckDetector)
    advisor: OptimizationAdvisor = field(default_factory=OptimizationAdvisor)
    tuner: AutoTuner = field(default_factory=AutoTuner)
    baselines: dict[str, PerformanceBaseline] = field(default_factory=dict)

    def analyze(self) -> PerformanceReport:
        """Run comprehensive performance analysis."""
        # Calculate baselines
        for name, series in self.collector.series.items():
            baseline = self.baseline_calculator.calculate(series)
            self.baselines[name] = baseline

        # Detect bottlenecks
        bottlenecks = self.bottleneck_detector.detect(
            self.collector.series,
            self.baselines,
        )

        # Generate recommendations
        recommendations = self.advisor.analyze(bottlenecks, self.baselines)

        # Auto-tune parameters
        tuned_params = self.tuner.tune(self.collector.series, bottlenecks)

        # Calculate health score
        health_score = self._calculate_health_score(bottlenecks)

        # Build summary
        summary = {
            "total_metrics": len(self.collector.series),
            "bottlenecks_detected": len(bottlenecks),
            "recommendations": len(recommendations),
            "parameters_tuned": len(tuned_params),
            "health_score": health_score,
        }

        return PerformanceReport(
            period_start=datetime.now(UTC) - timedelta(hours=1),
            period_end=datetime.now(UTC),
            summary=summary,
            baselines=list(self.baselines.values()),
            bottlenecks=bottlenecks,
            recommendations=recommendations,
            health_score=health_score,
        )

    def _calculate_health_score(self, bottlenecks: list[Bottleneck]) -> float:
        """Calculate overall health score."""
        score = 100.0

        for b in bottlenecks:
            if b.severity == SeverityLevel.CRITICAL:
                score -= 25
            elif b.severity == SeverityLevel.ERROR:
                score -= 15
            elif b.severity == SeverityLevel.WARNING:
                score -= 10
            else:
                score -= 5

        return max(0, min(100, score))

    def record(self, name: str, value: float, **tags: str) -> PerformanceMetric:
        """Record a metric."""
        return self.collector.collect(name, value, **tags)

    def get_baseline(self, name: str) -> PerformanceBaseline | None:
        """Get baseline for metric."""
        return self.baselines.get(name)


# =============================================================================
# Global Instances
# =============================================================================


performance_engine = PerformanceEngine()


__all__ = [
    # Enums
    "MetricType",
    "BottleneckType",
    "OptimizationCategory",
    "SeverityLevel",
    # Models
    "PerformanceMetric",
    "MetricSeries",
    "PerformanceBaseline",
    "Bottleneck",
    "OptimizationRecommendation",
    "TuningParameter",
    "PerformanceReport",
    # Components
    "MetricCollector",
    "BaselineCalculator",
    "BottleneckDetector",
    "OptimizationAdvisor",
    "AutoTuner",
    "PerformanceEngine",
    # Global instances
    "performance_engine",
]
