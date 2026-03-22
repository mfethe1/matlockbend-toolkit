"""
Analytics metrics definitions and data structures.
"""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class MetricType(str, Enum):
    """Types of metrics tracked."""

    # Ticket metrics
    TICKETS_CREATED = "tickets_created"
    TICKETS_RESOLVED = "tickets_resolved"
    TICKETS_TRIAGED = "tickets_triaged"
    TICKETS_AUTOMATED = "tickets_automated"

    # Time metrics
    TIME_TO_TRIAGE = "time_to_triage"
    TIME_TO_FIRST_RESPONSE = "time_to_first_response"
    TIME_TO_RESOLUTION = "time_to_resolution"
    TIME_IN_PROGRESS = "time_in_progress"

    # Quality metrics
    TRIAGE_ACCURACY = "triage_accuracy"
    AUTOMATION_SUCCESS_RATE = "automation_success_rate"
    PR_MERGE_RATE = "pr_merge_rate"
    REOPEN_RATE = "reopen_rate"

    # Agent metrics
    AGENT_TASKS_COMPLETED = "agent_tasks_completed"
    AGENT_SUCCESS_RATE = "agent_success_rate"
    AGENT_AVERAGE_TIME = "agent_average_time"

    # Team metrics
    DEVELOPER_PRODUCTIVITY = "developer_productivity"
    TEAM_VELOCITY = "team_velocity"
    BURNDOWN_RATE = "burndown_rate"


class TimeGranularity(str, Enum):
    """Time granularity for aggregations."""

    HOUR = "hour"
    DAY = "day"
    WEEK = "week"
    MONTH = "month"
    QUARTER = "quarter"


class MetricPoint(BaseModel):
    """Single data point in a metric series."""

    timestamp: datetime
    value: float
    metadata: dict[str, Any] = Field(default_factory=dict)


class MetricSeries(BaseModel):
    """Time series of metric data."""

    metric_type: MetricType
    granularity: TimeGranularity
    start_date: datetime
    end_date: datetime
    data_points: list[MetricPoint]
    aggregation: str = "sum"  # sum, avg, min, max, count

    @property
    def total(self) -> float:
        """Get total/sum of all values."""
        return sum(p.value for p in self.data_points)

    @property
    def average(self) -> float:
        """Get average value."""
        if not self.data_points:
            return 0.0
        return self.total / len(self.data_points)

    @property
    def trend(self) -> float:
        """Calculate trend (change from first to last half)."""
        if len(self.data_points) < 2:
            return 0.0

        mid = len(self.data_points) // 2
        first_half = sum(p.value for p in self.data_points[:mid])
        second_half = sum(p.value for p in self.data_points[mid:])

        if first_half == 0:
            return 100.0 if second_half > 0 else 0.0

        return ((second_half - first_half) / first_half) * 100


class DashboardWidget(BaseModel):
    """Dashboard widget configuration."""

    id: str
    title: str
    widget_type: str  # metric, chart, table, heatmap
    metric_type: MetricType | None = None
    config: dict[str, Any] = Field(default_factory=dict)
    position: dict[str, int] = Field(default_factory=dict)  # x, y, w, h


class Dashboard(BaseModel):
    """Dashboard configuration with widgets."""

    id: str
    name: str
    description: str = ""
    widgets: list[DashboardWidget]
    is_default: bool = False
    created_at: datetime
    updated_at: datetime


class TeamMetrics(BaseModel):
    """Aggregated team performance metrics."""

    team_id: str
    team_name: str
    period_start: datetime
    period_end: datetime

    # Productivity
    tickets_completed: int = 0
    story_points_completed: float = 0.0
    velocity: float = 0.0  # points per sprint

    # Quality
    bug_rate: float = 0.0
    reopen_rate: float = 0.0
    automation_rate: float = 0.0

    # Efficiency
    avg_cycle_time_hours: float = 0.0
    avg_lead_time_hours: float = 0.0
    throughput: float = 0.0  # tickets per day


class DeveloperMetrics(BaseModel):
    """Individual developer performance metrics."""

    developer_id: str
    developer_name: str
    period_start: datetime
    period_end: datetime

    # Volume
    tickets_completed: int = 0
    prs_created: int = 0
    prs_merged: int = 0
    code_reviews: int = 0

    # Quality
    pr_merge_rate: float = 0.0
    avg_pr_review_time_hours: float = 0.0
    bug_introduction_rate: float = 0.0

    # AI collaboration
    ai_assisted_tickets: int = 0
    ai_assist_acceptance_rate: float = 0.0
