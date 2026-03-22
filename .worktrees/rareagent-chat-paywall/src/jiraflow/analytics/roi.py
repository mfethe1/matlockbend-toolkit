# SPDX-License-Identifier: MIT
"""
ROI Analytics & Tracking

Calculates and tracks Return on Investment metrics for JiraFlow automation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from enum import Enum
from typing import Any
from uuid import UUID

import structlog

logger = structlog.get_logger()


class CurrencyCode(str, Enum):
    """Supported currencies."""

    USD = "USD"
    EUR = "EUR"
    GBP = "GBP"
    CAD = "CAD"
    AUD = "AUD"
    JPY = "JPY"


@dataclass
class ROISettings:
    """Organization-level ROI calculation settings."""

    organization_id: UUID

    # Developer cost settings
    hourly_rate: Decimal = Decimal("75.00")  # Default hourly rate
    currency: CurrencyCode = CurrencyCode.USD

    # Time estimates (in minutes)
    avg_manual_triage_time: int = 15  # Minutes to manually triage a ticket
    avg_manual_fix_time: int = 120  # Minutes to manually fix a bug
    avg_manual_pr_time: int = 30  # Minutes to create and submit a PR
    avg_manual_review_time: int = 20  # Minutes for code review

    # AI time estimates (in minutes)
    avg_ai_triage_time: int = 1  # AI triage is near-instant
    avg_ai_fix_time: int = 5  # AI processing time
    avg_ai_pr_time: int = 2  # AI creates PR quickly

    # Quality metrics
    ai_rework_rate: float = 0.15  # 15% of AI PRs need rework
    manual_rework_rate: float = 0.10  # 10% of manual PRs need rework
    avg_rework_time: int = 45  # Minutes to rework a failed PR


@dataclass
class TimeSavings:
    """Time savings breakdown."""

    triage_minutes: int = 0
    fix_minutes: int = 0
    pr_creation_minutes: int = 0
    total_minutes: int = 0

    @property
    def total_hours(self) -> float:
        return self.total_minutes / 60

    def to_dict(self) -> dict[str, Any]:
        return {
            "triage_minutes": self.triage_minutes,
            "fix_minutes": self.fix_minutes,
            "pr_creation_minutes": self.pr_creation_minutes,
            "total_minutes": self.total_minutes,
            "total_hours": round(self.total_hours, 2),
        }


@dataclass
class CostSavings:
    """Cost savings breakdown."""

    developer_cost_saved: Decimal = Decimal("0")
    ai_cost: Decimal = Decimal("0")  # Cost of AI API calls
    platform_cost: Decimal = Decimal("0")  # JiraFlow subscription
    net_savings: Decimal = Decimal("0")
    currency: CurrencyCode = CurrencyCode.USD

    @property
    def roi_percentage(self) -> float:
        """Calculate ROI percentage."""
        total_cost = self.ai_cost + self.platform_cost
        if total_cost == 0:
            return float("inf") if self.developer_cost_saved > 0 else 0
        return float((self.net_savings / total_cost) * 100)

    def to_dict(self) -> dict[str, Any]:
        return {
            "developer_cost_saved": str(self.developer_cost_saved),
            "ai_cost": str(self.ai_cost),
            "platform_cost": str(self.platform_cost),
            "net_savings": str(self.net_savings),
            "roi_percentage": round(self.roi_percentage, 2),
            "currency": self.currency.value,
        }


@dataclass
class QualityMetrics:
    """Quality improvement metrics."""

    # Merge rates
    ai_pr_merge_rate: float = 0.0
    manual_pr_merge_rate: float = 0.0

    # CI/CD success rates
    ai_ci_pass_rate: float = 0.0
    manual_ci_pass_rate: float = 0.0

    # Rollback rates
    ai_rollback_rate: float = 0.0
    manual_rollback_rate: float = 0.0

    # Customer impact
    bugs_prevented: int = 0
    incident_reduction_percent: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "ai_pr_merge_rate": round(self.ai_pr_merge_rate, 2),
            "manual_pr_merge_rate": round(self.manual_pr_merge_rate, 2),
            "ai_ci_pass_rate": round(self.ai_ci_pass_rate, 2),
            "manual_ci_pass_rate": round(self.manual_ci_pass_rate, 2),
            "ai_rollback_rate": round(self.ai_rollback_rate, 4),
            "manual_rollback_rate": round(self.manual_rollback_rate, 4),
            "bugs_prevented": self.bugs_prevented,
            "incident_reduction_percent": round(self.incident_reduction_percent, 2),
        }


@dataclass
class ProductivityMetrics:
    """Developer productivity metrics."""

    # Volume metrics
    tickets_processed_auto: int = 0
    tickets_processed_manual: int = 0
    prs_created_auto: int = 0
    prs_merged_auto: int = 0

    # Time metrics
    avg_resolution_time_auto: timedelta = timedelta()
    avg_resolution_time_manual: timedelta = timedelta()

    # Efficiency
    automation_rate: float = 0.0  # % of tickets automated
    developer_hours_freed: float = 0.0

    @property
    def resolution_time_improvement(self) -> float:
        """Calculate % improvement in resolution time."""
        if self.avg_resolution_time_manual.total_seconds() == 0:
            return 0
        return (
            (self.avg_resolution_time_manual - self.avg_resolution_time_auto)
            / self.avg_resolution_time_manual
            * 100
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "tickets_processed_auto": self.tickets_processed_auto,
            "tickets_processed_manual": self.tickets_processed_manual,
            "prs_created_auto": self.prs_created_auto,
            "prs_merged_auto": self.prs_merged_auto,
            "avg_resolution_time_auto_hours": round(
                self.avg_resolution_time_auto.total_seconds() / 3600, 2
            ),
            "avg_resolution_time_manual_hours": round(
                self.avg_resolution_time_manual.total_seconds() / 3600, 2
            ),
            "resolution_time_improvement_percent": round(self.resolution_time_improvement, 2),
            "automation_rate": round(self.automation_rate, 2),
            "developer_hours_freed": round(self.developer_hours_freed, 2),
        }


@dataclass
class ROIReport:
    """Comprehensive ROI report."""

    organization_id: UUID
    period_start: datetime
    period_end: datetime

    # Metrics
    time_savings: TimeSavings = field(default_factory=TimeSavings)
    cost_savings: CostSavings = field(default_factory=CostSavings)
    quality_metrics: QualityMetrics = field(default_factory=QualityMetrics)
    productivity_metrics: ProductivityMetrics = field(default_factory=ProductivityMetrics)

    # Summary
    headline_stat: str = ""
    key_insights: list[str] = field(default_factory=list)
    recommendations: list[str] = field(default_factory=list)

    # Metadata
    generated_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def to_dict(self) -> dict[str, Any]:
        return {
            "organization_id": str(self.organization_id),
            "period": {
                "start": self.period_start.isoformat(),
                "end": self.period_end.isoformat(),
            },
            "time_savings": self.time_savings.to_dict(),
            "cost_savings": self.cost_savings.to_dict(),
            "quality_metrics": self.quality_metrics.to_dict(),
            "productivity_metrics": self.productivity_metrics.to_dict(),
            "summary": {
                "headline": self.headline_stat,
                "key_insights": self.key_insights,
                "recommendations": self.recommendations,
            },
            "generated_at": self.generated_at.isoformat(),
        }


class ROICalculator:
    """
    Calculates ROI metrics for JiraFlow automation.

    Features:
    - Time savings calculation
    - Cost savings with customizable rates
    - Quality comparisons (AI vs manual)
    - Productivity metrics
    - Trend analysis
    """

    def __init__(self, settings: ROISettings | None = None):
        self.settings = settings or ROISettings(organization_id=UUID(int=0))

    def calculate_time_savings(
        self,
        tickets_auto_triaged: int,
        tickets_auto_fixed: int,
        prs_auto_created: int,
    ) -> TimeSavings:
        """
        Calculate time saved by automation.

        Args:
            tickets_auto_triaged: Number of tickets auto-triaged
            tickets_auto_fixed: Number of tickets auto-fixed
            prs_auto_created: Number of PRs auto-created
        """
        # Triage savings
        manual_triage = tickets_auto_triaged * self.settings.avg_manual_triage_time
        ai_triage = tickets_auto_triaged * self.settings.avg_ai_triage_time
        triage_savings = manual_triage - ai_triage

        # Fix savings
        manual_fix = tickets_auto_fixed * self.settings.avg_manual_fix_time
        ai_fix = tickets_auto_fixed * self.settings.avg_ai_fix_time
        fix_savings = manual_fix - ai_fix

        # PR creation savings
        manual_pr = prs_auto_created * self.settings.avg_manual_pr_time
        ai_pr = prs_auto_created * self.settings.avg_ai_pr_time
        pr_savings = manual_pr - ai_pr

        return TimeSavings(
            triage_minutes=max(0, triage_savings),
            fix_minutes=max(0, fix_savings),
            pr_creation_minutes=max(0, pr_savings),
            total_minutes=max(0, triage_savings + fix_savings + pr_savings),
        )

    def calculate_cost_savings(
        self,
        time_savings: TimeSavings,
        ai_api_cost: Decimal = Decimal("0"),
        platform_cost: Decimal = Decimal("0"),
    ) -> CostSavings:
        """
        Calculate cost savings from automation.

        Args:
            time_savings: Time savings breakdown
            ai_api_cost: Total AI API costs for the period
            platform_cost: JiraFlow subscription cost
        """
        # Developer cost saved
        hours_saved = Decimal(str(time_savings.total_hours))
        developer_cost_saved = hours_saved * self.settings.hourly_rate

        # Net savings
        total_cost = ai_api_cost + platform_cost
        net_savings = developer_cost_saved - total_cost

        return CostSavings(
            developer_cost_saved=developer_cost_saved.quantize(Decimal("0.01")),
            ai_cost=ai_api_cost.quantize(Decimal("0.01")),
            platform_cost=platform_cost.quantize(Decimal("0.01")),
            net_savings=net_savings.quantize(Decimal("0.01")),
            currency=self.settings.currency,
        )

    def calculate_quality_metrics(
        self,
        ai_prs_created: int,
        ai_prs_merged: int,
        ai_ci_passed: int,
        ai_rollbacks: int,
        manual_prs_created: int,
        manual_prs_merged: int,
        manual_ci_passed: int,
        manual_rollbacks: int,
    ) -> QualityMetrics:
        """
        Calculate quality comparison metrics.

        Args:
            ai_prs_created: Number of PRs created by AI
            ai_prs_merged: Number of AI PRs merged
            ai_ci_passed: Number of AI PRs that passed CI
            ai_rollbacks: Number of AI PRs rolled back
            manual_prs_created: Number of manual PRs
            manual_prs_merged: Number of manual PRs merged
            manual_ci_passed: Number of manual PRs that passed CI
            manual_rollbacks: Number of manual PRs rolled back
        """
        return QualityMetrics(
            ai_pr_merge_rate=((ai_prs_merged / ai_prs_created * 100) if ai_prs_created > 0 else 0),
            manual_pr_merge_rate=(
                (manual_prs_merged / manual_prs_created * 100) if manual_prs_created > 0 else 0
            ),
            ai_ci_pass_rate=((ai_ci_passed / ai_prs_created * 100) if ai_prs_created > 0 else 0),
            manual_ci_pass_rate=(
                (manual_ci_passed / manual_prs_created * 100) if manual_prs_created > 0 else 0
            ),
            ai_rollback_rate=((ai_rollbacks / ai_prs_merged * 100) if ai_prs_merged > 0 else 0),
            manual_rollback_rate=(
                (manual_rollbacks / manual_prs_merged * 100) if manual_prs_merged > 0 else 0
            ),
        )

    def calculate_productivity_metrics(
        self,
        tickets_auto: int,
        tickets_manual: int,
        prs_auto: int,
        prs_merged_auto: int,
        total_auto_resolution_time: timedelta,
        total_manual_resolution_time: timedelta,
    ) -> ProductivityMetrics:
        """
        Calculate productivity improvement metrics.

        Args:
            tickets_auto: Tickets processed automatically
            tickets_manual: Tickets processed manually
            prs_auto: PRs created automatically
            prs_merged_auto: Auto PRs merged
            total_auto_resolution_time: Sum of auto resolution times
            total_manual_resolution_time: Sum of manual resolution times
        """
        total_tickets = tickets_auto + tickets_manual

        return ProductivityMetrics(
            tickets_processed_auto=tickets_auto,
            tickets_processed_manual=tickets_manual,
            prs_created_auto=prs_auto,
            prs_merged_auto=prs_merged_auto,
            avg_resolution_time_auto=(
                total_auto_resolution_time / tickets_auto if tickets_auto > 0 else timedelta()
            ),
            avg_resolution_time_manual=(
                total_manual_resolution_time / tickets_manual if tickets_manual > 0 else timedelta()
            ),
            automation_rate=((tickets_auto / total_tickets * 100) if total_tickets > 0 else 0),
            developer_hours_freed=(
                self.calculate_time_savings(tickets_auto, tickets_auto, prs_auto).total_hours
            ),
        )

    def generate_report(
        self,
        organization_id: UUID,
        period_start: datetime,
        period_end: datetime,
        # Automation stats
        tickets_auto_triaged: int,
        tickets_auto_fixed: int,
        prs_auto_created: int,
        prs_auto_merged: int,
        # Manual stats for comparison
        tickets_manual: int = 0,
        prs_manual_created: int = 0,
        prs_manual_merged: int = 0,
        # Quality stats
        ai_ci_passed: int = 0,
        ai_rollbacks: int = 0,
        manual_ci_passed: int = 0,
        manual_rollbacks: int = 0,
        # Cost stats
        ai_api_cost: Decimal = Decimal("0"),
        platform_cost: Decimal = Decimal("0"),
        # Time stats
        total_auto_resolution_time: timedelta = timedelta(),
        total_manual_resolution_time: timedelta = timedelta(),
    ) -> ROIReport:
        """
        Generate comprehensive ROI report.

        Returns a complete ROI report with all metrics calculated.
        """
        # Calculate all metrics
        time_savings = self.calculate_time_savings(
            tickets_auto_triaged,
            tickets_auto_fixed,
            prs_auto_created,
        )

        cost_savings = self.calculate_cost_savings(
            time_savings,
            ai_api_cost,
            platform_cost,
        )

        quality_metrics = self.calculate_quality_metrics(
            prs_auto_created,
            prs_auto_merged,
            ai_ci_passed,
            ai_rollbacks,
            prs_manual_created,
            prs_manual_merged,
            manual_ci_passed,
            manual_rollbacks,
        )

        productivity_metrics = self.calculate_productivity_metrics(
            tickets_auto_fixed,
            tickets_manual,
            prs_auto_created,
            prs_auto_merged,
            total_auto_resolution_time,
            total_manual_resolution_time,
        )

        # Generate insights
        insights = self._generate_insights(
            time_savings, cost_savings, quality_metrics, productivity_metrics
        )

        recommendations = self._generate_recommendations(
            time_savings, cost_savings, quality_metrics, productivity_metrics
        )

        # Create headline stat
        if cost_savings.net_savings > 0:
            headline = f"Saved {cost_savings.currency.value} {cost_savings.net_savings:,.2f} and {time_savings.total_hours:.1f} developer hours"
        else:
            headline = f"Saved {time_savings.total_hours:.1f} developer hours with {productivity_metrics.automation_rate:.0f}% automation rate"

        return ROIReport(
            organization_id=organization_id,
            period_start=period_start,
            period_end=period_end,
            time_savings=time_savings,
            cost_savings=cost_savings,
            quality_metrics=quality_metrics,
            productivity_metrics=productivity_metrics,
            headline_stat=headline,
            key_insights=insights,
            recommendations=recommendations,
        )

    def _generate_insights(
        self,
        time: TimeSavings,
        cost: CostSavings,
        quality: QualityMetrics,
        productivity: ProductivityMetrics,
    ) -> list[str]:
        """Generate key insights from metrics."""
        insights = []

        # Time insights
        if time.total_hours >= 40:
            insights.append(f"Equivalent of {time.total_hours / 40:.1f} developer-weeks saved")
        elif time.total_hours >= 8:
            insights.append(f"Saved {time.total_hours:.0f} developer hours")

        # Cost insights
        if cost.roi_percentage > 500:
            insights.append(f"ROI of {cost.roi_percentage:.0f}% - exceptional value")
        elif cost.roi_percentage > 200:
            insights.append(f"ROI of {cost.roi_percentage:.0f}% - strong return")

        # Quality insights
        if quality.ai_pr_merge_rate > quality.manual_pr_merge_rate:
            diff = quality.ai_pr_merge_rate - quality.manual_pr_merge_rate
            insights.append(f"AI PRs merge {diff:.0f}% more often than manual PRs")

        if quality.ai_rollback_rate < quality.manual_rollback_rate:
            insights.append("AI PRs have lower rollback rate than manual PRs")

        # Productivity insights
        if productivity.automation_rate >= 50:
            insights.append(
                f"{productivity.automation_rate:.0f}% of tickets automated - high efficiency"
            )

        if productivity.resolution_time_improvement > 50:
            insights.append(
                f"Resolution time improved by {productivity.resolution_time_improvement:.0f}%"
            )

        return insights[:5]  # Top 5 insights

    def _generate_recommendations(
        self,
        time: TimeSavings,
        cost: CostSavings,
        quality: QualityMetrics,
        productivity: ProductivityMetrics,
    ) -> list[str]:
        """Generate actionable recommendations."""
        recommendations = []

        # Low automation rate
        if productivity.automation_rate < 30:
            recommendations.append(
                "Increase automation rate by improving ticket descriptions and acceptance criteria"
            )

        # Low merge rate
        if quality.ai_pr_merge_rate < 70:
            recommendations.append(
                "Review AI PR rejection reasons - consider adjusting triage thresholds"
            )

        # High AI cost
        if cost.ai_cost > cost.developer_cost_saved * Decimal("0.5"):
            recommendations.append(
                "AI costs are high relative to savings - review model selection and token usage"
            )

        # Triage is main savings
        if time.triage_minutes > time.fix_minutes * 2:
            recommendations.append(
                "Most time saved is in triage - consider enabling more autonomous fixes"
            )

        # Good performance
        if cost.roi_percentage > 300 and productivity.automation_rate > 40:
            recommendations.append(
                "Strong performance! Consider expanding to more repositories or teams"
            )

        return recommendations[:3]  # Top 3 recommendations


class ROITracker:
    """
    Tracks ROI metrics over time for trend analysis.

    Features:
    - Daily/weekly/monthly snapshots
    - Trend calculation
    - Goal tracking
    - Anomaly detection
    """

    def __init__(self):
        self._snapshots: dict[UUID, list[ROIReport]] = {}

    def add_snapshot(self, report: ROIReport) -> None:
        """Add a report snapshot for tracking."""
        org_id = report.organization_id
        if org_id not in self._snapshots:
            self._snapshots[org_id] = []
        self._snapshots[org_id].append(report)

    def get_trend(
        self,
        organization_id: UUID,
        metric: str,
        periods: int = 12,
    ) -> list[dict[str, Any]]:
        """
        Get trend data for a specific metric.

        Args:
            organization_id: Organization ID
            metric: Metric name (e.g., "time_savings.total_hours")
            periods: Number of periods to return
        """
        snapshots = self._snapshots.get(organization_id, [])[-periods:]

        trend = []
        for report in snapshots:
            value = self._extract_metric(report, metric)
            trend.append(
                {
                    "period_start": report.period_start.isoformat(),
                    "period_end": report.period_end.isoformat(),
                    "value": value,
                }
            )

        return trend

    def _extract_metric(self, report: ROIReport, metric: str) -> Any:
        """Extract a metric value from a report using dot notation."""
        parts = metric.split(".")
        obj: Any = report

        for part in parts:
            if hasattr(obj, part):
                obj = getattr(obj, part)
            elif isinstance(obj, dict) and part in obj:
                obj = obj[part]
            else:
                return None

        return obj

    def compare_periods(
        self,
        organization_id: UUID,
        current_report: ROIReport,
        previous_report: ROIReport | None = None,
    ) -> dict[str, Any]:
        """Compare two reporting periods."""
        if previous_report is None:
            snapshots = self._snapshots.get(organization_id, [])
            if len(snapshots) < 2:
                return {"comparison_available": False}
            previous_report = snapshots[-2]

        return {
            "comparison_available": True,
            "time_savings_change": (
                current_report.time_savings.total_minutes
                - previous_report.time_savings.total_minutes
            ),
            "cost_savings_change": float(
                current_report.cost_savings.net_savings - previous_report.cost_savings.net_savings
            ),
            "automation_rate_change": (
                current_report.productivity_metrics.automation_rate
                - previous_report.productivity_metrics.automation_rate
            ),
            "period": {
                "current": {
                    "start": current_report.period_start.isoformat(),
                    "end": current_report.period_end.isoformat(),
                },
                "previous": {
                    "start": previous_report.period_start.isoformat(),
                    "end": previous_report.period_end.isoformat(),
                },
            },
        }
