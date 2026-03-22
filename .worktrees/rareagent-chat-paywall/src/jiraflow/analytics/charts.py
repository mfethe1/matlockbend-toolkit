# SPDX-License-Identifier: MIT
"""
Chart Data Builder

Prepares data for chart visualization.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from jiraflow.analytics.metrics import MetricSeries


class ChartType(str, Enum):
    """Types of charts."""

    LINE = "line"
    BAR = "bar"
    PIE = "pie"
    DONUT = "donut"
    AREA = "area"
    STACKED_BAR = "stacked_bar"
    STACKED_AREA = "stacked_area"
    SCATTER = "scatter"
    BUBBLE = "bubble"
    RADAR = "radar"
    POLAR = "polar"
    HEATMAP = "heatmap"
    TREEMAP = "treemap"
    FUNNEL = "funnel"
    GAUGE = "gauge"
    SPARKLINE = "sparkline"
    CANDLESTICK = "candlestick"


@dataclass
class ChartSeries:
    """A data series for charts."""

    name: str
    data: list[float | int | None]
    color: str | None = None
    type: str | None = None  # For mixed charts
    y_axis: int = 0  # For multi-axis charts

    # Optional styling
    fill: bool = False
    dash: list[int] | None = None  # Dash pattern for lines
    point_style: str | None = None  # circle, rect, triangle, etc.

    def to_dict(self) -> dict[str, Any]:
        """Convert to Chart.js-compatible format."""
        result: dict[str, Any] = {
            "label": self.name,
            "data": self.data,
        }

        if self.color:
            result["borderColor"] = self.color
            result["backgroundColor"] = f"{self.color}40" if self.fill else self.color

        if self.fill:
            result["fill"] = True

        if self.type:
            result["type"] = self.type

        if self.y_axis > 0:
            result["yAxisID"] = f"y{self.y_axis}"

        return result


@dataclass
class ChartAxis:
    """Chart axis configuration."""

    title: str | None = None
    min: float | None = None
    max: float | None = None
    type: str = "linear"  # linear, logarithmic, category, time
    display: bool = True
    grid: bool = True
    position: str = "left"  # left, right, top, bottom


@dataclass
class ChartLegend:
    """Chart legend configuration."""

    display: bool = True
    position: str = "top"  # top, bottom, left, right
    align: str = "center"  # start, center, end


@dataclass
class ChartTooltip:
    """Chart tooltip configuration."""

    enabled: bool = True
    mode: str = "index"  # point, index, dataset, nearest
    intersect: bool = False


@dataclass
class ChartOptions:
    """Chart configuration options."""

    title: str | None = None
    subtitle: str | None = None
    responsive: bool = True
    maintain_aspect_ratio: bool = True
    aspect_ratio: float = 2.0

    # Axes
    x_axis: ChartAxis = field(default_factory=ChartAxis)
    y_axis: ChartAxis = field(default_factory=ChartAxis)
    secondary_y_axis: ChartAxis | None = None

    # Elements
    legend: ChartLegend = field(default_factory=ChartLegend)
    tooltip: ChartTooltip = field(default_factory=ChartTooltip)

    # Animation
    animation: bool = True
    animation_duration: int = 750

    # Interaction
    hover_mode: str = "nearest"
    hover_intersect: bool = True

    def to_dict(self) -> dict[str, Any]:
        """Convert to Chart.js options format."""
        options: dict[str, Any] = {
            "responsive": self.responsive,
            "maintainAspectRatio": self.maintain_aspect_ratio,
            "aspectRatio": self.aspect_ratio,
            "plugins": {
                "legend": {
                    "display": self.legend.display,
                    "position": self.legend.position,
                },
                "tooltip": {
                    "enabled": self.tooltip.enabled,
                    "mode": self.tooltip.mode,
                    "intersect": self.tooltip.intersect,
                },
            },
            "interaction": {
                "mode": self.hover_mode,
                "intersect": self.hover_intersect,
            },
        }

        if self.title:
            options["plugins"]["title"] = {
                "display": True,
                "text": self.title,
            }

        if not self.animation:
            options["animation"] = False
        else:
            options["animation"] = {"duration": self.animation_duration}

        # Scales
        options["scales"] = {
            "x": {
                "display": self.x_axis.display,
                "type": self.x_axis.type,
                "grid": {"display": self.x_axis.grid},
            },
            "y": {
                "display": self.y_axis.display,
                "type": self.y_axis.type,
                "position": self.y_axis.position,
                "grid": {"display": self.y_axis.grid},
            },
        }

        if self.x_axis.title:
            options["scales"]["x"]["title"] = {
                "display": True,
                "text": self.x_axis.title,
            }

        if self.y_axis.title:
            options["scales"]["y"]["title"] = {
                "display": True,
                "text": self.y_axis.title,
            }

        if self.secondary_y_axis:
            options["scales"]["y1"] = {
                "display": self.secondary_y_axis.display,
                "type": self.secondary_y_axis.type,
                "position": self.secondary_y_axis.position,
                "grid": {"display": False},
            }

        return options


@dataclass
class ChartData:
    """Complete chart data structure."""

    chart_type: ChartType
    labels: list[str]
    series: list[ChartSeries]
    options: ChartOptions = field(default_factory=ChartOptions)

    # Metadata
    title: str | None = None
    description: str | None = None

    def to_chartjs(self) -> dict[str, Any]:
        """Convert to Chart.js format."""
        return {
            "type": self.chart_type.value,
            "data": {
                "labels": self.labels,
                "datasets": [s.to_dict() for s in self.series],
            },
            "options": self.options.to_dict(),
        }

    def to_echarts(self) -> dict[str, Any]:
        """Convert to ECharts format."""
        option: dict[str, Any] = {
            "tooltip": {"trigger": "axis"},
            "legend": {
                "data": [s.name for s in self.series],
            },
            "xAxis": {
                "type": "category",
                "data": self.labels,
            },
            "yAxis": {
                "type": "value",
            },
            "series": [
                {
                    "name": s.name,
                    "type": self._map_echarts_type(self.chart_type),
                    "data": s.data,
                    "itemStyle": {"color": s.color} if s.color else {},
                }
                for s in self.series
            ],
        }

        if self.title:
            option["title"] = {"text": self.title}

        return option

    def to_plotly(self) -> dict[str, Any]:
        """Convert to Plotly format."""
        traces = []

        for s in self.series:
            trace: dict[str, Any] = {
                "name": s.name,
                "x": self.labels,
                "y": s.data,
                "type": self._map_plotly_type(self.chart_type),
            }

            if s.color:
                if self.chart_type in (ChartType.BAR, ChartType.PIE):
                    trace["marker"] = {"color": s.color}
                else:
                    trace["line"] = {"color": s.color}

            traces.append(trace)

        layout: dict[str, Any] = {
            "showlegend": self.options.legend.display,
            "hovermode": "closest",
        }

        if self.title:
            layout["title"] = self.title

        return {
            "data": traces,
            "layout": layout,
        }

    def _map_echarts_type(self, chart_type: ChartType) -> str:
        """Map to ECharts series type."""
        mapping = {
            ChartType.LINE: "line",
            ChartType.BAR: "bar",
            ChartType.PIE: "pie",
            ChartType.AREA: "line",  # with areaStyle
            ChartType.SCATTER: "scatter",
            ChartType.RADAR: "radar",
            ChartType.HEATMAP: "heatmap",
            ChartType.FUNNEL: "funnel",
            ChartType.GAUGE: "gauge",
        }
        return mapping.get(chart_type, "line")

    def _map_plotly_type(self, chart_type: ChartType) -> str:
        """Map to Plotly trace type."""
        mapping = {
            ChartType.LINE: "scatter",
            ChartType.BAR: "bar",
            ChartType.PIE: "pie",
            ChartType.AREA: "scatter",  # with fill
            ChartType.SCATTER: "scatter",
            ChartType.HEATMAP: "heatmap",
            ChartType.FUNNEL: "funnel",
        }
        return mapping.get(chart_type, "scatter")


class ChartBuilder:
    """
    Builder for creating chart data.

    Features:
    - Fluent API for building charts
    - Multiple output formats
    - Automatic color schemes
    - Time series support
    """

    # Default color palette
    DEFAULT_COLORS = [
        "#3b82f6",  # Blue
        "#10b981",  # Green
        "#f59e0b",  # Amber
        "#ef4444",  # Red
        "#8b5cf6",  # Purple
        "#ec4899",  # Pink
        "#06b6d4",  # Cyan
        "#f97316",  # Orange
    ]

    def __init__(self) -> None:
        self._chart_type = ChartType.LINE
        self._labels: list[str] = []
        self._series: list[ChartSeries] = []
        self._options = ChartOptions()
        self._title: str | None = None
        self._color_index = 0

    def type(self, chart_type: ChartType) -> ChartBuilder:
        """Set chart type."""
        self._chart_type = chart_type
        return self

    def title(self, title: str) -> ChartBuilder:
        """Set chart title."""
        self._title = title
        self._options.title = title
        return self

    def labels(self, labels: list[str]) -> ChartBuilder:
        """Set x-axis labels."""
        self._labels = labels
        return self

    def add_series(
        self,
        name: str,
        data: list[float | int | None],
        color: str | None = None,
        **kwargs: Any,
    ) -> ChartBuilder:
        """Add a data series."""
        if not color:
            color = self.DEFAULT_COLORS[self._color_index % len(self.DEFAULT_COLORS)]
            self._color_index += 1

        series = ChartSeries(
            name=name,
            data=data,
            color=color,
            **kwargs,
        )
        self._series.append(series)
        return self

    def from_metric_series(
        self,
        metric_series: MetricSeries,
        name: str | None = None,
    ) -> ChartBuilder:
        """Build from MetricSeries."""
        self._labels = [p.timestamp.strftime("%Y-%m-%d") for p in metric_series.data_points]
        self.add_series(
            name=name or metric_series.metric_type.value,
            data=[p.value for p in metric_series.data_points],
        )
        return self

    def options(self, **kwargs: Any) -> ChartBuilder:
        """Set chart options."""
        for key, value in kwargs.items():
            if hasattr(self._options, key):
                setattr(self._options, key, value)
        return self

    def x_axis(self, **kwargs: Any) -> ChartBuilder:
        """Configure x-axis."""
        for key, value in kwargs.items():
            if hasattr(self._options.x_axis, key):
                setattr(self._options.x_axis, key, value)
        return self

    def y_axis(self, **kwargs: Any) -> ChartBuilder:
        """Configure y-axis."""
        for key, value in kwargs.items():
            if hasattr(self._options.y_axis, key):
                setattr(self._options.y_axis, key, value)
        return self

    def legend(self, **kwargs: Any) -> ChartBuilder:
        """Configure legend."""
        for key, value in kwargs.items():
            if hasattr(self._options.legend, key):
                setattr(self._options.legend, key, value)
        return self

    def build(self) -> ChartData:
        """Build the chart data."""
        return ChartData(
            chart_type=self._chart_type,
            labels=self._labels,
            series=self._series,
            options=self._options,
            title=self._title,
        )

    def reset(self) -> ChartBuilder:
        """Reset builder to initial state."""
        self._chart_type = ChartType.LINE
        self._labels = []
        self._series = []
        self._options = ChartOptions()
        self._title = None
        self._color_index = 0
        return self


# Convenience functions for quick chart creation


def line_chart(
    labels: list[str],
    series: dict[str, list[float]],
    title: str | None = None,
) -> ChartData:
    """Create a simple line chart."""
    builder = ChartBuilder().type(ChartType.LINE).labels(labels)

    if title:
        builder.title(title)

    for name, data in series.items():
        builder.add_series(name, data)

    return builder.build()


def bar_chart(
    labels: list[str],
    series: dict[str, list[float]],
    title: str | None = None,
    stacked: bool = False,
) -> ChartData:
    """Create a simple bar chart."""
    chart_type = ChartType.STACKED_BAR if stacked else ChartType.BAR
    builder = ChartBuilder().type(chart_type).labels(labels)

    if title:
        builder.title(title)

    for name, data in series.items():
        builder.add_series(name, data)

    return builder.build()


def pie_chart(
    labels: list[str],
    data: list[float],
    title: str | None = None,
    donut: bool = False,
) -> ChartData:
    """Create a pie or donut chart."""
    chart_type = ChartType.DONUT if donut else ChartType.PIE
    builder = ChartBuilder().type(chart_type).labels(labels)

    if title:
        builder.title(title)

    builder.add_series("Data", data)

    chart = builder.build()
    chart.options.legend.position = "right"

    return chart


def sparkline(
    data: list[float],
    color: str | None = None,
) -> ChartData:
    """Create a sparkline chart."""
    builder = ChartBuilder().type(ChartType.SPARKLINE).labels([str(i) for i in range(len(data))])

    builder.add_series("", data, color=color)

    chart = builder.build()
    chart.options.legend.display = False
    chart.options.x_axis.display = False
    chart.options.y_axis.display = False
    chart.options.maintain_aspect_ratio = False

    return chart


def gauge_chart(
    value: float,
    max_value: float = 100,
    title: str | None = None,
    thresholds: dict[str, tuple[float, str]] | None = None,
) -> ChartData:
    """Create a gauge chart."""
    builder = ChartBuilder().type(ChartType.GAUGE).labels([""])

    if title:
        builder.title(title)

    builder.add_series("Value", [value])

    chart = builder.build()
    chart.options.y_axis.max = max_value

    return chart
