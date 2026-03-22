"""
Developer Productivity Metrics.

Tracks and analyzes developer productivity:
- DORA metrics (deployment frequency, lead time, MTTR, change failure rate)
- SPACE framework metrics
- Individual and team velocity
- Cycle time analysis
- Flow efficiency
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import Enum
from statistics import mean, stdev
from typing import Any


class MetricCategory(str, Enum):
    """Categories of productivity metrics."""

    DORA = "dora"  # DevOps Research and Assessment
    SPACE = "space"  # Satisfaction, Performance, Activity, Communication, Efficiency
    VELOCITY = "velocity"
    QUALITY = "quality"
    COLLABORATION = "collaboration"


class PerformanceLevel(str, Enum):
    """Performance level classification."""

    ELITE = "elite"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class DORAMetrics:
    """DevOps Research and Assessment metrics."""

    # Deployment Frequency (per day)
    deployment_frequency: float = 0
    # Lead Time for Changes (hours)
    lead_time_hours: float = 0
    # Mean Time to Recovery (hours)
    mttr_hours: float = 0
    # Change Failure Rate (percentage)
    change_failure_rate: float = 0
    # Measurement period
    period_start: datetime = field(default_factory=lambda: datetime.now(UTC))
    period_end: datetime = field(default_factory=lambda: datetime.now(UTC))

    @property
    def deployment_frequency_level(self) -> PerformanceLevel:
        """Classify deployment frequency performance."""
        if self.deployment_frequency >= 1:  # Multiple per day
            return PerformanceLevel.ELITE
        elif self.deployment_frequency >= 0.14:  # Weekly
            return PerformanceLevel.HIGH
        elif self.deployment_frequency >= 0.03:  # Monthly
            return PerformanceLevel.MEDIUM
        return PerformanceLevel.LOW

    @property
    def lead_time_level(self) -> PerformanceLevel:
        """Classify lead time performance."""
        if self.lead_time_hours < 24:  # Less than a day
            return PerformanceLevel.ELITE
        elif self.lead_time_hours < 168:  # Less than a week
            return PerformanceLevel.HIGH
        elif self.lead_time_hours < 720:  # Less than a month
            return PerformanceLevel.MEDIUM
        return PerformanceLevel.LOW

    @property
    def mttr_level(self) -> PerformanceLevel:
        """Classify MTTR performance."""
        if self.mttr_hours < 1:
            return PerformanceLevel.ELITE
        elif self.mttr_hours < 24:
            return PerformanceLevel.HIGH
        elif self.mttr_hours < 168:
            return PerformanceLevel.MEDIUM
        return PerformanceLevel.LOW

    @property
    def change_failure_level(self) -> PerformanceLevel:
        """Classify change failure rate performance."""
        if self.change_failure_rate < 5:
            return PerformanceLevel.ELITE
        elif self.change_failure_rate < 10:
            return PerformanceLevel.HIGH
        elif self.change_failure_rate < 15:
            return PerformanceLevel.MEDIUM
        return PerformanceLevel.LOW

    @property
    def overall_level(self) -> PerformanceLevel:
        """Calculate overall DORA performance level."""
        levels = [
            self.deployment_frequency_level,
            self.lead_time_level,
            self.mttr_level,
            self.change_failure_level,
        ]
        level_scores = {
            PerformanceLevel.ELITE: 4,
            PerformanceLevel.HIGH: 3,
            PerformanceLevel.MEDIUM: 2,
            PerformanceLevel.LOW: 1,
        }
        avg_score = mean(level_scores[l] for l in levels)

        if avg_score >= 3.5:
            return PerformanceLevel.ELITE
        elif avg_score >= 2.5:
            return PerformanceLevel.HIGH
        elif avg_score >= 1.5:
            return PerformanceLevel.MEDIUM
        return PerformanceLevel.LOW


@dataclass
class SPACEMetrics:
    """SPACE framework metrics for developer productivity."""

    # Satisfaction (0-100 scale)
    satisfaction_score: float = 0
    # Performance: Code review turnaround (hours)
    review_turnaround_hours: float = 0
    # Activity: Commits per developer per day
    commits_per_day: float = 0
    # Communication: PR comments per PR
    pr_comments_avg: float = 0
    # Efficiency: Flow ratio (coding time / total time)
    flow_ratio: float = 0

    @property
    def satisfaction_level(self) -> PerformanceLevel:
        """Classify satisfaction level."""
        if self.satisfaction_score >= 80:
            return PerformanceLevel.ELITE
        elif self.satisfaction_score >= 60:
            return PerformanceLevel.HIGH
        elif self.satisfaction_score >= 40:
            return PerformanceLevel.MEDIUM
        return PerformanceLevel.LOW

    @property
    def efficiency_level(self) -> PerformanceLevel:
        """Classify efficiency level based on flow ratio."""
        if self.flow_ratio >= 0.7:
            return PerformanceLevel.ELITE
        elif self.flow_ratio >= 0.5:
            return PerformanceLevel.HIGH
        elif self.flow_ratio >= 0.3:
            return PerformanceLevel.MEDIUM
        return PerformanceLevel.LOW


@dataclass
class CycleTimeBreakdown:
    """Breakdown of cycle time by phase."""

    coding_hours: float = 0
    review_hours: float = 0
    testing_hours: float = 0
    deployment_hours: float = 0
    waiting_hours: float = 0  # Time waiting/blocked

    @property
    def total_hours(self) -> float:
        """Total cycle time."""
        return (
            self.coding_hours
            + self.review_hours
            + self.testing_hours
            + self.deployment_hours
            + self.waiting_hours
        )

    @property
    def active_hours(self) -> float:
        """Active work time (excluding waiting)."""
        return self.total_hours - self.waiting_hours

    @property
    def flow_efficiency(self) -> float:
        """Flow efficiency percentage."""
        if self.total_hours == 0:
            return 0
        return (self.active_hours / self.total_hours) * 100


@dataclass
class VelocityData:
    """Velocity tracking data."""

    sprint_id: str
    team_id: str
    planned_points: float = 0
    completed_points: float = 0
    carried_over_points: float = 0
    added_points: float = 0
    sprint_start: datetime = field(default_factory=lambda: datetime.now(UTC))
    sprint_end: datetime = field(default_factory=lambda: datetime.now(UTC))

    @property
    def completion_rate(self) -> float:
        """Sprint completion rate percentage."""
        if self.planned_points == 0:
            return 0
        return (self.completed_points / self.planned_points) * 100

    @property
    def scope_change(self) -> float:
        """Scope change percentage."""
        if self.planned_points == 0:
            return 0
        return ((self.added_points - self.carried_over_points) / self.planned_points) * 100


@dataclass
class DeveloperMetrics:
    """Individual developer productivity metrics."""

    developer_id: str
    developer_name: str = ""
    period_start: datetime = field(default_factory=lambda: datetime.now(UTC))
    period_end: datetime = field(default_factory=lambda: datetime.now(UTC))

    # Activity metrics
    commits: int = 0
    pull_requests_opened: int = 0
    pull_requests_merged: int = 0
    code_reviews_done: int = 0
    issues_closed: int = 0

    # Quality metrics
    bugs_introduced: int = 0
    test_coverage_delta: float = 0
    review_comments_received: int = 0
    review_comments_given: int = 0

    # Time metrics
    avg_pr_cycle_time_hours: float = 0
    avg_review_time_hours: float = 0

    @property
    def pr_success_rate(self) -> float:
        """PR merge success rate."""
        if self.pull_requests_opened == 0:
            return 0
        return (self.pull_requests_merged / self.pull_requests_opened) * 100

    @property
    def review_participation(self) -> float:
        """Review participation ratio."""
        if self.pull_requests_opened == 0:
            return 0
        return self.code_reviews_done / self.pull_requests_opened


@dataclass
class TeamMetrics:
    """Team-level productivity metrics."""

    team_id: str
    team_name: str = ""
    period_start: datetime = field(default_factory=lambda: datetime.now(UTC))
    period_end: datetime = field(default_factory=lambda: datetime.now(UTC))

    # Aggregate metrics
    total_commits: int = 0
    total_prs_merged: int = 0
    total_issues_closed: int = 0
    total_story_points: float = 0

    # Averages
    avg_cycle_time_hours: float = 0
    avg_review_time_hours: float = 0
    avg_pr_size_lines: float = 0

    # Quality
    bug_rate: float = 0  # Bugs per story point
    test_coverage: float = 0

    # Velocity
    velocity_points: list[float] = field(default_factory=list)

    @property
    def avg_velocity(self) -> float:
        """Average velocity over tracked sprints."""
        if not self.velocity_points:
            return 0
        return mean(self.velocity_points)

    @property
    def velocity_stability(self) -> float:
        """Velocity stability (lower is more stable)."""
        if len(self.velocity_points) < 2:
            return 0
        return (
            stdev(self.velocity_points) / mean(self.velocity_points)
            if mean(self.velocity_points) > 0
            else 0
        )


class ProductivityTracker:
    """Track and calculate productivity metrics."""

    def __init__(self) -> None:
        self._deployments: list[dict[str, Any]] = []
        self._changes: list[dict[str, Any]] = []
        self._incidents: list[dict[str, Any]] = []
        self._sprints: list[VelocityData] = []
        self._developer_data: dict[str, list[dict[str, Any]]] = {}

    def record_deployment(
        self,
        deployment_id: str,
        timestamp: datetime | None = None,
        success: bool = True,
        lead_time_hours: float = 0,
    ) -> None:
        """Record a deployment."""
        self._deployments.append(
            {
                "id": deployment_id,
                "timestamp": timestamp or datetime.now(UTC),
                "success": success,
                "lead_time_hours": lead_time_hours,
            }
        )

    def record_incident(
        self,
        incident_id: str,
        started_at: datetime,
        resolved_at: datetime | None = None,
        caused_by_change: bool = False,
    ) -> None:
        """Record an incident."""
        self._incidents.append(
            {
                "id": incident_id,
                "started_at": started_at,
                "resolved_at": resolved_at,
                "caused_by_change": caused_by_change,
            }
        )

    def record_sprint(self, sprint_data: VelocityData) -> None:
        """Record sprint velocity data."""
        self._sprints.append(sprint_data)

    def calculate_dora_metrics(
        self,
        period_start: datetime,
        period_end: datetime,
    ) -> DORAMetrics:
        """Calculate DORA metrics for a period."""
        period_days = (period_end - period_start).days or 1

        # Filter data to period
        period_deployments = [
            d for d in self._deployments if period_start <= d["timestamp"] <= period_end
        ]
        period_incidents = [
            i for i in self._incidents if period_start <= i["started_at"] <= period_end
        ]

        # Deployment frequency
        deployment_frequency = len(period_deployments) / period_days

        # Lead time (average)
        lead_times = [d["lead_time_hours"] for d in period_deployments if d["lead_time_hours"] > 0]
        lead_time_hours = mean(lead_times) if lead_times else 0

        # MTTR
        recovery_times = []
        for incident in period_incidents:
            if incident["resolved_at"]:
                recovery_time = (
                    incident["resolved_at"] - incident["started_at"]
                ).total_seconds() / 3600
                recovery_times.append(recovery_time)
        mttr_hours = mean(recovery_times) if recovery_times else 0

        # Change failure rate
        if period_deployments:
            failures = sum(1 for d in period_deployments if not d["success"])
            change_failure_rate = (failures / len(period_deployments)) * 100
        else:
            change_failure_rate = 0

        return DORAMetrics(
            deployment_frequency=deployment_frequency,
            lead_time_hours=lead_time_hours,
            mttr_hours=mttr_hours,
            change_failure_rate=change_failure_rate,
            period_start=period_start,
            period_end=period_end,
        )

    def calculate_velocity_trend(self, team_id: str, num_sprints: int = 6) -> list[float]:
        """Calculate velocity trend for a team."""
        team_sprints = [s for s in self._sprints if s.team_id == team_id]
        team_sprints.sort(key=lambda s: s.sprint_start, reverse=True)
        return [s.completed_points for s in team_sprints[:num_sprints]]

    def calculate_cycle_time_percentiles(
        self,
        cycle_times: list[float],
    ) -> dict[str, float]:
        """Calculate cycle time percentiles."""
        if not cycle_times:
            return {"p50": 0, "p75": 0, "p90": 0, "p95": 0}

        sorted_times = sorted(cycle_times)
        n = len(sorted_times)

        def percentile(p: float) -> float:
            idx = int(n * p / 100)
            return sorted_times[min(idx, n - 1)]

        return {
            "p50": percentile(50),
            "p75": percentile(75),
            "p90": percentile(90),
            "p95": percentile(95),
        }


class ProductivityAnalyzer:
    """Analyze productivity trends and provide insights."""

    def __init__(self, tracker: ProductivityTracker) -> None:
        self._tracker = tracker

    def analyze_dora_trend(
        self,
        periods: int = 4,
        period_days: int = 7,
    ) -> list[DORAMetrics]:
        """Analyze DORA metrics trend over multiple periods."""
        trends = []
        end = datetime.now(UTC)

        for i in range(periods):
            period_end = end - timedelta(days=i * period_days)
            period_start = period_end - timedelta(days=period_days)
            metrics = self._tracker.calculate_dora_metrics(period_start, period_end)
            trends.append(metrics)

        return list(reversed(trends))

    def identify_bottlenecks(
        self,
        cycle_time_breakdown: CycleTimeBreakdown,
    ) -> list[dict[str, Any]]:
        """Identify bottlenecks in the development process."""
        bottlenecks = []
        total = cycle_time_breakdown.total_hours

        if total == 0:
            return bottlenecks

        # Check waiting time
        if cycle_time_breakdown.waiting_hours / total > 0.3:
            bottlenecks.append(
                {
                    "phase": "waiting",
                    "severity": "high",
                    "percentage": (cycle_time_breakdown.waiting_hours / total) * 100,
                    "recommendation": "Reduce blocking dependencies and improve async communication",
                }
            )

        # Check review time
        if cycle_time_breakdown.review_hours / total > 0.25:
            bottlenecks.append(
                {
                    "phase": "review",
                    "severity": "medium",
                    "percentage": (cycle_time_breakdown.review_hours / total) * 100,
                    "recommendation": "Consider smaller PRs and dedicated review time",
                }
            )

        # Check deployment time
        if cycle_time_breakdown.deployment_hours > 2:
            bottlenecks.append(
                {
                    "phase": "deployment",
                    "severity": "medium",
                    "percentage": (cycle_time_breakdown.deployment_hours / total) * 100,
                    "recommendation": "Automate deployment pipeline further",
                }
            )

        return bottlenecks

    def generate_productivity_report(
        self,
        team_metrics: TeamMetrics,
        dora_metrics: DORAMetrics,
    ) -> dict[str, Any]:
        """Generate comprehensive productivity report."""
        return {
            "period": {
                "start": team_metrics.period_start.isoformat(),
                "end": team_metrics.period_end.isoformat(),
            },
            "team": {
                "id": team_metrics.team_id,
                "name": team_metrics.team_name,
            },
            "dora": {
                "deployment_frequency": {
                    "value": dora_metrics.deployment_frequency,
                    "level": dora_metrics.deployment_frequency_level.value,
                },
                "lead_time": {
                    "hours": dora_metrics.lead_time_hours,
                    "level": dora_metrics.lead_time_level.value,
                },
                "mttr": {
                    "hours": dora_metrics.mttr_hours,
                    "level": dora_metrics.mttr_level.value,
                },
                "change_failure_rate": {
                    "percentage": dora_metrics.change_failure_rate,
                    "level": dora_metrics.change_failure_level.value,
                },
                "overall_level": dora_metrics.overall_level.value,
            },
            "velocity": {
                "average": team_metrics.avg_velocity,
                "stability": team_metrics.velocity_stability,
                "trend": team_metrics.velocity_points[-6:] if team_metrics.velocity_points else [],
            },
            "quality": {
                "bug_rate": team_metrics.bug_rate,
                "test_coverage": team_metrics.test_coverage,
            },
            "efficiency": {
                "avg_cycle_time_hours": team_metrics.avg_cycle_time_hours,
                "avg_review_time_hours": team_metrics.avg_review_time_hours,
                "avg_pr_size_lines": team_metrics.avg_pr_size_lines,
            },
        }


# Convenience functions
_tracker: ProductivityTracker | None = None


def get_productivity_tracker() -> ProductivityTracker:
    """Get global productivity tracker."""
    global _tracker
    if _tracker is None:
        _tracker = ProductivityTracker()
    return _tracker


def get_productivity_analyzer() -> ProductivityAnalyzer:
    """Get productivity analyzer with global tracker."""
    return ProductivityAnalyzer(get_productivity_tracker())
