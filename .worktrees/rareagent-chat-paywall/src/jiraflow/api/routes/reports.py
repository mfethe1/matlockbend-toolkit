"""
Reports API routes.
Endpoints for generating and scheduling reports.
"""

from datetime import UTC, datetime, timedelta
from typing import Any

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from jiraflow.auth.dependencies import get_current_user, require_permission
from jiraflow.reports import (
    ReportConfig,
    ReportFormatter,
    ReportFrequency,
    ReportType,
    report_scheduler,
)

logger = structlog.get_logger()

router = APIRouter(prefix="/reports", tags=["Reports"])


class GenerateReportRequest(BaseModel):
    """Request to generate a report."""

    report_type: ReportType
    period_start: datetime | None = None
    period_end: datetime | None = None
    format: str = Field(default="json", pattern="^(json|html|slack)$")


class GenerateReportResponse(BaseModel):
    """Generated report response."""

    report_id: str
    report_type: ReportType
    period_start: datetime
    period_end: datetime
    generated_at: datetime
    summary: dict[str, Any]
    sections: list[dict[str, Any]]
    html: str | None = None


class ScheduleReportRequest(BaseModel):
    """Request to schedule a recurring report."""

    name: str = Field(min_length=1, max_length=100)
    report_type: ReportType
    frequency: ReportFrequency
    delivery_hour: int = Field(default=9, ge=0, le=23)
    delivery_day: int = Field(default=1, ge=0, le=6)  # 0=Monday
    delivery_providers: list[str] = Field(default_factory=lambda: ["email"])
    recipients: list[str] = Field(default_factory=list)
    timezone: str = Field(default="UTC")


class ScheduledReportResponse(BaseModel):
    """Scheduled report response."""

    id: str
    name: str
    report_type: ReportType
    frequency: ReportFrequency
    enabled: bool
    next_run_at: datetime | None
    last_sent_at: datetime | None


@router.post("/generate", response_model=GenerateReportResponse)
async def generate_report(
    request: GenerateReportRequest,
    user=Depends(get_current_user),
):
    """
    Generate a report on-demand.

    Generates a report for the specified type and period.
    Default period is last 24 hours for daily, 7 days for weekly.

    **Report Types:**
    - `triage_summary` - Triage activity and scores
    - `agent_activity` - Agent runs and PR generation
    - `usage_summary` - API and resource usage
    - `pr_summary` - Pull request statistics
    """
    await require_permission(user, "reports:read")

    # Default period based on report type
    now = datetime.now(UTC)
    period_end = request.period_end or now

    if request.period_start:
        period_start = request.period_start
    else:
        period_start = period_end - timedelta(days=7)

    # Create config for generation
    config = ReportConfig(
        id=f"adhoc-{user.organization_id}-{now.timestamp()}",
        organization_id=user.organization_id,
        name="Ad-hoc Report",
        report_type=request.report_type,
        frequency=ReportFrequency.DAILY,
    )

    # Generate report
    report = await report_scheduler.generate_report(config)
    report.period_start = period_start
    report.period_end = period_end

    # Format if requested
    formatter = ReportFormatter()
    html_content = None

    if request.format == "html":
        html_content = formatter.to_html(report)

    return GenerateReportResponse(
        report_id=report.report_id,
        report_type=report.report_type,
        period_start=report.period_start,
        period_end=report.period_end,
        generated_at=report.generated_at,
        summary=report.summary,
        sections=report.sections,
        html=html_content,
    )


@router.post("/schedule", response_model=ScheduledReportResponse)
async def schedule_report(
    request: ScheduleReportRequest,
    user=Depends(get_current_user),
):
    """
    Schedule a recurring report.

    Creates a scheduled report that will be generated and delivered
    according to the specified frequency.
    """
    await require_permission(user, "reports:write")

    config = ReportConfig(
        id=f"scheduled-{user.organization_id}-{datetime.now().timestamp()}",
        organization_id=user.organization_id,
        name=request.name,
        report_type=request.report_type,
        frequency=request.frequency,
        delivery_hour=request.delivery_hour,
        delivery_day=request.delivery_day,
        delivery_providers=request.delivery_providers,
        recipients=request.recipients,
        timezone=request.timezone,
        enabled=True,
    )

    report_scheduler.add_report(config)

    return ScheduledReportResponse(
        id=config.id,
        name=config.name,
        report_type=config.report_type,
        frequency=config.frequency,
        enabled=config.enabled,
        next_run_at=config.next_run_at,
        last_sent_at=config.last_sent_at,
    )


@router.get("/scheduled", response_model=list[ScheduledReportResponse])
async def list_scheduled_reports(
    user=Depends(get_current_user),
):
    """List all scheduled reports for the organization."""
    await require_permission(user, "reports:read")

    # Filter by organization
    reports = [
        config
        for config in report_scheduler._configs.values()
        if config.organization_id == user.organization_id
    ]

    return [
        ScheduledReportResponse(
            id=config.id,
            name=config.name,
            report_type=config.report_type,
            frequency=config.frequency,
            enabled=config.enabled,
            next_run_at=config.next_run_at,
            last_sent_at=config.last_sent_at,
        )
        for config in reports
    ]


@router.get("/scheduled/{report_id}", response_model=ScheduledReportResponse)
async def get_scheduled_report(
    report_id: str,
    user=Depends(get_current_user),
):
    """Get a specific scheduled report."""
    await require_permission(user, "reports:read")

    config = report_scheduler._configs.get(report_id)

    if not config or config.organization_id != user.organization_id:
        raise HTTPException(status_code=404, detail="Report not found")

    return ScheduledReportResponse(
        id=config.id,
        name=config.name,
        report_type=config.report_type,
        frequency=config.frequency,
        enabled=config.enabled,
        next_run_at=config.next_run_at,
        last_sent_at=config.last_sent_at,
    )


@router.patch("/scheduled/{report_id}")
async def update_scheduled_report(
    report_id: str,
    enabled: bool | None = Query(None),
    user=Depends(get_current_user),
):
    """Update a scheduled report."""
    await require_permission(user, "reports:write")

    config = report_scheduler._configs.get(report_id)

    if not config or config.organization_id != user.organization_id:
        raise HTTPException(status_code=404, detail="Report not found")

    if enabled is not None:
        config.enabled = enabled

    return {"message": "Report updated", "report_id": report_id}


@router.delete("/scheduled/{report_id}")
async def delete_scheduled_report(
    report_id: str,
    user=Depends(get_current_user),
):
    """Delete a scheduled report."""
    await require_permission(user, "reports:write")

    config = report_scheduler._configs.get(report_id)

    if not config or config.organization_id != user.organization_id:
        raise HTTPException(status_code=404, detail="Report not found")

    report_scheduler.remove_report(report_id)

    return {"message": "Report deleted", "report_id": report_id}


@router.post("/scheduled/{report_id}/run")
async def run_scheduled_report_now(
    report_id: str,
    user=Depends(get_current_user),
):
    """Manually run a scheduled report now."""
    await require_permission(user, "reports:write")

    config = report_scheduler._configs.get(report_id)

    if not config or config.organization_id != user.organization_id:
        raise HTTPException(status_code=404, detail="Report not found")

    report = await report_scheduler.generate_report(config)
    await report_scheduler.deliver_report(report, config)

    return {
        "message": "Report generated and delivered",
        "report_id": report.report_id,
    }
