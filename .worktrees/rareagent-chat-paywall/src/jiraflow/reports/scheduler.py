"""
Scheduled reports module for JiraFlow.
Generates and delivers daily/weekly digest reports.
"""

import asyncio
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any

import structlog
from pydantic import BaseModel, Field

from jiraflow.integrations.notifications import (
    NotificationManager,
    NotificationMessage,
    NotificationPriority,
    notification_manager,
)

logger = structlog.get_logger()


class ReportFrequency(str, Enum):
    """Report delivery frequency."""

    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


class ReportType(str, Enum):
    """Type of report."""

    TRIAGE_SUMMARY = "triage_summary"
    AGENT_ACTIVITY = "agent_activity"
    USAGE_SUMMARY = "usage_summary"
    TEAM_PERFORMANCE = "team_performance"
    PR_SUMMARY = "pr_summary"


class ReportConfig(BaseModel):
    """Configuration for a scheduled report."""

    id: str
    organization_id: str
    name: str
    report_type: ReportType
    frequency: ReportFrequency

    # Delivery options
    delivery_hour: int = Field(default=9, ge=0, le=23)  # Hour in org timezone
    delivery_day: int = Field(default=1, ge=0, le=6)  # 0=Monday for weekly
    delivery_providers: list[str] = Field(default_factory=lambda: ["email"])

    # Recipients
    recipients: list[str] = Field(default_factory=list)  # Email addresses
    channels: list[str] = Field(default_factory=list)  # Slack/Teams channels

    # Options
    enabled: bool = True
    include_charts: bool = True
    timezone: str = "UTC"

    last_sent_at: datetime | None = None
    next_run_at: datetime | None = None


class ReportData(BaseModel):
    """Generated report data."""

    report_id: str
    report_type: ReportType
    organization_id: str

    period_start: datetime
    period_end: datetime
    generated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    # Summary metrics
    summary: dict[str, Any] = Field(default_factory=dict)

    # Detailed sections
    sections: list[dict[str, Any]] = Field(default_factory=list)

    # Charts data (for rendering)
    charts: list[dict[str, Any]] = Field(default_factory=list)


class TriageSummaryReport:
    """
    Generates triage summary reports.

    Includes:
    - Tickets triaged in period
    - Triage score distribution
    - Top issues by complexity
    - Automation readiness breakdown
    """

    async def generate(
        self,
        organization_id: str,
        period_start: datetime,
        period_end: datetime,
    ) -> ReportData:
        """Generate triage summary report."""
        # In production, query database for actual data
        # Mock data for demonstration

        total_triaged = 156
        avg_score = 0.72
        high_complexity = 23
        automation_ready = 89

        summary = {
            "total_tickets_triaged": total_triaged,
            "average_triage_score": avg_score,
            "high_complexity_tickets": high_complexity,
            "automation_ready_tickets": automation_ready,
            "automation_rate": f"{(automation_ready / total_triaged) * 100:.1f}%",
        }

        sections = [
            {
                "title": "Score Distribution",
                "type": "table",
                "data": [
                    {"range": "0.0 - 0.3", "count": 12, "percentage": "7.7%"},
                    {"range": "0.3 - 0.5", "count": 28, "percentage": "17.9%"},
                    {"range": "0.5 - 0.7", "count": 45, "percentage": "28.8%"},
                    {"range": "0.7 - 0.9", "count": 52, "percentage": "33.3%"},
                    {"range": "0.9 - 1.0", "count": 19, "percentage": "12.2%"},
                ],
            },
            {
                "title": "Top Complex Tickets",
                "type": "list",
                "data": [
                    {"id": "PROJ-456", "summary": "Refactor auth module", "complexity": 0.95},
                    {"id": "PROJ-789", "summary": "Database migration", "complexity": 0.92},
                    {"id": "PROJ-123", "summary": "API redesign", "complexity": 0.88},
                ],
            },
        ]

        charts = [
            {
                "type": "pie",
                "title": "Complexity Distribution",
                "data": [
                    {"label": "Low", "value": 45},
                    {"label": "Medium", "value": 78},
                    {"label": "High", "value": 33},
                ],
            },
            {
                "type": "line",
                "title": "Daily Triage Volume",
                "data": [
                    {"date": "Mon", "value": 22},
                    {"date": "Tue", "value": 28},
                    {"date": "Wed", "value": 25},
                    {"date": "Thu", "value": 31},
                    {"date": "Fri", "value": 24},
                ],
            },
        ]

        return ReportData(
            report_id=f"triage-{organization_id}-{period_end.date()}",
            report_type=ReportType.TRIAGE_SUMMARY,
            organization_id=organization_id,
            period_start=period_start,
            period_end=period_end,
            summary=summary,
            sections=sections,
            charts=charts,
        )


class AgentActivityReport:
    """
    Generates agent activity reports.

    Includes:
    - Agent runs in period
    - Success/failure rates
    - Average completion time
    - PRs generated
    """

    async def generate(
        self,
        organization_id: str,
        period_start: datetime,
        period_end: datetime,
    ) -> ReportData:
        """Generate agent activity report."""
        # Mock data
        summary = {
            "total_agent_runs": 45,
            "successful_runs": 38,
            "failed_runs": 7,
            "success_rate": "84.4%",
            "average_completion_time": "12.3 min",
            "prs_generated": 32,
            "prs_merged": 28,
        }

        sections = [
            {
                "title": "Agent Performance by Type",
                "type": "table",
                "data": [
                    {"agent": "Bug Fix", "runs": 18, "success": 16, "avg_time": "8.5 min"},
                    {"agent": "Feature", "runs": 15, "success": 12, "avg_time": "18.2 min"},
                    {"agent": "Refactor", "runs": 12, "success": 10, "avg_time": "14.7 min"},
                ],
            },
            {
                "title": "Recent Failures",
                "type": "list",
                "data": [
                    {"id": "run-123", "ticket": "PROJ-789", "error": "Timeout exceeded"},
                    {"id": "run-456", "ticket": "PROJ-012", "error": "Test failures"},
                ],
            },
        ]

        return ReportData(
            report_id=f"agent-{organization_id}-{period_end.date()}",
            report_type=ReportType.AGENT_ACTIVITY,
            organization_id=organization_id,
            period_start=period_start,
            period_end=period_end,
            summary=summary,
            sections=sections,
        )


class UsageSummaryReport:
    """
    Generates usage and billing summary reports.

    Includes:
    - API usage
    - Ticket processing volume
    - Agent run costs
    - Billing alerts
    """

    async def generate(
        self,
        organization_id: str,
        period_start: datetime,
        period_end: datetime,
    ) -> ReportData:
        """Generate usage summary report."""
        summary = {
            "api_calls": 12450,
            "tickets_processed": 847,
            "agent_runs": 45,
            "estimated_cost": "$127.50",
            "plan_limit_tickets": 10000,
            "usage_percentage": "8.47%",
        }

        sections = [
            {
                "title": "Usage by Feature",
                "type": "table",
                "data": [
                    {"feature": "Triage API", "calls": 5230, "percentage": "42%"},
                    {"feature": "Agent API", "calls": 1820, "percentage": "15%"},
                    {"feature": "Webhooks", "calls": 3400, "percentage": "27%"},
                    {"feature": "Other", "calls": 2000, "percentage": "16%"},
                ],
            }
        ]

        return ReportData(
            report_id=f"usage-{organization_id}-{period_end.date()}",
            report_type=ReportType.USAGE_SUMMARY,
            organization_id=organization_id,
            period_start=period_start,
            period_end=period_end,
            summary=summary,
            sections=sections,
        )


class PRSummaryReport:
    """
    Generates PR activity summary reports.
    """

    async def generate(
        self,
        organization_id: str,
        period_start: datetime,
        period_end: datetime,
    ) -> ReportData:
        """Generate PR summary report."""
        summary = {
            "prs_created": 32,
            "prs_merged": 28,
            "prs_closed": 2,
            "prs_pending": 2,
            "average_merge_time": "4.2 hours",
            "average_review_cycles": 1.3,
        }

        sections = [
            {
                "title": "PRs by Repository",
                "type": "table",
                "data": [
                    {"repo": "frontend", "created": 12, "merged": 10},
                    {"repo": "backend", "created": 15, "merged": 14},
                    {"repo": "docs", "created": 5, "merged": 4},
                ],
            },
            {
                "title": "Top Contributors (AI)",
                "type": "list",
                "data": [
                    {"ticket": "PROJ-123", "title": "Fix auth flow", "lines_changed": 245},
                    {"ticket": "PROJ-456", "title": "Add dark mode", "lines_changed": 189},
                ],
            },
        ]

        return ReportData(
            report_id=f"pr-{organization_id}-{period_end.date()}",
            report_type=ReportType.PR_SUMMARY,
            organization_id=organization_id,
            period_start=period_start,
            period_end=period_end,
            summary=summary,
            sections=sections,
        )


class ReportFormatter:
    """
    Formats report data for different delivery channels.
    """

    def to_slack_blocks(self, report: ReportData) -> list[dict[str, Any]]:
        """Format report as Slack blocks."""
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"📊 {report.report_type.value.replace('_', ' ').title()}",
                },
            },
            {
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f"Period: {report.period_start.date()} to {report.period_end.date()}",
                    }
                ],
            },
            {"type": "divider"},
        ]

        # Add summary section
        summary_text = "\n".join(
            [f"*{k.replace('_', ' ').title()}:* {v}" for k, v in report.summary.items()]
        )
        blocks.append({"type": "section", "text": {"type": "mrkdwn", "text": summary_text}})

        # Add sections
        for section in report.sections[:3]:  # Limit for Slack
            blocks.append({"type": "divider"})
            blocks.append(
                {"type": "section", "text": {"type": "mrkdwn", "text": f"*{section['title']}*"}}
            )

            if section["type"] == "table":
                # Format as text table
                rows = section["data"][:5]
                if rows:
                    keys = list(rows[0].keys())
                    text = " | ".join(keys) + "\n"
                    text += "-" * 40 + "\n"
                    for row in rows:
                        text += " | ".join(str(v) for v in row.values()) + "\n"
                    blocks.append(
                        {"type": "section", "text": {"type": "mrkdwn", "text": f"```{text}```"}}
                    )

        return blocks

    def to_html(self, report: ReportData) -> str:
        """Format report as HTML email."""
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .header {{ background: #1a1a2e; color: white; padding: 20px; border-radius: 8px 8px 0 0; }}
                .content {{ background: #f5f5f5; padding: 20px; }}
                .summary {{ background: white; padding: 15px; border-radius: 8px; margin-bottom: 20px; }}
                .metric {{ display: inline-block; margin: 10px 20px 10px 0; }}
                .metric-value {{ font-size: 24px; font-weight: bold; color: #1a1a2e; }}
                .metric-label {{ font-size: 12px; color: #666; }}
                table {{ width: 100%; border-collapse: collapse; margin-top: 10px; }}
                th, td {{ padding: 8px; text-align: left; border-bottom: 1px solid #ddd; }}
                th {{ background: #1a1a2e; color: white; }}
                .footer {{ text-align: center; padding: 20px; color: #666; font-size: 12px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>📊 {report.report_type.value.replace("_", " ").title()}</h1>
                    <p>{report.period_start.date()} to {report.period_end.date()}</p>
                </div>
                <div class="content">
                    <div class="summary">
                        <h2>Summary</h2>
        """

        # Add summary metrics
        for key, value in report.summary.items():
            label = key.replace("_", " ").title()
            html += f"""
                        <div class="metric">
                            <div class="metric-value">{value}</div>
                            <div class="metric-label">{label}</div>
                        </div>
            """

        html += "</div>"

        # Add sections
        for section in report.sections:
            html += f"<h3>{section['title']}</h3>"

            if section["type"] == "table":
                html += "<table>"
                rows = section["data"]
                if rows:
                    html += "<tr>" + "".join(f"<th>{k}</th>" for k in rows[0].keys()) + "</tr>"
                    for row in rows:
                        html += "<tr>" + "".join(f"<td>{v}</td>" for v in row.values()) + "</tr>"
                html += "</table>"

            elif section["type"] == "list":
                html += "<ul>"
                for item in section["data"]:
                    html += f"<li>{item.get('summary') or item.get('id', 'Item')}</li>"
                html += "</ul>"

        html += """
                </div>
                <div class="footer">
                    <p>Generated by JiraFlow • <a href="https://jiraflow.dev">View Dashboard</a></p>
                </div>
            </div>
        </body>
        </html>
        """

        return html

    def to_notification(self, report: ReportData) -> NotificationMessage:
        """Convert report to notification message."""
        # Build summary text
        summary_lines = [
            f"• {k.replace('_', ' ').title()}: {v}" for k, v in list(report.summary.items())[:5]
        ]

        return NotificationMessage(
            title=f"📊 {report.report_type.value.replace('_', ' ').title()}",
            body="\n".join(summary_lines),
            priority=NotificationPriority.NORMAL,
            fields={
                "Period": f"{report.period_start.date()} to {report.period_end.date()}",
            },
            actions=[
                {
                    "text": "View Full Report",
                    "url": f"https://jiraflow.dev/reports/{report.report_id}",
                }
            ],
            event_type="report.generated",
            event_id=report.report_id,
            organization_id=report.organization_id,
        )


class ReportScheduler:
    """
    Manages scheduled report generation and delivery.

    Usage:
        scheduler = ReportScheduler()

        # Add a report config
        scheduler.add_report(ReportConfig(
            id="daily-triage",
            organization_id="org-123",
            name="Daily Triage Summary",
            report_type=ReportType.TRIAGE_SUMMARY,
            frequency=ReportFrequency.DAILY,
            delivery_hour=9,
            delivery_providers=["slack", "email"],
        ))

        # Run scheduler
        await scheduler.run()
    """

    def __init__(self, notification_mgr: NotificationManager | None = None):
        self._configs: dict[str, ReportConfig] = {}
        self._generators: dict[ReportType, Any] = {
            ReportType.TRIAGE_SUMMARY: TriageSummaryReport(),
            ReportType.AGENT_ACTIVITY: AgentActivityReport(),
            ReportType.USAGE_SUMMARY: UsageSummaryReport(),
            ReportType.PR_SUMMARY: PRSummaryReport(),
        }
        self._formatter = ReportFormatter()
        self._notification_mgr = notification_mgr or notification_manager
        self._running = False

    def add_report(self, config: ReportConfig) -> None:
        """Add a report configuration."""
        config.next_run_at = self._calculate_next_run(config)
        self._configs[config.id] = config
        logger.info("report_config_added", report_id=config.id)

    def remove_report(self, report_id: str) -> bool:
        """Remove a report configuration."""
        if report_id in self._configs:
            del self._configs[report_id]
            return True
        return False

    def _calculate_next_run(self, config: ReportConfig) -> datetime:
        """Calculate next run time for a report."""
        now = datetime.now(UTC)

        # Set to delivery hour
        next_run = now.replace(
            hour=config.delivery_hour,
            minute=0,
            second=0,
            microsecond=0,
        )

        if next_run <= now:
            next_run += timedelta(days=1)

        if config.frequency == ReportFrequency.WEEKLY:
            # Adjust to correct day of week
            days_until = (config.delivery_day - next_run.weekday()) % 7
            if days_until == 0 and next_run <= now:
                days_until = 7
            next_run += timedelta(days=days_until)

        elif config.frequency == ReportFrequency.MONTHLY:
            # First of next month
            if next_run.day > 1 or next_run <= now:
                if next_run.month == 12:
                    next_run = next_run.replace(year=next_run.year + 1, month=1, day=1)
                else:
                    next_run = next_run.replace(month=next_run.month + 1, day=1)

        return next_run

    def _get_period(self, config: ReportConfig) -> tuple[datetime, datetime]:
        """Get the reporting period based on frequency."""
        now = datetime.now(UTC)

        if config.frequency == ReportFrequency.DAILY:
            period_end = now.replace(hour=0, minute=0, second=0, microsecond=0)
            period_start = period_end - timedelta(days=1)

        elif config.frequency == ReportFrequency.WEEKLY:
            period_end = now.replace(hour=0, minute=0, second=0, microsecond=0)
            period_start = period_end - timedelta(days=7)

        else:  # Monthly
            period_end = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            period_start = (period_end - timedelta(days=1)).replace(day=1)

        return period_start, period_end

    async def generate_report(self, config: ReportConfig) -> ReportData:
        """Generate a report based on configuration."""
        generator = self._generators.get(config.report_type)
        if not generator:
            raise ValueError(f"No generator for report type: {config.report_type}")

        period_start, period_end = self._get_period(config)

        report = await generator.generate(
            organization_id=config.organization_id,
            period_start=period_start,
            period_end=period_end,
        )

        logger.info(
            "report_generated",
            report_id=report.report_id,
            report_type=config.report_type,
        )

        return report

    async def deliver_report(
        self,
        report: ReportData,
        config: ReportConfig,
    ) -> dict[str, bool]:
        """Deliver report via configured providers."""
        results = {}

        # Convert to notification message
        message = self._formatter.to_notification(report)

        # Deliver to notification providers
        for provider in config.delivery_providers:
            if provider == "email":
                # Handle email separately
                self._formatter.to_html(report)
                # In production, send via email service
                results["email"] = True
                logger.info("report_email_sent", recipients=config.recipients)
            else:
                # Use notification manager for Slack/Teams/Discord
                provider_results = await self._notification_mgr.send_message(
                    message, providers=[provider]
                )
                results.update(provider_results)

        return results

    async def run_once(self) -> list[str]:
        """Check and run any due reports. Returns list of generated report IDs."""
        now = datetime.now(UTC)
        generated = []

        for config in self._configs.values():
            if not config.enabled:
                continue

            if config.next_run_at and config.next_run_at <= now:
                try:
                    report = await self.generate_report(config)
                    await self.deliver_report(report, config)

                    config.last_sent_at = now
                    config.next_run_at = self._calculate_next_run(config)
                    generated.append(report.report_id)

                except Exception as e:
                    logger.error(
                        "report_generation_failed",
                        report_id=config.id,
                        error=str(e),
                    )

        return generated

    async def run(self, check_interval: int = 60) -> None:
        """Run the scheduler continuously."""
        self._running = True
        logger.info("report_scheduler_started")

        while self._running:
            try:
                await self.run_once()
            except Exception as e:
                logger.error("report_scheduler_error", error=str(e))

            await asyncio.sleep(check_interval)

    def stop(self) -> None:
        """Stop the scheduler."""
        self._running = False
        logger.info("report_scheduler_stopped")


# Global scheduler instance
report_scheduler = ReportScheduler()
