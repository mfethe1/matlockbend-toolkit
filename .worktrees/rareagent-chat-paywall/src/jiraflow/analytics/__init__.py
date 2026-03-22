"""
Advanced analytics and insights module.

Features:
- Metric tracking and aggregation
- AI-powered insights generation
- Dashboard management with templates
- Report generation in multiple formats
- Chart data preparation for visualizations
"""

from jiraflow.analytics.charts import (
    ChartAxis,
    ChartBuilder,
    ChartData,
    ChartLegend,
    ChartOptions,
    ChartSeries,
    ChartTooltip,
    ChartType,
    bar_chart,
    gauge_chart,
    line_chart,
    pie_chart,
    sparkline,
)
from jiraflow.analytics.dashboard import (
    Dashboard,
    DashboardLayout,
    DashboardManager,
    DashboardWidget,
    LayoutType,
    WidgetConfig,
    WidgetPosition,
    WidgetType,
)
from jiraflow.analytics.engine import AnalyticsEngine, analytics_engine
from jiraflow.analytics.insights import (
    Insight,
    InsightEngine,
    InsightPriority,
    InsightType,
    PredictiveModel,
    insight_engine,
)
from jiraflow.analytics.metrics import (
    Dashboard as MetricsDashboard,
)
from jiraflow.analytics.metrics import (
    DashboardWidget as MetricsDashboardWidget,
)
from jiraflow.analytics.metrics import (
    DeveloperMetrics,
    MetricPoint,
    MetricSeries,
    MetricType,
    TeamMetrics,
    TimeGranularity,
)
from jiraflow.analytics.reports import (
    Report,
    ReportConfig,
    ReportFormat,
    ReportFrequency,
    ReportGenerator,
    ReportSection,
    ReportType,
    ScheduledReport,
)

__all__ = [
    # Engine
    "AnalyticsEngine",
    "analytics_engine",
    # Metrics - Enums
    "MetricType",
    "TimeGranularity",
    # Metrics - Models
    "MetricPoint",
    "MetricSeries",
    "MetricsDashboard",
    "MetricsDashboardWidget",
    "TeamMetrics",
    "DeveloperMetrics",
    # Insights - Enums
    "InsightType",
    "InsightPriority",
    # Insights - Models
    "Insight",
    "PredictiveModel",
    "InsightEngine",
    "insight_engine",
    # Dashboard - Enums
    "WidgetType",
    "LayoutType",
    # Dashboard - Models
    "WidgetPosition",
    "WidgetConfig",
    "DashboardWidget",
    "DashboardLayout",
    "Dashboard",
    "DashboardManager",
    # Reports - Enums
    "ReportType",
    "ReportFormat",
    "ReportFrequency",
    # Reports - Models
    "ReportSection",
    "ReportConfig",
    "Report",
    "ScheduledReport",
    "ReportGenerator",
    # Charts - Enums
    "ChartType",
    # Charts - Models
    "ChartSeries",
    "ChartAxis",
    "ChartLegend",
    "ChartTooltip",
    "ChartOptions",
    "ChartData",
    "ChartBuilder",
    # Charts - Factory Functions
    "line_chart",
    "bar_chart",
    "pie_chart",
    "sparkline",
    "gauge_chart",
]
