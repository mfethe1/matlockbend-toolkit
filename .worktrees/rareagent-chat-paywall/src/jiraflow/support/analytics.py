# SPDX-License-Identifier: MIT
"""
Support Analytics Engine

Comprehensive analytics for support operations including
metrics, trends, bottleneck detection, and insights.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any
from uuid import UUID


class MetricType(str, Enum):
    """Types of support metrics."""

    VOLUME = "volume"
    PERFORMANCE = "performance"
    QUALITY = "quality"
    EFFICIENCY = "efficiency"
    CUSTOMER = "customer"


class TimeGranularity(str, Enum):
    """Time granularity for analytics."""

    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"


@dataclass
class SupportMetrics:
    """Core support metrics."""

    period_start: datetime
    period_end: datetime

    # Volume metrics
    total_tickets: int
    new_tickets: int
    resolved_tickets: int
    backlog_size: int

    # Performance metrics
    avg_first_response_time_hours: float
    avg_resolution_time_hours: float
    median_resolution_time_hours: float
    p95_resolution_time_hours: float

    # Quality metrics
    first_contact_resolution_rate: float  # 0-1
    escalation_rate: float  # 0-1
    reopen_rate: float  # 0-1
    sla_compliance_rate: float  # 0-1

    # Efficiency metrics
    tickets_per_agent: float
    cost_per_ticket: float | None
    automation_rate: float  # 0-1, % handled by AI

    # Customer metrics
    avg_csat_score: float  # 1-5
    nps_score: float | None  # -100 to 100
    customer_effort_score: float  # 1-7

    # Breakdowns
    by_category: dict[str, int] = field(default_factory=dict)
    by_priority: dict[str, int] = field(default_factory=dict)
    by_channel: dict[str, int] = field(default_factory=dict)
    by_agent: dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "period": {
                "start": self.period_start.isoformat(),
                "end": self.period_end.isoformat(),
            },
            "volume": {
                "total": self.total_tickets,
                "new": self.new_tickets,
                "resolved": self.resolved_tickets,
                "backlog": self.backlog_size,
            },
            "performance": {
                "avg_first_response_hours": self.avg_first_response_time_hours,
                "avg_resolution_hours": self.avg_resolution_time_hours,
                "median_resolution_hours": self.median_resolution_time_hours,
                "p95_resolution_hours": self.p95_resolution_time_hours,
            },
            "quality": {
                "fcr_rate": self.first_contact_resolution_rate,
                "escalation_rate": self.escalation_rate,
                "reopen_rate": self.reopen_rate,
                "sla_compliance": self.sla_compliance_rate,
            },
            "efficiency": {
                "tickets_per_agent": self.tickets_per_agent,
                "cost_per_ticket": self.cost_per_ticket,
                "automation_rate": self.automation_rate,
            },
            "customer": {
                "csat": self.avg_csat_score,
                "nps": self.nps_score,
                "ces": self.customer_effort_score,
            },
            "breakdowns": {
                "by_category": self.by_category,
                "by_priority": self.by_priority,
                "by_channel": self.by_channel,
                "by_agent": self.by_agent,
            },
        }


@dataclass
class TrendAnalysis:
    """Trend analysis results."""

    metric_name: str
    period_start: datetime
    period_end: datetime
    granularity: TimeGranularity

    # Time series data
    data_points: list[tuple[datetime, float]]

    # Trend metrics
    trend_direction: str  # "up", "down", "stable"
    trend_strength: float  # 0-1, strength of trend
    percent_change: float  # % change over period
    avg_value: float
    min_value: float
    max_value: float

    # Anomalies
    anomalies: list[tuple[datetime, float, str]]  # timestamp, value, type

    # Forecast (if enabled)
    forecast: list[tuple[datetime, float]] | None = None
    forecast_confidence: float | None = None


@dataclass
class BottleneckDetection:
    """Detected bottleneck in support process."""

    id: UUID
    detected_at: datetime
    severity: str  # "critical", "high", "medium", "low"

    # Location
    location_type: str  # "tier", "category", "agent", "process"
    location_id: str

    # Metrics
    queue_size: int
    avg_wait_time_hours: float
    throughput_rate: float  # Tickets/hour

    # Impact
    affected_tickets: int
    estimated_delay_hours: float
    sla_risk_count: int

    # Root cause analysis
    likely_causes: list[str]
    recommendations: list[str]


@dataclass
class AgentPerformance:
    """Individual agent performance metrics."""

    agent_id: UUID
    agent_name: str
    period_start: datetime
    period_end: datetime

    # Volume
    tickets_handled: int
    tickets_resolved: int
    current_workload: int

    # Performance
    avg_response_time_hours: float
    avg_resolution_time_hours: float
    first_contact_resolution_rate: float

    # Quality
    escalation_rate: float
    reopen_rate: float
    avg_csat_score: float
    quality_score: float  # 0-100 composite score

    # Efficiency
    utilization_rate: float  # 0-1
    tickets_per_hour: float

    # Skills
    top_categories: list[str]
    skill_scores: dict[str, float]

    # Ranking
    rank: int | None = None
    percentile: float | None = None


class SupportAnalytics:
    """
    Comprehensive support analytics engine.

    Features:
    - Real-time metrics calculation
    - Trend analysis with forecasting
    - Bottleneck detection
    - Agent performance tracking
    - Custom dashboards
    - Automated insights
    """

    def __init__(self) -> None:
        # Data storage (would be database/time-series DB in production)
        self._ticket_data: list[dict[str, Any]] = []
        self._agent_data: dict[UUID, list[dict[str, Any]]] = {}
        self._metrics_cache: dict[str, SupportMetrics] = {}

        # Configuration
        self._sla_targets = {
            "first_response_hours": 4.0,
            "resolution_hours": 24.0,
            "csat_target": 4.0,
            "fcr_target": 0.7,
        }

    async def calculate_metrics(
        self,
        period_start: datetime,
        period_end: datetime,
        filters: dict[str, Any] | None = None,
    ) -> SupportMetrics:
        """Calculate support metrics for a period."""
        # Filter data for period
        tickets = self._filter_tickets(period_start, period_end, filters)

        if not tickets:
            return self._empty_metrics(period_start, period_end)

        # Calculate volume metrics
        total = len(tickets)
        new = len([t for t in tickets if t.get("created_at") >= period_start])
        resolved = len([t for t in tickets if t.get("resolved_at")])
        backlog = len([t for t in tickets if not t.get("resolved_at")])

        # Calculate performance metrics
        response_times = [t["first_response_time"] for t in tickets if t.get("first_response_time")]
        resolution_times = [t["resolution_time"] for t in tickets if t.get("resolution_time")]

        avg_response = sum(response_times) / len(response_times) if response_times else 0
        avg_resolution = sum(resolution_times) / len(resolution_times) if resolution_times else 0
        median_resolution = (
            sorted(resolution_times)[len(resolution_times) // 2] if resolution_times else 0
        )
        p95_resolution = (
            sorted(resolution_times)[int(len(resolution_times) * 0.95)]
            if len(resolution_times) > 20
            else avg_resolution
        )

        # Calculate quality metrics
        fcr_count = len([t for t in tickets if t.get("first_contact_resolution")])
        escalation_count = len([t for t in tickets if t.get("escalation_count", 0) > 0])
        reopen_count = len([t for t in tickets if t.get("reopened")])
        sla_compliant = len([t for t in tickets if t.get("sla_met")])

        fcr_rate = fcr_count / total if total > 0 else 0
        escalation_rate = escalation_count / total if total > 0 else 0
        reopen_rate = reopen_count / total if total > 0 else 0
        sla_compliance = sla_compliant / total if total > 0 else 0

        # Calculate efficiency metrics
        unique_agents = len({t.get("agent_id") for t in tickets if t.get("agent_id")})
        tickets_per_agent = total / unique_agents if unique_agents > 0 else 0
        ai_handled = len([t for t in tickets if t.get("ai_handled")])
        automation_rate = ai_handled / total if total > 0 else 0

        # Calculate customer metrics
        csat_scores = [t["csat_score"] for t in tickets if t.get("csat_score")]
        ces_scores = [t["ces_score"] for t in tickets if t.get("ces_score")]

        avg_csat = sum(csat_scores) / len(csat_scores) if csat_scores else 0
        avg_ces = sum(ces_scores) / len(ces_scores) if ces_scores else 0

        # Calculate breakdowns
        by_category = self._count_by_field(tickets, "category")
        by_priority = self._count_by_field(tickets, "priority")
        by_channel = self._count_by_field(tickets, "channel")
        by_agent = self._count_by_field(tickets, "agent_id")

        return SupportMetrics(
            period_start=period_start,
            period_end=period_end,
            total_tickets=total,
            new_tickets=new,
            resolved_tickets=resolved,
            backlog_size=backlog,
            avg_first_response_time_hours=avg_response,
            avg_resolution_time_hours=avg_resolution,
            median_resolution_time_hours=median_resolution,
            p95_resolution_time_hours=p95_resolution,
            first_contact_resolution_rate=fcr_rate,
            escalation_rate=escalation_rate,
            reopen_rate=reopen_rate,
            sla_compliance_rate=sla_compliance,
            tickets_per_agent=tickets_per_agent,
            cost_per_ticket=None,  # Would need cost data
            automation_rate=automation_rate,
            avg_csat_score=avg_csat,
            nps_score=None,  # Would need NPS data
            customer_effort_score=avg_ces,
            by_category=by_category,
            by_priority=by_priority,
            by_channel=by_channel,
            by_agent=by_agent,
        )

    async def analyze_trend(
        self,
        metric_name: str,
        period_start: datetime,
        period_end: datetime,
        granularity: TimeGranularity = TimeGranularity.DAILY,
        include_forecast: bool = False,
    ) -> TrendAnalysis:
        """Analyze trend for a specific metric."""
        # Generate time series data points
        data_points = self._generate_time_series(metric_name, period_start, period_end, granularity)

        if not data_points:
            return TrendAnalysis(
                metric_name=metric_name,
                period_start=period_start,
                period_end=period_end,
                granularity=granularity,
                data_points=[],
                trend_direction="stable",
                trend_strength=0,
                percent_change=0,
                avg_value=0,
                min_value=0,
                max_value=0,
                anomalies=[],
            )

        values = [v for _, v in data_points]

        # Calculate trend
        trend_direction, trend_strength = self._calculate_trend(values)

        # Calculate basic stats
        avg_value = sum(values) / len(values)
        min_value = min(values)
        max_value = max(values)

        # Calculate percent change
        if values[0] != 0:
            percent_change = ((values[-1] - values[0]) / values[0]) * 100
        else:
            percent_change = 0

        # Detect anomalies
        anomalies = self._detect_anomalies(data_points, avg_value)

        # Generate forecast if requested
        forecast = None
        forecast_confidence = None
        if include_forecast:
            forecast, forecast_confidence = self._generate_forecast(data_points, granularity)

        return TrendAnalysis(
            metric_name=metric_name,
            period_start=period_start,
            period_end=period_end,
            granularity=granularity,
            data_points=data_points,
            trend_direction=trend_direction,
            trend_strength=trend_strength,
            percent_change=round(percent_change, 2),
            avg_value=round(avg_value, 2),
            min_value=round(min_value, 2),
            max_value=round(max_value, 2),
            anomalies=anomalies,
            forecast=forecast,
            forecast_confidence=forecast_confidence,
        )

    async def detect_bottlenecks(self) -> list[BottleneckDetection]:
        """Detect bottlenecks in support process."""
        bottlenecks: list[BottleneckDetection] = []
        now = datetime.now(UTC)

        # Check queue sizes by tier
        tier_queues = self._analyze_tier_queues()
        for tier, data in tier_queues.items():
            if data["queue_size"] > data["threshold"]:
                from uuid import uuid4

                severity = "critical" if data["queue_size"] > data["threshold"] * 2 else "high"

                bottleneck = BottleneckDetection(
                    id=uuid4(),
                    detected_at=now,
                    severity=severity,
                    location_type="tier",
                    location_id=tier,
                    queue_size=data["queue_size"],
                    avg_wait_time_hours=data["avg_wait_time"],
                    throughput_rate=data["throughput"],
                    affected_tickets=data["queue_size"],
                    estimated_delay_hours=data["avg_wait_time"] * 1.5,
                    sla_risk_count=data.get("sla_risk", 0),
                    likely_causes=self._identify_causes(tier, data),
                    recommendations=self._generate_recommendations(tier, data),
                )
                bottlenecks.append(bottleneck)

        # Check agent workloads
        agent_bottlenecks = self._check_agent_bottlenecks()
        bottlenecks.extend(agent_bottlenecks)

        # Sort by severity
        severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        bottlenecks.sort(key=lambda b: severity_order.get(b.severity, 4))

        return bottlenecks

    async def get_agent_performance(
        self,
        agent_id: UUID,
        period_start: datetime,
        period_end: datetime,
    ) -> AgentPerformance:
        """Get performance metrics for an agent."""
        # Filter tickets for agent in period
        agent_tickets = [
            t
            for t in self._ticket_data
            if t.get("agent_id") == agent_id
            and t.get("created_at", datetime.min) >= period_start
            and t.get("created_at", datetime.min) <= period_end
        ]

        total = len(agent_tickets)
        resolved = len([t for t in agent_tickets if t.get("resolved_at")])

        # Calculate times
        response_times = [
            t["first_response_time"] for t in agent_tickets if t.get("first_response_time")
        ]
        resolution_times = [t["resolution_time"] for t in agent_tickets if t.get("resolution_time")]

        avg_response = sum(response_times) / len(response_times) if response_times else 0
        avg_resolution = sum(resolution_times) / len(resolution_times) if resolution_times else 0

        # Calculate quality metrics
        fcr_count = len([t for t in agent_tickets if t.get("first_contact_resolution")])
        escalation_count = len([t for t in agent_tickets if t.get("escalation_count", 0) > 0])
        reopen_count = len([t for t in agent_tickets if t.get("reopened")])

        fcr_rate = fcr_count / total if total > 0 else 0
        escalation_rate = escalation_count / total if total > 0 else 0
        reopen_rate = reopen_count / total if total > 0 else 0

        # Calculate CSAT
        csat_scores = [t["csat_score"] for t in agent_tickets if t.get("csat_score")]
        avg_csat = sum(csat_scores) / len(csat_scores) if csat_scores else 0

        # Calculate quality score (composite)
        quality_score = (
            fcr_rate * 30
            + (1 - escalation_rate) * 25
            + (1 - reopen_rate) * 20
            + (avg_csat / 5) * 25
        )

        # Calculate efficiency
        hours_worked = (period_end - period_start).total_seconds() / 3600
        tickets_per_hour = total / hours_worked if hours_worked > 0 else 0
        utilization = min(1.0, total / (hours_worked * 2))  # Assume 2 tickets/hour target

        # Get top categories
        categories = [t.get("category") for t in agent_tickets if t.get("category")]
        category_counts: dict[str, int] = {}
        for cat in categories:
            category_counts[cat] = category_counts.get(cat, 0) + 1
        top_categories = sorted(
            category_counts.keys(), key=lambda c: category_counts[c], reverse=True
        )[:3]

        return AgentPerformance(
            agent_id=agent_id,
            agent_name="",  # Would lookup
            period_start=period_start,
            period_end=period_end,
            tickets_handled=total,
            tickets_resolved=resolved,
            current_workload=len([t for t in agent_tickets if not t.get("resolved_at")]),
            avg_response_time_hours=avg_response,
            avg_resolution_time_hours=avg_resolution,
            first_contact_resolution_rate=fcr_rate,
            escalation_rate=escalation_rate,
            reopen_rate=reopen_rate,
            avg_csat_score=avg_csat,
            quality_score=quality_score,
            utilization_rate=utilization,
            tickets_per_hour=tickets_per_hour,
            top_categories=top_categories,
            skill_scores={},
        )

    async def get_insights(self) -> list[dict[str, Any]]:
        """Generate automated insights from analytics."""
        insights: list[dict[str, Any]] = []
        now = datetime.now(UTC)

        # Get recent metrics
        metrics = await self.calculate_metrics(
            now - timedelta(days=7),
            now,
        )

        # Check SLA compliance
        if metrics.sla_compliance_rate < 0.9:
            insights.append(
                {
                    "type": "warning",
                    "category": "sla",
                    "title": "SLA Compliance Below Target",
                    "description": f"SLA compliance is at {metrics.sla_compliance_rate:.1%}, below the 90% target",
                    "metric_value": metrics.sla_compliance_rate,
                    "target_value": 0.9,
                    "recommendations": [
                        "Review current queue sizes",
                        "Consider adding agents during peak hours",
                        "Improve triage accuracy to reduce misrouting",
                    ],
                }
            )

        # Check CSAT
        if metrics.avg_csat_score < self._sla_targets["csat_target"]:
            insights.append(
                {
                    "type": "warning",
                    "category": "customer",
                    "title": "Customer Satisfaction Below Target",
                    "description": f"Average CSAT is {metrics.avg_csat_score:.2f}, below {self._sla_targets['csat_target']} target",
                    "metric_value": metrics.avg_csat_score,
                    "target_value": self._sla_targets["csat_target"],
                    "recommendations": [
                        "Analyze low-rated tickets for patterns",
                        "Provide additional training on empathy",
                        "Review escalation processes",
                    ],
                }
            )

        # Check FCR
        if metrics.first_contact_resolution_rate < self._sla_targets["fcr_target"]:
            insights.append(
                {
                    "type": "info",
                    "category": "quality",
                    "title": "First Contact Resolution Opportunity",
                    "description": f"FCR rate is {metrics.first_contact_resolution_rate:.1%}, potential for improvement",
                    "metric_value": metrics.first_contact_resolution_rate,
                    "target_value": self._sla_targets["fcr_target"],
                    "recommendations": [
                        "Improve knowledge base coverage",
                        "Enhance agent training",
                        "Review common escalation reasons",
                    ],
                }
            )

        # Check automation opportunity
        if metrics.automation_rate < 0.3:
            insights.append(
                {
                    "type": "opportunity",
                    "category": "efficiency",
                    "title": "Automation Opportunity",
                    "description": f"Only {metrics.automation_rate:.1%} of tickets are AI-handled",
                    "metric_value": metrics.automation_rate,
                    "target_value": 0.4,
                    "recommendations": [
                        "Expand knowledge base for common issues",
                        "Improve AI triage accuracy",
                        "Add more self-service options",
                    ],
                }
            )

        # Check ticket volume trends
        trend = await self.analyze_trend(
            "ticket_volume",
            now - timedelta(days=30),
            now,
            TimeGranularity.DAILY,
        )

        if trend.trend_direction == "up" and trend.percent_change > 20:
            insights.append(
                {
                    "type": "alert",
                    "category": "volume",
                    "title": "Ticket Volume Increasing",
                    "description": f"Ticket volume has increased {trend.percent_change:.1f}% over the past 30 days",
                    "metric_value": trend.percent_change,
                    "target_value": 0,
                    "recommendations": [
                        "Investigate root causes of new tickets",
                        "Consider proactive customer communication",
                        "Plan for increased staffing needs",
                    ],
                }
            )

        return insights

    def record_ticket(self, ticket_data: dict[str, Any]) -> None:
        """Record ticket data for analytics."""
        self._ticket_data.append(ticket_data)

    # Private methods

    def _filter_tickets(
        self,
        start: datetime,
        end: datetime,
        filters: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        """Filter tickets by period and criteria."""
        tickets = [
            t
            for t in self._ticket_data
            if t.get("created_at", datetime.min) >= start
            and t.get("created_at", datetime.min) <= end
        ]

        if filters:
            for key, value in filters.items():
                tickets = [t for t in tickets if t.get(key) == value]

        return tickets

    def _empty_metrics(self, start: datetime, end: datetime) -> SupportMetrics:
        """Return empty metrics object."""
        return SupportMetrics(
            period_start=start,
            period_end=end,
            total_tickets=0,
            new_tickets=0,
            resolved_tickets=0,
            backlog_size=0,
            avg_first_response_time_hours=0,
            avg_resolution_time_hours=0,
            median_resolution_time_hours=0,
            p95_resolution_time_hours=0,
            first_contact_resolution_rate=0,
            escalation_rate=0,
            reopen_rate=0,
            sla_compliance_rate=0,
            tickets_per_agent=0,
            cost_per_ticket=None,
            automation_rate=0,
            avg_csat_score=0,
            nps_score=None,
            customer_effort_score=0,
        )

    def _count_by_field(self, tickets: list[dict[str, Any]], field: str) -> dict[str, int]:
        """Count tickets by field value."""
        counts: dict[str, int] = {}
        for ticket in tickets:
            value = str(ticket.get(field, "unknown"))
            counts[value] = counts.get(value, 0) + 1
        return counts

    def _generate_time_series(
        self,
        metric: str,
        start: datetime,
        end: datetime,
        granularity: TimeGranularity,
    ) -> list[tuple[datetime, float]]:
        """Generate time series data for a metric."""
        # Placeholder - would aggregate from database
        data_points: list[tuple[datetime, float]] = []

        if granularity == TimeGranularity.DAILY:
            delta = timedelta(days=1)
        elif granularity == TimeGranularity.WEEKLY:
            delta = timedelta(weeks=1)
        elif granularity == TimeGranularity.HOURLY:
            delta = timedelta(hours=1)
        else:
            delta = timedelta(days=30)

        current = start
        while current <= end:
            # Would calculate actual metric value for period
            value = len(
                [
                    t
                    for t in self._ticket_data
                    if t.get("created_at", datetime.min) >= current
                    and t.get("created_at", datetime.min) < current + delta
                ]
            )
            data_points.append((current, float(value)))
            current += delta

        return data_points

    def _calculate_trend(self, values: list[float]) -> tuple[str, float]:
        """Calculate trend direction and strength."""
        if len(values) < 2:
            return "stable", 0.0

        # Simple linear regression
        n = len(values)
        x_mean = (n - 1) / 2
        y_mean = sum(values) / n

        numerator = sum((i - x_mean) * (v - y_mean) for i, v in enumerate(values))
        denominator = sum((i - x_mean) ** 2 for i in range(n))

        if denominator == 0:
            return "stable", 0.0

        slope = numerator / denominator

        # Normalize slope to -1 to 1
        max_change = max(abs(max(values) - y_mean), abs(min(values) - y_mean)) if values else 1
        normalized_slope = slope / max_change if max_change > 0 else 0

        if normalized_slope > 0.1:
            return "up", min(abs(normalized_slope), 1.0)
        elif normalized_slope < -0.1:
            return "down", min(abs(normalized_slope), 1.0)
        return "stable", abs(normalized_slope)

    def _detect_anomalies(
        self,
        data_points: list[tuple[datetime, float]],
        avg_value: float,
    ) -> list[tuple[datetime, float, str]]:
        """Detect anomalies in time series."""
        if len(data_points) < 5:
            return []

        anomalies: list[tuple[datetime, float, str]] = []
        values = [v for _, v in data_points]

        # Calculate standard deviation
        std_dev = (sum((v - avg_value) ** 2 for v in values) / len(values)) ** 0.5

        if std_dev == 0:
            return []

        for timestamp, value in data_points:
            z_score = (value - avg_value) / std_dev

            if z_score > 2.5:
                anomalies.append((timestamp, value, "spike"))
            elif z_score < -2.5:
                anomalies.append((timestamp, value, "drop"))

        return anomalies

    def _generate_forecast(
        self,
        data_points: list[tuple[datetime, float]],
        granularity: TimeGranularity,
    ) -> tuple[list[tuple[datetime, float]], float]:
        """Generate simple forecast."""
        if len(data_points) < 7:
            return [], 0.0

        # Simple moving average forecast
        values = [v for _, v in data_points[-7:]]
        avg = sum(values) / len(values)

        # Forecast next 7 periods
        forecast: list[tuple[datetime, float]] = []
        last_timestamp = data_points[-1][0]

        if granularity == TimeGranularity.DAILY:
            delta = timedelta(days=1)
        elif granularity == TimeGranularity.WEEKLY:
            delta = timedelta(weeks=1)
        else:
            delta = timedelta(days=1)

        for i in range(1, 8):
            forecast.append((last_timestamp + delta * i, avg))

        return forecast, 0.7  # Placeholder confidence

    def _analyze_tier_queues(self) -> dict[str, dict[str, Any]]:
        """Analyze queue sizes by tier."""
        # Placeholder - would query actual queue data
        return {
            "tier1": {
                "queue_size": 15,
                "threshold": 20,
                "avg_wait_time": 2.0,
                "throughput": 5.0,
                "sla_risk": 3,
            },
            "tier2": {
                "queue_size": 8,
                "threshold": 10,
                "avg_wait_time": 4.0,
                "throughput": 2.0,
                "sla_risk": 2,
            },
        }

    def _check_agent_bottlenecks(self) -> list[BottleneckDetection]:
        """Check for agent-level bottlenecks."""
        # Would analyze individual agent workloads
        return []

    def _identify_causes(self, tier: str, data: dict[str, Any]) -> list[str]:
        """Identify likely causes of bottleneck."""
        causes = []

        if data["avg_wait_time"] > 4:
            causes.append("High average wait time indicates capacity shortage")

        if data["throughput"] < 3:
            causes.append("Low throughput may indicate complex issues")

        if data["sla_risk"] > 2:
            causes.append("Multiple tickets at SLA risk")

        return causes if causes else ["Standard queue volume, may be temporary spike"]

    def _generate_recommendations(self, tier: str, data: dict[str, Any]) -> list[str]:
        """Generate recommendations for bottleneck."""
        recommendations = []

        if data["queue_size"] > data["threshold"] * 1.5:
            recommendations.append("Consider temporarily reassigning agents from other tiers")

        if data["avg_wait_time"] > 4:
            recommendations.append("Review triage rules to improve routing accuracy")

        if data["throughput"] < 3:
            recommendations.append("Analyze ticket complexity - may need knowledge base updates")

        recommendations.append("Monitor queue throughout the day for patterns")

        return recommendations
