# SPDX-License-Identifier: MIT
"""
Dashboard Management

Manages dashboards, widgets, and layouts for analytics visualization.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from jiraflow.analytics.metrics import MetricType, TimeGranularity


class WidgetType(str, Enum):
    """Types of dashboard widgets."""

    METRIC_CARD = "metric_card"  # Single metric with trend
    LINE_CHART = "line_chart"  # Time series
    BAR_CHART = "bar_chart"  # Comparisons
    PIE_CHART = "pie_chart"  # Distribution
    DONUT_CHART = "donut_chart"  # Distribution with center value
    AREA_CHART = "area_chart"  # Stacked time series
    HEATMAP = "heatmap"  # Activity/distribution matrix
    TABLE = "table"  # Tabular data
    LEADERBOARD = "leaderboard"  # Rankings
    PROGRESS = "progress"  # Progress toward goal
    SPARKLINE = "sparkline"  # Mini trend line
    GAUGE = "gauge"  # Value against target
    CALENDAR = "calendar"  # Activity calendar
    KANBAN = "kanban"  # Status distribution
    FUNNEL = "funnel"  # Conversion funnel


class LayoutType(str, Enum):
    """Dashboard layout types."""

    GRID = "grid"  # Free-form grid
    FIXED = "fixed"  # Fixed positions
    RESPONSIVE = "responsive"  # Breakpoint-based
    DASHBOARD = "dashboard"  # Standard dashboard layout


@dataclass
class WidgetPosition:
    """Widget position in grid layout."""

    x: int  # Column
    y: int  # Row
    width: int  # Columns span
    height: int  # Rows span

    def to_dict(self) -> dict[str, int]:
        """Convert to dictionary."""
        return {
            "x": self.x,
            "y": self.y,
            "w": self.width,
            "h": self.height,
        }


@dataclass
class WidgetConfig:
    """Widget configuration."""

    # Data source
    metric_type: MetricType | None = None
    metrics: list[MetricType] = field(default_factory=list)
    query: str | None = None

    # Time range
    time_range: str = "7d"  # 1d, 7d, 30d, 90d, 1y, custom
    granularity: TimeGranularity = TimeGranularity.DAY

    # Display options
    show_trend: bool = True
    show_comparison: bool = True
    comparison_period: str = "previous"  # previous, year_ago

    # Chart options
    chart_type: str | None = None
    colors: list[str] = field(default_factory=list)
    stacked: bool = False

    # Thresholds
    warning_threshold: float | None = None
    critical_threshold: float | None = None

    # Table options
    columns: list[str] = field(default_factory=list)
    sort_by: str | None = None
    sort_order: str = "desc"
    page_size: int = 10

    # Additional options
    options: dict[str, Any] = field(default_factory=dict)


@dataclass
class DashboardWidget:
    """A widget on a dashboard."""

    id: UUID
    title: str
    widget_type: WidgetType
    position: WidgetPosition
    config: WidgetConfig

    # Metadata
    description: str | None = None
    refresh_interval: int = 300  # seconds, 0 for no auto-refresh

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for API response."""
        return {
            "id": str(self.id),
            "title": self.title,
            "widget_type": self.widget_type.value,
            "position": self.position.to_dict(),
            "description": self.description,
            "refresh_interval": self.refresh_interval,
            "config": {
                "metric_type": self.config.metric_type.value if self.config.metric_type else None,
                "time_range": self.config.time_range,
                "show_trend": self.config.show_trend,
                "show_comparison": self.config.show_comparison,
            },
        }


@dataclass
class DashboardLayout:
    """Dashboard layout configuration."""

    layout_type: LayoutType = LayoutType.GRID
    columns: int = 12
    row_height: int = 100
    gap: int = 16
    breakpoints: dict[str, int] = field(
        default_factory=lambda: {
            "lg": 1200,
            "md": 996,
            "sm": 768,
            "xs": 480,
        }
    )


@dataclass
class Dashboard:
    """A dashboard configuration."""

    id: UUID
    name: str
    organization_id: UUID
    created_by: UUID

    # Content
    widgets: list[DashboardWidget] = field(default_factory=list)
    layout: DashboardLayout = field(default_factory=DashboardLayout)

    # Metadata
    description: str | None = None
    is_default: bool = False
    is_shared: bool = False
    shared_with: list[UUID] = field(default_factory=list)

    # Timestamps
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def add_widget(self, widget: DashboardWidget) -> None:
        """Add a widget to the dashboard."""
        self.widgets.append(widget)
        self.updated_at = datetime.now(UTC)

    def remove_widget(self, widget_id: UUID) -> bool:
        """Remove a widget from the dashboard."""
        initial_count = len(self.widgets)
        self.widgets = [w for w in self.widgets if w.id != widget_id]
        if len(self.widgets) < initial_count:
            self.updated_at = datetime.now(UTC)
            return True
        return False

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for API response."""
        return {
            "id": str(self.id),
            "name": self.name,
            "description": self.description,
            "is_default": self.is_default,
            "is_shared": self.is_shared,
            "widgets": [w.to_dict() for w in self.widgets],
            "layout": {
                "type": self.layout.layout_type.value,
                "columns": self.layout.columns,
                "row_height": self.layout.row_height,
            },
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }


class DashboardManager:
    """
    Manages dashboard creation, storage, and retrieval.

    Features:
    - CRUD operations
    - Template dashboards
    - Widget library
    - Layout management
    """

    def __init__(self) -> None:
        self._dashboards: dict[UUID, Dashboard] = {}
        self._templates: dict[str, Dashboard] = {}
        self._initialize_templates()

    def create_dashboard(
        self,
        name: str,
        organization_id: UUID,
        created_by: UUID,
        description: str | None = None,
        template: str | None = None,
    ) -> Dashboard:
        """Create a new dashboard."""
        dashboard_id = uuid4()

        dashboard = Dashboard(
            id=dashboard_id,
            name=name,
            organization_id=organization_id,
            created_by=created_by,
            description=description,
        )

        # Apply template if specified
        if template and template in self._templates:
            template_dashboard = self._templates[template]
            dashboard.widgets = [
                DashboardWidget(
                    id=uuid4(),
                    title=w.title,
                    widget_type=w.widget_type,
                    position=w.position,
                    config=w.config,
                    description=w.description,
                )
                for w in template_dashboard.widgets
            ]
            dashboard.layout = template_dashboard.layout

        self._dashboards[dashboard_id] = dashboard
        return dashboard

    def get_dashboard(self, dashboard_id: UUID) -> Dashboard | None:
        """Get a dashboard by ID."""
        return self._dashboards.get(dashboard_id)

    def list_dashboards(
        self,
        organization_id: UUID,
        user_id: UUID | None = None,
    ) -> list[Dashboard]:
        """List dashboards for an organization."""
        dashboards = []
        for dashboard in self._dashboards.values():
            if dashboard.organization_id != organization_id:
                continue

            # Check access
            if dashboard.is_shared or dashboard.created_by == user_id:
                dashboards.append(dashboard)
            elif user_id and user_id in dashboard.shared_with:
                dashboards.append(dashboard)

        return dashboards

    def update_dashboard(
        self,
        dashboard_id: UUID,
        name: str | None = None,
        description: str | None = None,
        is_shared: bool | None = None,
    ) -> Dashboard | None:
        """Update dashboard properties."""
        dashboard = self._dashboards.get(dashboard_id)
        if not dashboard:
            return None

        if name is not None:
            dashboard.name = name
        if description is not None:
            dashboard.description = description
        if is_shared is not None:
            dashboard.is_shared = is_shared

        dashboard.updated_at = datetime.now(UTC)
        return dashboard

    def delete_dashboard(self, dashboard_id: UUID) -> bool:
        """Delete a dashboard."""
        if dashboard_id in self._dashboards:
            del self._dashboards[dashboard_id]
            return True
        return False

    def add_widget(
        self,
        dashboard_id: UUID,
        title: str,
        widget_type: WidgetType,
        position: WidgetPosition,
        config: WidgetConfig,
    ) -> DashboardWidget | None:
        """Add a widget to a dashboard."""
        dashboard = self._dashboards.get(dashboard_id)
        if not dashboard:
            return None

        widget = DashboardWidget(
            id=uuid4(),
            title=title,
            widget_type=widget_type,
            position=position,
            config=config,
        )

        dashboard.add_widget(widget)
        return widget

    def get_templates(self) -> list[dict[str, Any]]:
        """Get available dashboard templates."""
        return [
            {
                "name": name,
                "description": d.description,
                "widget_count": len(d.widgets),
            }
            for name, d in self._templates.items()
        ]

    def _initialize_templates(self) -> None:
        """Initialize default dashboard templates."""
        # Executive Overview template
        self._templates["executive"] = self._create_executive_template()

        # Team Performance template
        self._templates["team_performance"] = self._create_team_template()

        # Engineering Metrics template
        self._templates["engineering"] = self._create_engineering_template()

        # Support/Triage template
        self._templates["support"] = self._create_support_template()

    def _create_executive_template(self) -> Dashboard:
        """Create executive overview dashboard template."""
        return Dashboard(
            id=uuid4(),
            name="Executive Overview",
            organization_id=UUID(int=0),
            created_by=UUID(int=0),
            description="High-level metrics for leadership",
            widgets=[
                DashboardWidget(
                    id=uuid4(),
                    title="Tickets Resolved",
                    widget_type=WidgetType.METRIC_CARD,
                    position=WidgetPosition(0, 0, 3, 2),
                    config=WidgetConfig(metric_type=MetricType.TICKETS_RESOLVED),
                ),
                DashboardWidget(
                    id=uuid4(),
                    title="Automation Rate",
                    widget_type=WidgetType.GAUGE,
                    position=WidgetPosition(3, 0, 3, 2),
                    config=WidgetConfig(metric_type=MetricType.AUTOMATION_SUCCESS_RATE),
                ),
                DashboardWidget(
                    id=uuid4(),
                    title="Team Velocity",
                    widget_type=WidgetType.METRIC_CARD,
                    position=WidgetPosition(6, 0, 3, 2),
                    config=WidgetConfig(metric_type=MetricType.TEAM_VELOCITY),
                ),
                DashboardWidget(
                    id=uuid4(),
                    title="Quality Score",
                    widget_type=WidgetType.GAUGE,
                    position=WidgetPosition(9, 0, 3, 2),
                    config=WidgetConfig(metric_type=MetricType.TRIAGE_ACCURACY),
                ),
                DashboardWidget(
                    id=uuid4(),
                    title="Resolution Trend",
                    widget_type=WidgetType.LINE_CHART,
                    position=WidgetPosition(0, 2, 6, 3),
                    config=WidgetConfig(
                        metric_type=MetricType.TICKETS_RESOLVED,
                        time_range="30d",
                    ),
                ),
                DashboardWidget(
                    id=uuid4(),
                    title="Ticket Distribution",
                    widget_type=WidgetType.PIE_CHART,
                    position=WidgetPosition(6, 2, 6, 3),
                    config=WidgetConfig(),
                ),
            ],
        )

    def _create_team_template(self) -> Dashboard:
        """Create team performance dashboard template."""
        return Dashboard(
            id=uuid4(),
            name="Team Performance",
            organization_id=UUID(int=0),
            created_by=UUID(int=0),
            description="Track team productivity and quality",
            widgets=[
                DashboardWidget(
                    id=uuid4(),
                    title="Sprint Velocity",
                    widget_type=WidgetType.LINE_CHART,
                    position=WidgetPosition(0, 0, 6, 3),
                    config=WidgetConfig(metric_type=MetricType.TEAM_VELOCITY),
                ),
                DashboardWidget(
                    id=uuid4(),
                    title="Burndown",
                    widget_type=WidgetType.AREA_CHART,
                    position=WidgetPosition(6, 0, 6, 3),
                    config=WidgetConfig(metric_type=MetricType.BURNDOWN_RATE),
                ),
                DashboardWidget(
                    id=uuid4(),
                    title="Team Leaderboard",
                    widget_type=WidgetType.LEADERBOARD,
                    position=WidgetPosition(0, 3, 6, 4),
                    config=WidgetConfig(),
                ),
                DashboardWidget(
                    id=uuid4(),
                    title="Activity Heatmap",
                    widget_type=WidgetType.HEATMAP,
                    position=WidgetPosition(6, 3, 6, 4),
                    config=WidgetConfig(),
                ),
            ],
        )

    def _create_engineering_template(self) -> Dashboard:
        """Create engineering metrics dashboard template."""
        return Dashboard(
            id=uuid4(),
            name="Engineering Metrics",
            organization_id=UUID(int=0),
            created_by=UUID(int=0),
            description="Detailed engineering productivity metrics",
            widgets=[
                DashboardWidget(
                    id=uuid4(),
                    title="PR Merge Rate",
                    widget_type=WidgetType.GAUGE,
                    position=WidgetPosition(0, 0, 4, 2),
                    config=WidgetConfig(metric_type=MetricType.PR_MERGE_RATE),
                ),
                DashboardWidget(
                    id=uuid4(),
                    title="Avg Time to Merge",
                    widget_type=WidgetType.METRIC_CARD,
                    position=WidgetPosition(4, 0, 4, 2),
                    config=WidgetConfig(),
                ),
                DashboardWidget(
                    id=uuid4(),
                    title="Agent Success Rate",
                    widget_type=WidgetType.GAUGE,
                    position=WidgetPosition(8, 0, 4, 2),
                    config=WidgetConfig(metric_type=MetricType.AGENT_SUCCESS_RATE),
                ),
                DashboardWidget(
                    id=uuid4(),
                    title="Code Quality Trend",
                    widget_type=WidgetType.LINE_CHART,
                    position=WidgetPosition(0, 2, 12, 3),
                    config=WidgetConfig(),
                ),
            ],
        )

    def _create_support_template(self) -> Dashboard:
        """Create support/triage dashboard template."""
        return Dashboard(
            id=uuid4(),
            name="Support & Triage",
            organization_id=UUID(int=0),
            created_by=UUID(int=0),
            description="Support ticket and triage metrics",
            widgets=[
                DashboardWidget(
                    id=uuid4(),
                    title="Tickets Created",
                    widget_type=WidgetType.METRIC_CARD,
                    position=WidgetPosition(0, 0, 3, 2),
                    config=WidgetConfig(metric_type=MetricType.TICKETS_CREATED),
                ),
                DashboardWidget(
                    id=uuid4(),
                    title="Tickets Triaged",
                    widget_type=WidgetType.METRIC_CARD,
                    position=WidgetPosition(3, 0, 3, 2),
                    config=WidgetConfig(metric_type=MetricType.TICKETS_TRIAGED),
                ),
                DashboardWidget(
                    id=uuid4(),
                    title="Triage Accuracy",
                    widget_type=WidgetType.GAUGE,
                    position=WidgetPosition(6, 0, 3, 2),
                    config=WidgetConfig(metric_type=MetricType.TRIAGE_ACCURACY),
                ),
                DashboardWidget(
                    id=uuid4(),
                    title="Avg Response Time",
                    widget_type=WidgetType.METRIC_CARD,
                    position=WidgetPosition(9, 0, 3, 2),
                    config=WidgetConfig(metric_type=MetricType.TIME_TO_FIRST_RESPONSE),
                ),
                DashboardWidget(
                    id=uuid4(),
                    title="Ticket Funnel",
                    widget_type=WidgetType.FUNNEL,
                    position=WidgetPosition(0, 2, 6, 4),
                    config=WidgetConfig(),
                ),
                DashboardWidget(
                    id=uuid4(),
                    title="Status Distribution",
                    widget_type=WidgetType.KANBAN,
                    position=WidgetPosition(6, 2, 6, 4),
                    config=WidgetConfig(),
                ),
            ],
        )


# Widget library for quick creation
WIDGET_PRESETS = {
    "tickets_resolved": {
        "title": "Tickets Resolved",
        "widget_type": WidgetType.METRIC_CARD,
        "config": WidgetConfig(metric_type=MetricType.TICKETS_RESOLVED),
    },
    "automation_rate": {
        "title": "Automation Rate",
        "widget_type": WidgetType.GAUGE,
        "config": WidgetConfig(metric_type=MetricType.AUTOMATION_SUCCESS_RATE),
    },
    "velocity_chart": {
        "title": "Team Velocity",
        "widget_type": WidgetType.LINE_CHART,
        "config": WidgetConfig(
            metric_type=MetricType.TEAM_VELOCITY,
            time_range="90d",
            granularity=TimeGranularity.WEEK,
        ),
    },
    "resolution_time": {
        "title": "Avg Resolution Time",
        "widget_type": WidgetType.METRIC_CARD,
        "config": WidgetConfig(metric_type=MetricType.TIME_TO_RESOLUTION),
    },
}
