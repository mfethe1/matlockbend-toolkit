# SPDX-License-Identifier: MIT
"""
Report Generation

Generates formatted reports from analytics data.
"""

from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from jiraflow.analytics.metrics import MetricType, TimeGranularity


class ReportType(str, Enum):
    """Types of reports."""

    EXECUTIVE_SUMMARY = "executive_summary"
    TEAM_PERFORMANCE = "team_performance"
    DEVELOPER_ACTIVITY = "developer_activity"
    TICKET_ANALYSIS = "ticket_analysis"
    QUALITY_METRICS = "quality_metrics"
    AI_IMPACT = "ai_impact"
    CUSTOM = "custom"


class ReportFormat(str, Enum):
    """Report output formats."""

    JSON = "json"
    CSV = "csv"
    PDF = "pdf"
    HTML = "html"
    MARKDOWN = "markdown"
    EXCEL = "excel"


class ReportFrequency(str, Enum):
    """Scheduled report frequency."""

    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"


@dataclass
class ReportSection:
    """A section in a report."""

    title: str
    content_type: str  # "text", "table", "chart", "metric"
    data: Any
    description: str | None = None


@dataclass
class ReportConfig:
    """Configuration for report generation."""

    # Time range
    start_date: datetime | None = None
    end_date: datetime | None = None
    time_range: str = "30d"  # 7d, 30d, 90d, 1y, custom

    # Filters
    team_ids: list[str] = field(default_factory=list)
    project_ids: list[str] = field(default_factory=list)
    user_ids: list[str] = field(default_factory=list)

    # Metrics to include
    metrics: list[MetricType] = field(default_factory=list)
    granularity: TimeGranularity = TimeGranularity.DAY

    # Display options
    include_charts: bool = True
    include_comparisons: bool = True
    comparison_period: str = "previous"  # previous, year_ago

    # Custom sections
    custom_sections: list[str] = field(default_factory=list)


@dataclass
class Report:
    """A generated report."""

    id: UUID
    report_type: ReportType
    title: str
    organization_id: UUID
    generated_at: datetime
    generated_by: UUID | None

    # Content
    sections: list[ReportSection] = field(default_factory=list)

    # Configuration used
    config: ReportConfig | None = None

    # Time period
    period_start: datetime | None = None
    period_end: datetime | None = None

    # Metadata
    description: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": str(self.id),
            "report_type": self.report_type.value,
            "title": self.title,
            "generated_at": self.generated_at.isoformat(),
            "period_start": self.period_start.isoformat() if self.period_start else None,
            "period_end": self.period_end.isoformat() if self.period_end else None,
            "sections": [
                {
                    "title": s.title,
                    "content_type": s.content_type,
                    "data": s.data,
                }
                for s in self.sections
            ],
        }


@dataclass
class ScheduledReport:
    """A scheduled report configuration."""

    id: UUID
    name: str
    report_type: ReportType
    organization_id: UUID
    created_by: UUID

    # Schedule
    frequency: ReportFrequency
    day_of_week: int | None = None  # 0-6, Monday=0
    day_of_month: int | None = None  # 1-31
    time_of_day: str = "09:00"  # HH:MM

    # Configuration
    config: ReportConfig | None = None
    output_format: ReportFormat = ReportFormat.PDF

    # Distribution
    recipients: list[str] = field(default_factory=list)  # Email addresses
    webhook_url: str | None = None

    # Status
    is_active: bool = True
    last_run: datetime | None = None
    next_run: datetime | None = None


class ReportGenerator:
    """
    Generates analytics reports.

    Features:
    - Multiple report types
    - Various output formats
    - Scheduled reports
    - Custom report builder
    """

    def __init__(self) -> None:
        self._reports: dict[UUID, Report] = {}
        self._scheduled: dict[UUID, ScheduledReport] = {}

    async def generate(
        self,
        report_type: ReportType,
        organization_id: UUID,
        config: ReportConfig | None = None,
        generated_by: UUID | None = None,
    ) -> Report:
        """Generate a report."""
        config = config or ReportConfig()

        # Calculate time range
        period_end = config.end_date or datetime.now(UTC)
        period_start = config.start_date or self._calculate_start_date(
            period_end,
            config.time_range,
        )

        report = Report(
            id=uuid4(),
            report_type=report_type,
            title=self._get_report_title(report_type),
            organization_id=organization_id,
            generated_at=datetime.now(UTC),
            generated_by=generated_by,
            config=config,
            period_start=period_start,
            period_end=period_end,
        )

        # Generate sections based on report type
        if report_type == ReportType.EXECUTIVE_SUMMARY:
            report.sections = await self._generate_executive_sections(
                organization_id,
                period_start,
                period_end,
                config,
            )
        elif report_type == ReportType.TEAM_PERFORMANCE:
            report.sections = await self._generate_team_sections(
                organization_id,
                period_start,
                period_end,
                config,
            )
        elif report_type == ReportType.DEVELOPER_ACTIVITY:
            report.sections = await self._generate_developer_sections(
                organization_id,
                period_start,
                period_end,
                config,
            )
        elif report_type == ReportType.TICKET_ANALYSIS:
            report.sections = await self._generate_ticket_sections(
                organization_id,
                period_start,
                period_end,
                config,
            )
        elif report_type == ReportType.QUALITY_METRICS:
            report.sections = await self._generate_quality_sections(
                organization_id,
                period_start,
                period_end,
                config,
            )
        elif report_type == ReportType.AI_IMPACT:
            report.sections = await self._generate_ai_impact_sections(
                organization_id,
                period_start,
                period_end,
                config,
            )
        else:
            report.sections = await self._generate_custom_sections(
                organization_id,
                period_start,
                period_end,
                config,
            )

        self._reports[report.id] = report
        return report

    async def export(
        self,
        report: Report,
        output_format: ReportFormat,
    ) -> str | bytes:
        """Export report to specified format."""
        if output_format == ReportFormat.JSON:
            return self._export_json(report)
        elif output_format == ReportFormat.CSV:
            return self._export_csv(report)
        elif output_format == ReportFormat.MARKDOWN:
            return self._export_markdown(report)
        elif output_format == ReportFormat.HTML:
            return self._export_html(report)
        elif output_format == ReportFormat.PDF:
            return await self._export_pdf(report)
        else:
            return self._export_json(report)

    def schedule_report(
        self,
        name: str,
        report_type: ReportType,
        organization_id: UUID,
        created_by: UUID,
        frequency: ReportFrequency,
        config: ReportConfig | None = None,
        recipients: list[str] | None = None,
    ) -> ScheduledReport:
        """Schedule a recurring report."""
        scheduled = ScheduledReport(
            id=uuid4(),
            name=name,
            report_type=report_type,
            organization_id=organization_id,
            created_by=created_by,
            frequency=frequency,
            config=config,
            recipients=recipients or [],
        )

        self._scheduled[scheduled.id] = scheduled
        return scheduled

    def _get_report_title(self, report_type: ReportType) -> str:
        """Get default title for report type."""
        titles = {
            ReportType.EXECUTIVE_SUMMARY: "Executive Summary Report",
            ReportType.TEAM_PERFORMANCE: "Team Performance Report",
            ReportType.DEVELOPER_ACTIVITY: "Developer Activity Report",
            ReportType.TICKET_ANALYSIS: "Ticket Analysis Report",
            ReportType.QUALITY_METRICS: "Quality Metrics Report",
            ReportType.AI_IMPACT: "AI Impact Report",
            ReportType.CUSTOM: "Custom Report",
        }
        return titles.get(report_type, "Analytics Report")

    def _calculate_start_date(
        self,
        end_date: datetime,
        time_range: str,
    ) -> datetime:
        """Calculate start date from time range string."""
        from datetime import timedelta

        days_map = {
            "1d": 1,
            "7d": 7,
            "30d": 30,
            "90d": 90,
            "1y": 365,
        }

        days = days_map.get(time_range, 30)
        return end_date - timedelta(days=days)

    async def _generate_executive_sections(
        self,
        organization_id: UUID,
        start: datetime,
        end: datetime,
        config: ReportConfig,
    ) -> list[ReportSection]:
        """Generate executive summary sections."""
        return [
            ReportSection(
                title="Overview",
                content_type="text",
                data=f"Report period: {start.date()} to {end.date()}",
            ),
            ReportSection(
                title="Key Metrics",
                content_type="metric",
                data={
                    "tickets_resolved": {"value": 0, "trend": "+0%"},
                    "automation_rate": {"value": "0%", "trend": "+0%"},
                    "team_velocity": {"value": 0, "trend": "+0%"},
                    "quality_score": {"value": "0%", "trend": "+0%"},
                },
            ),
            ReportSection(
                title="Resolution Trend",
                content_type="chart",
                data={
                    "type": "line",
                    "labels": [],
                    "datasets": [{"label": "Tickets Resolved", "data": []}],
                },
            ),
            ReportSection(
                title="AI Impact Summary",
                content_type="metric",
                data={
                    "hours_saved": 0,
                    "tickets_automated": 0,
                    "cost_savings": "$0",
                },
            ),
        ]

    async def _generate_team_sections(
        self,
        organization_id: UUID,
        start: datetime,
        end: datetime,
        config: ReportConfig,
    ) -> list[ReportSection]:
        """Generate team performance sections."""
        return [
            ReportSection(
                title="Team Summary",
                content_type="table",
                data={
                    "headers": ["Team", "Velocity", "Tickets", "Quality"],
                    "rows": [],
                },
            ),
            ReportSection(
                title="Velocity Trend",
                content_type="chart",
                data={
                    "type": "line",
                    "labels": [],
                    "datasets": [],
                },
            ),
            ReportSection(
                title="Sprint Burndown",
                content_type="chart",
                data={
                    "type": "area",
                    "labels": [],
                    "datasets": [],
                },
            ),
            ReportSection(
                title="Top Performers",
                content_type="table",
                data={
                    "headers": ["Developer", "Tickets", "PRs", "Reviews"],
                    "rows": [],
                },
            ),
        ]

    async def _generate_developer_sections(
        self,
        organization_id: UUID,
        start: datetime,
        end: datetime,
        config: ReportConfig,
    ) -> list[ReportSection]:
        """Generate developer activity sections."""
        return [
            ReportSection(
                title="Activity Summary",
                content_type="table",
                data={
                    "headers": ["Developer", "Commits", "PRs", "Reviews", "Tickets"],
                    "rows": [],
                },
            ),
            ReportSection(
                title="Activity Heatmap",
                content_type="chart",
                data={
                    "type": "heatmap",
                    "data": [],
                },
            ),
            ReportSection(
                title="AI Collaboration",
                content_type="metric",
                data={
                    "ai_assisted_tickets": 0,
                    "acceptance_rate": "0%",
                    "time_saved_hours": 0,
                },
            ),
        ]

    async def _generate_ticket_sections(
        self,
        organization_id: UUID,
        start: datetime,
        end: datetime,
        config: ReportConfig,
    ) -> list[ReportSection]:
        """Generate ticket analysis sections."""
        return [
            ReportSection(
                title="Ticket Volume",
                content_type="chart",
                data={
                    "type": "bar",
                    "labels": [],
                    "datasets": [
                        {"label": "Created", "data": []},
                        {"label": "Resolved", "data": []},
                    ],
                },
            ),
            ReportSection(
                title="By Priority",
                content_type="chart",
                data={
                    "type": "pie",
                    "labels": ["Critical", "High", "Medium", "Low"],
                    "data": [0, 0, 0, 0],
                },
            ),
            ReportSection(
                title="By Type",
                content_type="chart",
                data={
                    "type": "pie",
                    "labels": ["Bug", "Feature", "Task", "Story"],
                    "data": [0, 0, 0, 0],
                },
            ),
            ReportSection(
                title="Resolution Times",
                content_type="table",
                data={
                    "headers": ["Priority", "Avg Time", "P50", "P90", "P99"],
                    "rows": [],
                },
            ),
        ]

    async def _generate_quality_sections(
        self,
        organization_id: UUID,
        start: datetime,
        end: datetime,
        config: ReportConfig,
    ) -> list[ReportSection]:
        """Generate quality metrics sections."""
        return [
            ReportSection(
                title="Quality Summary",
                content_type="metric",
                data={
                    "triage_accuracy": {"value": "0%", "target": "95%"},
                    "automation_success": {"value": "0%", "target": "90%"},
                    "reopen_rate": {"value": "0%", "target": "<5%"},
                    "pr_merge_rate": {"value": "0%", "target": "85%"},
                },
            ),
            ReportSection(
                title="Quality Trend",
                content_type="chart",
                data={
                    "type": "line",
                    "labels": [],
                    "datasets": [],
                },
            ),
            ReportSection(
                title="Defect Analysis",
                content_type="table",
                data={
                    "headers": ["Component", "Bugs", "Severity", "MTTR"],
                    "rows": [],
                },
            ),
        ]

    async def _generate_ai_impact_sections(
        self,
        organization_id: UUID,
        start: datetime,
        end: datetime,
        config: ReportConfig,
    ) -> list[ReportSection]:
        """Generate AI impact sections."""
        return [
            ReportSection(
                title="AI Automation Summary",
                content_type="metric",
                data={
                    "tickets_automated": 0,
                    "automation_rate": "0%",
                    "hours_saved": 0,
                    "cost_savings": "$0",
                },
            ),
            ReportSection(
                title="Automation Trend",
                content_type="chart",
                data={
                    "type": "area",
                    "labels": [],
                    "datasets": [
                        {"label": "Manual", "data": []},
                        {"label": "Automated", "data": []},
                    ],
                },
            ),
            ReportSection(
                title="Success Rate by Type",
                content_type="chart",
                data={
                    "type": "bar",
                    "labels": [],
                    "datasets": [],
                },
            ),
            ReportSection(
                title="ROI Calculation",
                content_type="table",
                data={
                    "headers": ["Metric", "Manual", "Automated", "Savings"],
                    "rows": [
                        ["Avg Time per Ticket", "2 hours", "5 minutes", "1.9 hours"],
                        ["Cost per Ticket", "$80", "$2", "$78"],
                        ["Monthly Volume", "100", "100", "-"],
                        ["Monthly Savings", "-", "-", "$7,800"],
                    ],
                },
            ),
        ]

    async def _generate_custom_sections(
        self,
        organization_id: UUID,
        start: datetime,
        end: datetime,
        config: ReportConfig,
    ) -> list[ReportSection]:
        """Generate custom report sections."""
        sections = []

        for metric in config.metrics:
            sections.append(
                ReportSection(
                    title=metric.value.replace("_", " ").title(),
                    content_type="chart",
                    data={
                        "type": "line",
                        "labels": [],
                        "datasets": [],
                    },
                )
            )

        return sections

    def _export_json(self, report: Report) -> str:
        """Export report as JSON."""
        return json.dumps(report.to_dict(), indent=2, default=str)

    def _export_csv(self, report: Report) -> str:
        """Export report as CSV."""
        output = io.StringIO()
        writer = csv.writer(output)

        # Write header
        writer.writerow(["Report", report.title])
        writer.writerow(["Generated", report.generated_at.isoformat()])
        writer.writerow(["Period", f"{report.period_start} to {report.period_end}"])
        writer.writerow([])

        # Write sections
        for section in report.sections:
            writer.writerow([section.title])

            if section.content_type == "table" and isinstance(section.data, dict):
                headers = section.data.get("headers", [])
                rows = section.data.get("rows", [])
                if headers:
                    writer.writerow(headers)
                for row in rows:
                    writer.writerow(row)

            elif section.content_type == "metric" and isinstance(section.data, dict):
                for key, value in section.data.items():
                    if isinstance(value, dict):
                        writer.writerow([key, value.get("value", "")])
                    else:
                        writer.writerow([key, value])

            writer.writerow([])

        return output.getvalue()

    def _export_markdown(self, report: Report) -> str:
        """Export report as Markdown."""
        lines = [
            f"# {report.title}",
            "",
            f"**Generated:** {report.generated_at.strftime('%Y-%m-%d %H:%M')}",
            f"**Period:** {report.period_start.date() if report.period_start else 'N/A'} to {report.period_end.date() if report.period_end else 'N/A'}",
            "",
            "---",
            "",
        ]

        for section in report.sections:
            lines.append(f"## {section.title}")
            lines.append("")

            if section.content_type == "text":
                lines.append(str(section.data))

            elif section.content_type == "metric" and isinstance(section.data, dict):
                lines.append("| Metric | Value |")
                lines.append("|--------|-------|")
                for key, value in section.data.items():
                    if isinstance(value, dict):
                        lines.append(
                            f"| {key.replace('_', ' ').title()} | {value.get('value', '')} |"
                        )
                    else:
                        lines.append(f"| {key.replace('_', ' ').title()} | {value} |")

            elif section.content_type == "table" and isinstance(section.data, dict):
                headers = section.data.get("headers", [])
                rows = section.data.get("rows", [])

                if headers:
                    lines.append("| " + " | ".join(headers) + " |")
                    lines.append("|" + "|".join(["---"] * len(headers)) + "|")

                for row in rows:
                    lines.append("| " + " | ".join(str(c) for c in row) + " |")

            elif section.content_type == "chart":
                lines.append("*[Chart: See interactive version]*")

            lines.append("")

        return "\n".join(lines)

    def _export_html(self, report: Report) -> str:
        """Export report as HTML."""
        sections_html = ""

        for section in report.sections:
            section_content = ""

            if section.content_type == "text":
                section_content = f"<p>{section.data}</p>"

            elif section.content_type == "metric" and isinstance(section.data, dict):
                cards = ""
                for key, value in section.data.items():
                    if isinstance(value, dict):
                        cards += f'<div class="metric-card"><h4>{key.replace("_", " ").title()}</h4><p class="value">{value.get("value", "")}</p></div>'
                    else:
                        cards += f'<div class="metric-card"><h4>{key.replace("_", " ").title()}</h4><p class="value">{value}</p></div>'
                section_content = f'<div class="metrics-grid">{cards}</div>'

            elif section.content_type == "table" and isinstance(section.data, dict):
                headers = section.data.get("headers", [])
                rows = section.data.get("rows", [])

                header_html = "".join(f"<th>{h}</th>" for h in headers)
                rows_html = "".join(
                    "<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows
                )

                section_content = f"<table><thead><tr>{header_html}</tr></thead><tbody>{rows_html}</tbody></table>"

            sections_html += f"<section><h2>{section.title}</h2>{section_content}</section>"

        return f"""<!DOCTYPE html>
<html>
<head>
    <title>{report.title}</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; max-width: 1200px; margin: 0 auto; padding: 20px; }}
        h1 {{ color: #1a1a2e; }}
        .meta {{ color: #666; margin-bottom: 20px; }}
        section {{ margin-bottom: 30px; }}
        table {{ width: 100%; border-collapse: collapse; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background: #f4f4f4; }}
        .metrics-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px; }}
        .metric-card {{ background: #f9f9f9; padding: 16px; border-radius: 8px; }}
        .metric-card h4 {{ margin: 0 0 8px 0; color: #666; font-size: 14px; }}
        .metric-card .value {{ font-size: 24px; font-weight: bold; margin: 0; }}
    </style>
</head>
<body>
    <h1>{report.title}</h1>
    <p class="meta">Generated: {report.generated_at.strftime("%Y-%m-%d %H:%M")} | Period: {report.period_start.date() if report.period_start else "N/A"} to {report.period_end.date() if report.period_end else "N/A"}</p>
    {sections_html}
</body>
</html>"""

    async def _export_pdf(self, report: Report) -> bytes:
        """Export report as PDF."""
        # Would use a library like reportlab or weasyprint
        # Placeholder: return HTML converted to bytes
        html = self._export_html(report)
        return html.encode("utf-8")
