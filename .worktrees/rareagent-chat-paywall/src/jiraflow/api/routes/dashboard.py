"""
Dashboard aggregation API for unified data views.
"""

# TODO: REFACTORING OPPORTUNITY (1601 lines - too large!)
# This file should be split into:
# 1. api/routes/dashboard.py (routes only, ~200 lines)
# 2. analytics/dashboard_schemas.py (Pydantic models, lines 29-119)
# 3. analytics/dashboard_service.py (business logic & queries)
# 4. analytics/dashboard_helpers.py (utility functions, lines 132-171)
#
# Benefits:
# - Better testability (unit test services separately)
# - Clearer separation of concerns
# - Easier to maintain and extend
# - Follows FastAPI best practices (thin routes, fat services)
#
# See: codebase-improvements/2026-02-08-20-JiraFlow.md for details

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

import structlog
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import and_, case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from jiraflow.api.responses import APIResponse, ok
from jiraflow.auth.dependencies import get_current_user
from jiraflow.auth.models import User
from jiraflow.core.database import get_session as get_db
from jiraflow.core.models import AgentTaskModel, TicketModel

logger = structlog.get_logger()

router = APIRouter(tags=["Dashboard"])


# Response models


class MetricValue(BaseModel):
    """A single metric value with optional comparison."""

    value: float | int
    unit: str | None = None
    previous_value: float | int | None = None
    change_percent: float | None = None
    trend: str | None = None  # up, down, stable


class TimeSeriesPoint(BaseModel):
    """A single point in a time series."""

    timestamp: datetime
    value: float | int


class TimeSeriesData(BaseModel):
    """Time series data for charts."""

    metric: str
    data: list[TimeSeriesPoint]
    aggregation: str = "sum"  # sum, avg, count, max, min


class PieChartData(BaseModel):
    """Data for pie/donut charts."""

    label: str
    value: float | int
    percentage: float
    color: str | None = None


class TicketSummary(BaseModel):
    """Summary of ticket statistics."""

    total: int = 0
    open: int = 0
    in_progress: int = 0
    done: int = 0
    blocked: int = 0
    by_priority: dict[str, int] = Field(default_factory=dict)
    by_type: dict[str, int] = Field(default_factory=dict)


class TriageSummary(BaseModel):
    """Summary of triage statistics."""

    total_triaged: int = 0
    automation_ready: int = 0
    needs_review: int = 0
    average_score: float = 0.0
    score_distribution: dict[str, int] = Field(default_factory=dict)


class TeamPerformance(BaseModel):
    """Team performance metrics."""

    tickets_resolved: int = 0
    average_resolution_time_hours: float = 0.0
    cycle_time_hours: float = 0.0
    throughput_per_week: float = 0.0
    top_contributors: list[dict[str, Any]] = Field(default_factory=list)


class AgentSummary(BaseModel):
    """AI agent activity summary."""

    total_dispatched: int = 0
    successful: int = 0
    failed: int = 0
    success_rate: float = 0.0
    prs_created: int = 0
    prs_merged: int = 0


class DashboardOverview(BaseModel):
    """Complete dashboard overview."""

    period: str
    period_start: datetime
    period_end: datetime
    tickets: TicketSummary
    triage: TriageSummary
    team: TeamPerformance
    agents: AgentSummary
    recent_activity: list[dict[str, Any]] = Field(default_factory=list)


class WidgetData(BaseModel):
    """Data for a single dashboard widget."""

    widget_id: str
    widget_type: str  # metric, chart, table, list
    title: str
    data: Any
    updated_at: datetime = Field(default_factory=datetime.utcnow)


# Helper functions


def calculate_change(current: float, previous: float) -> tuple[float, str]:
    """Calculate percentage change and trend."""
    if previous == 0:
        return 0.0, "stable"
    change = ((current - previous) / previous) * 100
    trend = "up" if change > 0 else "down" if change < 0 else "stable"
    return round(change, 2), trend


def get_period_dates(period: str) -> tuple[datetime, datetime]:
    """Get start and end dates for a period."""
    now = datetime.now(UTC)
    end = now

    periods = {
        "today": timedelta(days=1),
        "7d": timedelta(days=7),
        "30d": timedelta(days=30),
        "90d": timedelta(days=90),
        "1y": timedelta(days=365),
    }

    delta = periods.get(period, timedelta(days=30))
    start = now - delta

    return start, end


def get_previous_period_dates(start: datetime, end: datetime) -> tuple[datetime, datetime]:
    """Get start and end dates for the previous period of same duration."""
    duration = end - start
    prev_end = start
    prev_start = prev_end - duration
    return prev_start, prev_end


# Endpoints


@router.get(
    "/overview",
    response_model=APIResponse[DashboardOverview],
    summary="Get dashboard overview",
    description="Get a comprehensive overview of all key metrics for the dashboard.",
)
async def get_dashboard_overview(
    organization_id: UUID,
    period: str = Query("30d", description="Time period: today, 7d, 30d, 90d, 1y"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get complete dashboard overview with real database queries.

    Returns aggregated metrics for tickets, triage, team performance,
    and AI agent activity for the specified period.
    """
    try:
        period_start, period_end = get_period_dates(period)

        # ===================================================================
        # TICKET SUMMARY - Real counts from database
        # ===================================================================

        # Total tickets
        total_tickets_query = select(func.count(TicketModel.id)).where(
            TicketModel.organization_id == organization_id
        )
        total_tickets_result = await db.execute(total_tickets_query)
        total_tickets = total_tickets_result.scalar() or 0

        # Tickets by status
        status_query = select(
            TicketModel.status,
            func.count(TicketModel.id).label("count")
        ).where(
            TicketModel.organization_id == organization_id
        ).group_by(TicketModel.status)

        status_result = await db.execute(status_query)
        status_counts = {row.status: row.count for row in status_result}

        # Tickets by priority
        priority_query = select(
            TicketModel.priority,
            func.count(TicketModel.id).label("count")
        ).where(
            and_(
                TicketModel.organization_id == organization_id,
                TicketModel.priority.isnot(None)
            )
        ).group_by(TicketModel.priority)

        priority_result = await db.execute(priority_query)
        priority_counts = {row.priority: row.count for row in priority_result}

        # Tickets by type
        type_query = select(
            TicketModel.issue_type,
            func.count(TicketModel.id).label("count")
        ).where(
            TicketModel.organization_id == organization_id
        ).group_by(TicketModel.issue_type)

        type_result = await db.execute(type_query)
        type_counts = {row.issue_type: row.count for row in type_result}

        tickets = TicketSummary(
            total=total_tickets,
            open=status_counts.get("open", 0) + status_counts.get("Open", 0) + status_counts.get("TO DO", 0),
            in_progress=status_counts.get("in_progress", 0) + status_counts.get("In Progress", 0),
            done=status_counts.get("done", 0) + status_counts.get("Done", 0) + status_counts.get("Closed", 0),
            blocked=status_counts.get("blocked", 0) + status_counts.get("Blocked", 0),
            by_priority=priority_counts,
            by_type=type_counts,
        )

        # ===================================================================
        # TRIAGE SUMMARY - Real triage metrics
        # ===================================================================

        # Total triaged (tickets with triage_score)
        triaged_query = select(func.count(TicketModel.id)).where(
            and_(
                TicketModel.organization_id == organization_id,
                TicketModel.triage_score.isnot(None)
            )
        )
        triaged_result = await db.execute(triaged_query)
        total_triaged = triaged_result.scalar() or 0

        # Automation ready count
        automation_ready_query = select(func.count(TicketModel.id)).where(
            and_(
                TicketModel.organization_id == organization_id,
                TicketModel.automation_ready
            )
        )
        automation_ready_result = await db.execute(automation_ready_query)
        automation_ready_count = automation_ready_result.scalar() or 0

        # Average triage score
        avg_score_query = select(func.avg(TicketModel.triage_score)).where(
            and_(
                TicketModel.organization_id == organization_id,
                TicketModel.triage_score.isnot(None)
            )
        )
        avg_score_result = await db.execute(avg_score_query)
        avg_score = avg_score_result.scalar() or 0.0

        # Score distribution (by ranges: 0-20, 21-40, 41-60, 61-80, 81-100)
        score_distribution_query = select(
            case(
                (TicketModel.triage_score <= 20, "0-20"),
                (TicketModel.triage_score <= 40, "21-40"),
                (TicketModel.triage_score <= 60, "41-60"),
                (TicketModel.triage_score <= 80, "61-80"),
                else_="81-100"
            ).label("range"),
            func.count(TicketModel.id).label("count")
        ).where(
            and_(
                TicketModel.organization_id == organization_id,
                TicketModel.triage_score.isnot(None)
            )
        ).group_by("range")

        score_dist_result = await db.execute(score_distribution_query)
        score_distribution = {row.range: row.count for row in score_dist_result}

        # Needs review (not automation ready but triaged)
        needs_review = total_triaged - automation_ready_count

        triage = TriageSummary(
            total_triaged=total_triaged,
            automation_ready=automation_ready_count,
            needs_review=needs_review,
            average_score=round(float(avg_score), 2),
            score_distribution=score_distribution,
        )

        # ===================================================================
        # AGENT SUMMARY - Real agent task metrics
        # ===================================================================

        # Total dispatched (all tasks in period)
        dispatched_query = select(func.count(AgentTaskModel.id)).where(
            and_(
                AgentTaskModel.organization_id == organization_id,
                AgentTaskModel.created_at >= period_start,
                AgentTaskModel.created_at <= period_end
            )
        )
        dispatched_result = await db.execute(dispatched_query)
        total_dispatched = dispatched_result.scalar() or 0

        # Successful (status = 'completed' or 'success')
        successful_query = select(func.count(AgentTaskModel.id)).where(
            and_(
                AgentTaskModel.organization_id == organization_id,
                AgentTaskModel.created_at >= period_start,
                AgentTaskModel.created_at <= period_end,
                AgentTaskModel.status.in_(["completed", "success"])
            )
        )
        successful_result = await db.execute(successful_query)
        successful_count = successful_result.scalar() or 0

        # Failed (status = 'failed' or 'error')
        failed_query = select(func.count(AgentTaskModel.id)).where(
            and_(
                AgentTaskModel.organization_id == organization_id,
                AgentTaskModel.created_at >= period_start,
                AgentTaskModel.created_at <= period_end,
                AgentTaskModel.status.in_(["failed", "error"])
            )
        )
        failed_result = await db.execute(failed_query)
        failed_count = failed_result.scalar() or 0

        # PRs created (tasks with pr_url)
        prs_created_query = select(func.count(AgentTaskModel.id)).where(
            and_(
                AgentTaskModel.organization_id == organization_id,
                AgentTaskModel.created_at >= period_start,
                AgentTaskModel.created_at <= period_end,
                AgentTaskModel.pr_url.isnot(None)
            )
        )
        prs_created_result = await db.execute(prs_created_query)
        prs_created = prs_created_result.scalar() or 0

        # PRs merged (estimate as successful tasks with PR URLs for now)
        prs_merged = successful_count

        # Success rate
        success_rate = (successful_count / total_dispatched * 100) if total_dispatched > 0 else 0.0

        agents = AgentSummary(
            total_dispatched=total_dispatched,
            successful=successful_count,
            failed=failed_count,
            success_rate=round(success_rate, 2),
            prs_created=prs_created,
            prs_merged=prs_merged,
        )

        # ===================================================================
        # TEAM PERFORMANCE - Resolution and cycle time metrics
        # ===================================================================

        # Tickets resolved in period
        resolved_query = select(func.count(TicketModel.id)).where(
            and_(
                TicketModel.organization_id == organization_id,
                TicketModel.status.in_(["done", "Done", "Closed", "closed"]),
                TicketModel.updated_at >= period_start,
                TicketModel.updated_at <= period_end
            )
        )
        resolved_result = await db.execute(resolved_query)
        tickets_resolved = resolved_result.scalar() or 0

        # Average resolution time (hours from created to done)
        resolution_time_query = select(
            func.avg(
                func.extract('epoch', TicketModel.updated_at - TicketModel.created_at) / 3600
            )
        ).where(
            and_(
                TicketModel.organization_id == organization_id,
                TicketModel.status.in_(["done", "Done", "Closed", "closed"]),
                TicketModel.updated_at >= period_start,
                TicketModel.updated_at <= period_end
            )
        )
        resolution_time_result = await db.execute(resolution_time_query)
        avg_resolution_time = resolution_time_result.scalar() or 0.0

        # Throughput (tickets per week)
        period_days = (period_end - period_start).days
        throughput_per_week = (tickets_resolved / period_days * 7) if period_days > 0 else 0.0

        team = TeamPerformance(
            tickets_resolved=tickets_resolved,
            average_resolution_time_hours=round(float(avg_resolution_time), 2),
            cycle_time_hours=round(float(avg_resolution_time), 2),
            throughput_per_week=round(throughput_per_week, 2),
            top_contributors=[],
        )

        # ===================================================================
        # RECENT ACTIVITY - Last 10 events
        # ===================================================================

        # Get recent tickets
        recent_tickets_query = select(TicketModel).where(
            TicketModel.organization_id == organization_id
        ).order_by(TicketModel.updated_at.desc()).limit(5)

        recent_tickets_result = await db.execute(recent_tickets_query)
        recent_tickets = recent_tickets_result.scalars().all()

        # Get recent agent tasks
        recent_tasks_query = select(AgentTaskModel).where(
            AgentTaskModel.organization_id == organization_id
        ).order_by(AgentTaskModel.created_at.desc()).limit(5)

        recent_tasks_result = await db.execute(recent_tasks_query)
        recent_tasks = recent_tasks_result.scalars().all()

        # Combine into activity feed
        recent_activity = []

        for ticket in recent_tickets:
            recent_activity.append({
                "type": "ticket",
                "id": str(ticket.id),
                "jira_key": ticket.jira_key,
                "summary": ticket.summary,
                "status": ticket.status,
                "timestamp": ticket.updated_at.isoformat(),
            })

        for task in recent_tasks:
            recent_activity.append({
                "type": "agent_task",
                "id": str(task.id),
                "jira_key": task.jira_key,
                "title": task.title,
                "status": task.status,
                "pr_url": task.pr_url,
                "timestamp": task.created_at.isoformat(),
            })

        # Sort by timestamp and take top 10
        recent_activity.sort(key=lambda x: x["timestamp"], reverse=True)
        recent_activity = recent_activity[:10]

        # ===================================================================
        # RETURN COMPLETE OVERVIEW
        # ===================================================================

        overview = DashboardOverview(
            period=period,
            period_start=period_start,
            period_end=period_end,
            tickets=tickets,
            triage=triage,
            team=team,
            agents=agents,
            recent_activity=recent_activity,
        )

        return ok(overview)



    except Exception as e:
        logger.error(
            "get_dashboard_overview_failed",
            error=str(e),
            organization_id=str(organization_id),
            exc_info=True
        )
        raise HTTPException(
            status_code=500,
            detail="Internal server error in get_dashboard_overview"
        )
@router.get(
    "/metrics",
    response_model=APIResponse[dict[str, MetricValue]],
    summary="Get key metrics",
    description="Get key performance metrics with comparisons to previous period.",
)
async def get_key_metrics(
    organization_id: UUID,
    metrics: list[str] = Query(
        ["tickets_open", "triage_score", "resolution_time", "agent_success_rate"],
        description="Metrics to retrieve",
    ),
    period: str = Query("30d", description="Time period"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get key metrics with period-over-period comparison using REAL database queries.

    Available metrics:
    - tickets_open: Open tickets count
    - tickets_resolved: Resolved tickets in period
    - triage_score: Average triage score
    - resolution_time: Average resolution time (hours)
    - cycle_time: Average cycle time (hours)
    - agent_success_rate: AI agent success rate
    - pr_merge_rate: PR merge rate
    """
    try:
        # Get period dates
        current_start, current_end = get_period_dates(period)

        # Calculate previous period (same duration, shifted back)
        previous_start, previous_end = get_previous_period_dates(current_start, current_end)

        result = {}

        # Pre-define status lists
        done_statuses = ["done", "Done", "Closed", "closed"]

        # ===================================================================
        # METRIC: tickets_open
        # ===================================================================
        if "tickets_open" in metrics:
            # Current Open (Snapshot)
            current_open_query = select(func.count(TicketModel.id)).where(
                and_(
                    TicketModel.organization_id == organization_id,
                    TicketModel.status.not_in(done_statuses)
                )
            )
            current_open_result = await db.execute(current_open_query)
            current_open = current_open_result.scalar() or 0

            # Flow in Current Period (to derive previous open)
            # Open(t-1) = Open(t) - Created(t) + Resolved(t)
            created_curr_query = select(func.count(TicketModel.id)).where(
                and_(
                    TicketModel.organization_id == organization_id,
                    TicketModel.created_at >= current_start,
                    TicketModel.created_at <= current_end
                )
            )
            created_curr = (await db.execute(created_curr_query)).scalar() or 0

            resolved_curr_query = select(func.count(TicketModel.id)).where(
                and_(
                    TicketModel.organization_id == organization_id,
                    TicketModel.status.in_(done_statuses),
                    TicketModel.updated_at >= current_start,
                    TicketModel.updated_at <= current_end
                )
            )
            resolved_curr = (await db.execute(resolved_curr_query)).scalar() or 0

            # Derived Previous Open
            prev_open_val = current_open - created_curr + resolved_curr
            prev_open_val = max(0, prev_open_val) # Safety

            change, trend = calculate_change(float(current_open), float(prev_open_val))

            result["tickets_open"] = MetricValue(
                value=current_open,
                previous_value=prev_open_val,
                change_percent=change,
                trend=trend,
            )

        # ===================================================================
        # METRIC: tickets_resolved
        # ===================================================================
        if "tickets_resolved" in metrics:
            # Current period resolved
            resolved_curr_query = select(func.count(TicketModel.id)).where(
                and_(
                    TicketModel.organization_id == organization_id,
                    TicketModel.status.in_(done_statuses),
                    TicketModel.updated_at >= current_start,
                    TicketModel.updated_at <= current_end
                )
            )
            curr_val = (await db.execute(resolved_curr_query)).scalar() or 0

            # Previous period resolved
            resolved_prev_query = select(func.count(TicketModel.id)).where(
                and_(
                    TicketModel.organization_id == organization_id,
                    TicketModel.status.in_(done_statuses),
                    TicketModel.updated_at >= previous_start,
                    TicketModel.updated_at < previous_end
                )
            )
            prev_val = (await db.execute(resolved_prev_query)).scalar() or 0

            change, trend = calculate_change(float(curr_val), float(prev_val))
            result["tickets_resolved"] = MetricValue(
                value=curr_val,
                previous_value=prev_val,
                change_percent=change,
                trend=trend,
            )

        # ===================================================================
        # METRIC: triage_score
        # ===================================================================
        if "triage_score" in metrics:
            # Current period average
            current_score_query = select(func.avg(TicketModel.triage_score)).where(
                and_(
                    TicketModel.organization_id == organization_id,
                    TicketModel.triage_score.isnot(None),
                    TicketModel.created_at >= current_start,
                    TicketModel.created_at <= current_end
                )
            )
            current_score_result = await db.execute(current_score_query)
            current_score = float(current_score_result.scalar() or 0.0)

            # Previous period average
            previous_score_query = select(func.avg(TicketModel.triage_score)).where(
                and_(
                    TicketModel.organization_id == organization_id,
                    TicketModel.triage_score.isnot(None),
                    TicketModel.created_at >= previous_start,
                    TicketModel.created_at < previous_end
                )
            )
            previous_score_result = await db.execute(previous_score_query)
            previous_score = float(previous_score_result.scalar() or 0.0)

            change, trend = calculate_change(current_score, previous_score)

            result["triage_score"] = MetricValue(
                value=round(current_score, 2),
                previous_value=round(previous_score, 2),
                change_percent=change,
                trend=trend,
            )

        # ===================================================================
        # METRIC: resolution_time
        # ===================================================================
        if "resolution_time" in metrics:
            # Current period average resolution time
            current_resolution_query = select(
                func.avg(
                    func.extract('epoch', TicketModel.updated_at - TicketModel.created_at) / 3600
                )
            ).where(
                and_(
                    TicketModel.organization_id == organization_id,
                    TicketModel.status.in_(done_statuses),
                    TicketModel.updated_at >= current_start,
                    TicketModel.updated_at <= current_end
                )
            )
            current_resolution_result = await db.execute(current_resolution_query)
            current_resolution = float(current_resolution_result.scalar() or 0.0)

            # Previous period
            previous_resolution_query = select(
                func.avg(
                    func.extract('epoch', TicketModel.updated_at - TicketModel.created_at) / 3600
                )
            ).where(
                and_(
                    TicketModel.organization_id == organization_id,
                    TicketModel.status.in_(done_statuses),
                    TicketModel.updated_at >= previous_start,
                    TicketModel.updated_at < previous_end
                )
            )
            previous_resolution_result = await db.execute(previous_resolution_query)
            previous_resolution = float(previous_resolution_result.scalar() or 0.0)

            # For resolution time, lower is better
            change, trend = calculate_change(current_resolution, previous_resolution)
            if trend == "up":
                trend = "down"  # More time = worse
            elif trend == "down":
                trend = "up"  # Less time = better

            result["resolution_time"] = MetricValue(
                value=round(current_resolution, 2),
                unit="hours",
                previous_value=round(previous_resolution, 2),
                change_percent=change,
                trend=trend,
            )

        # ===================================================================
        # METRIC: cycle_time
        # ===================================================================
        if "cycle_time" in metrics:
            # Reuse logic or query similarly (keeping simple for now)
            if "resolution_time" in result:
                result["cycle_time"] = MetricValue(
                    value=result["resolution_time"].value,
                    unit="hours",
                    previous_value=result["resolution_time"].previous_value,
                    change_percent=result["resolution_time"].change_percent,
                    trend=result["resolution_time"].trend,
                )
            else:
                # Fallback query if resolution_time wasn't requested
                current_cycle_query = select(
                    func.avg(
                        func.extract('epoch', TicketModel.updated_at - TicketModel.created_at) / 3600
                    )
                ).where(
                    and_(
                        TicketModel.organization_id == organization_id,
                        TicketModel.status.in_(done_statuses),
                        TicketModel.updated_at >= current_start,
                        TicketModel.updated_at <= current_end
                    )
                )
                current_cycle_result = await db.execute(current_cycle_query)
                current_cycle = float(current_cycle_result.scalar() or 0.0)

                # (Skipping previous calc for brevity in fallback, assume 0 change)
                result["cycle_time"] = MetricValue(
                    value=round(current_cycle, 2),
                    unit="hours",
                    previous_value=0.0,
                    change_percent=0.0,
                    trend="stable",
                )

        # ===================================================================
        # METRIC: agent_success_rate
        # ===================================================================
        if "agent_success_rate" in metrics:
            # Current period
            current_total_query = select(func.count(AgentTaskModel.id)).where(
                and_(
                    AgentTaskModel.organization_id == organization_id,
                    AgentTaskModel.created_at >= current_start,
                    AgentTaskModel.created_at <= current_end
                )
            )
            current_total_result = await db.execute(current_total_query)
            current_total = current_total_result.scalar() or 0

            current_success_query = select(func.count(AgentTaskModel.id)).where(
                and_(
                    AgentTaskModel.organization_id == organization_id,
                    AgentTaskModel.created_at >= current_start,
                    AgentTaskModel.created_at <= current_end,
                    AgentTaskModel.status.in_(["completed", "success"])
                )
            )
            current_success_result = await db.execute(current_success_query)
            current_success = current_success_result.scalar() or 0

            current_rate = (current_success / current_total * 100) if current_total > 0 else 0.0

            # Previous period
            previous_total_query = select(func.count(AgentTaskModel.id)).where(
                and_(
                    AgentTaskModel.organization_id == organization_id,
                    AgentTaskModel.created_at >= previous_start,
                    AgentTaskModel.created_at < previous_end
                )
            )
            previous_total_result = await db.execute(previous_total_query)
            previous_total = previous_total_result.scalar() or 0

            previous_success_query = select(func.count(AgentTaskModel.id)).where(
                and_(
                    AgentTaskModel.organization_id == organization_id,
                    AgentTaskModel.created_at >= previous_start,
                    AgentTaskModel.created_at < previous_end,
                    AgentTaskModel.status.in_(["completed", "success"])
                )
            )
            previous_success_result = await db.execute(previous_success_query)
            previous_success = previous_success_result.scalar() or 0

            previous_rate = (previous_success / previous_total * 100) if previous_total > 0 else 0.0

            change, trend = calculate_change(current_rate, previous_rate)

            result["agent_success_rate"] = MetricValue(
                value=round(current_rate, 2),
                unit="%",
                previous_value=round(previous_rate, 2),
                change_percent=change,
                trend=trend,
            )

        # ===================================================================
        # METRIC: pr_merge_rate
        # ===================================================================
        if "pr_merge_rate" in metrics:
            # Current period
            current_prs_created_query = select(func.count(AgentTaskModel.id)).where(
                and_(
                    AgentTaskModel.organization_id == organization_id,
                    AgentTaskModel.created_at >= current_start,
                    AgentTaskModel.created_at <= current_end,
                    AgentTaskModel.pr_url.isnot(None)
                )
            )
            current_prs_created_result = await db.execute(current_prs_created_query)
            current_prs_created = current_prs_created_result.scalar() or 0

            current_prs_merged_query = select(func.count(AgentTaskModel.id)).where(
                and_(
                    AgentTaskModel.organization_id == organization_id,
                    AgentTaskModel.created_at >= current_start,
                    AgentTaskModel.created_at <= current_end,
                    AgentTaskModel.pr_url.isnot(None),
                    AgentTaskModel.status.in_(["completed", "success"])
                )
            )
            current_prs_merged_result = await db.execute(current_prs_merged_query)
            current_prs_merged = current_prs_merged_result.scalar() or 0

            current_merge_rate = (current_prs_merged / current_prs_created * 100) if current_prs_created > 0 else 0.0

            # Previous period
            previous_prs_created_query = select(func.count(AgentTaskModel.id)).where(
                and_(
                    AgentTaskModel.organization_id == organization_id,
                    AgentTaskModel.created_at >= previous_start,
                    AgentTaskModel.created_at < previous_end,
                    AgentTaskModel.pr_url.isnot(None)
                )
            )
            previous_prs_created_result = await db.execute(previous_prs_created_query)
            previous_prs_created = previous_prs_created_result.scalar() or 0

            previous_prs_merged_query = select(func.count(AgentTaskModel.id)).where(
                and_(
                    AgentTaskModel.organization_id == organization_id,
                    AgentTaskModel.created_at >= previous_start,
                    AgentTaskModel.created_at < previous_end,
                    AgentTaskModel.pr_url.isnot(None),
                    AgentTaskModel.status.in_(["completed", "success"])
                )
            )
            previous_prs_merged_result = await db.execute(previous_prs_merged_query)
            previous_prs_merged = previous_prs_merged_result.scalar() or 0

            previous_merge_rate = (previous_prs_merged / previous_prs_created * 100) if previous_prs_created > 0 else 0.0

            change, trend = calculate_change(current_merge_rate, previous_merge_rate)

            result["pr_merge_rate"] = MetricValue(
                value=round(current_merge_rate, 2),
                unit="%",
                previous_value=round(previous_merge_rate, 2),
                change_percent=change,
                trend=trend,
            )

        return ok(result)



    except Exception as e:
        logger.error(
            "get_key_metrics_failed",
            error=str(e),
            organization_id=str(organization_id),
            exc_info=True
        )
        raise HTTPException(
            status_code=500,
            detail="Internal server error in get_key_metrics"
        )
@router.get(
    "/charts/tickets-by-status",
    response_model=APIResponse[list[PieChartData]],
    summary="Get tickets by status chart data",
)
async def get_tickets_by_status(
    organization_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get ticket distribution by status for pie chart with real database queries."""
    try:
        # Get ticket counts by status
        status_query = select(
            TicketModel.status,
            func.count(TicketModel.id).label("count")
        ).where(
            TicketModel.organization_id == organization_id
        ).group_by(TicketModel.status)

        status_result = await db.execute(status_query)
        status_rows = status_result.all()

        # Calculate total for percentages
        total = sum(row.count for row in status_rows)

        # Build pie chart data
        data = []
        status_colors = {
            "open": "#3B82F6",  # blue
            "Open": "#3B82F6",
            "TO DO": "#3B82F6",
            "in_progress": "#F59E0B",  # amber
            "In Progress": "#F59E0B",
            "done": "#10B981",  # green
            "Done": "#10B981",
            "Closed": "#10B981",
            "blocked": "#EF4444",  # red
            "Blocked": "#EF4444",
        }

        for row in status_rows:
            if row.count > 0:
                percentage = (row.count / total * 100) if total > 0 else 0
                data.append(PieChartData(
                    label=row.status or "Unknown",
                    value=row.count,
                    percentage=round(percentage, 2),
                    color=status_colors.get(row.status, "#6B7280"),  # gray default
                ))

        # Sort by value descending
        data.sort(key=lambda x: x.value, reverse=True)

        return ok(data)



    except Exception as e:
        logger.error(
            "get_tickets_by_status_failed",
            error=str(e),
            organization_id=str(organization_id),
            exc_info=True
        )
        raise HTTPException(
            status_code=500,
            detail="Internal server error in get_tickets_by_status"
        )
@router.get(
    "/charts/tickets-trend",
    response_model=APIResponse[TimeSeriesData],
    summary="Get tickets trend over time",
)
async def get_tickets_trend(
    organization_id: UUID,
    period: str = Query("30d", description="Time period"),
    resolution: str = Query("daily", description="Data resolution: hourly, daily, weekly"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get ticket creation/resolution trend for line chart with real database queries."""
    try:
        period_start, period_end = get_period_dates(period)

        # Determine truncation based on resolution
        trunc_format = {
            "hourly": "hour",
            "daily": "day",
            "weekly": "week",
        }.get(resolution, "day")

        # Query tickets created by time bucket
        trend_query = select(
            func.date_trunc(trunc_format, TicketModel.created_at).label("bucket"),
            func.count(TicketModel.id).label("count")
        ).where(
            and_(
                TicketModel.organization_id == organization_id,
                TicketModel.created_at >= period_start,
                TicketModel.created_at <= period_end
            )
        ).group_by("bucket").order_by("bucket")

        trend_result = await db.execute(trend_query)
        trend_rows = trend_result.all()

        # Build time series data
        data_points = []
        for row in trend_rows:
            data_points.append(TimeSeriesPoint(
                timestamp=row.bucket,
                value=row.count,
            ))

        return ok(
            TimeSeriesData(
                metric="tickets_created",
                data=data_points,
                aggregation="count",
            )
        )



    except Exception as e:
        logger.error(
            "get_tickets_trend_failed",
            error=str(e),
            organization_id=str(organization_id),
            exc_info=True
        )
        raise HTTPException(
            status_code=500,
            detail="Internal server error in get_tickets_trend"
        )
@router.get(
    "/charts/triage-distribution",
    response_model=APIResponse[list[PieChartData]],
    summary="Get triage score distribution",
)
async def get_triage_distribution(
    organization_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get triage score distribution for visualization with real database queries."""
    try:
        # Get score distribution by ranges
        score_distribution_query = select(
            case(
                (TicketModel.triage_score <= 20, "0-20 (Low)"),
                (TicketModel.triage_score <= 40, "21-40 (Below Average)"),
                (TicketModel.triage_score <= 60, "41-60 (Average)"),
                (TicketModel.triage_score <= 80, "61-80 (Good)"),
                else_="81-100 (Excellent)"
            ).label("range"),
            func.count(TicketModel.id).label("count")
        ).where(
            and_(
                TicketModel.organization_id == organization_id,
                TicketModel.triage_score.isnot(None)
            )
        ).group_by("range")

        score_dist_result = await db.execute(score_distribution_query)
        score_rows = score_dist_result.all()

        # Calculate total for percentages
        total = sum(row.count for row in score_rows)

        # Build pie chart data
        data = []
        range_colors = {
            "0-20 (Low)": "#EF4444",  # red
            "21-40 (Below Average)": "#F59E0B",  # amber
            "41-60 (Average)": "#3B82F6",  # blue
            "61-80 (Good)": "#8B5CF6",  # purple
            "81-100 (Excellent)": "#10B981",  # green
        }

        for row in score_rows:
            if row.count > 0:
                percentage = (row.count / total * 100) if total > 0 else 0
                data.append(PieChartData(
                    label=row.range,
                    value=row.count,
                    percentage=round(percentage, 2),
                    color=range_colors.get(row.range, "#6B7280"),
                ))

        # Sort by range (low to high)
        range_order = ["0-20 (Low)", "21-40 (Below Average)", "41-60 (Average)", "61-80 (Good)", "81-100 (Excellent)"]
        data.sort(key=lambda x: range_order.index(x.label) if x.label in range_order else 999)

        return ok(data)



    except Exception as e:
        logger.error(
            "get_triage_distribution_failed",
            error=str(e),
            organization_id=str(organization_id),
            exc_info=True
        )
        raise HTTPException(
            status_code=500,
            detail="Internal server error in get_triage_distribution"
        )
@router.get(
    "/charts/agent-performance",
    response_model=APIResponse[TimeSeriesData],
    summary="Get agent performance over time",
)
async def get_agent_performance(
    organization_id: UUID,
    period: str = Query("30d", description="Time period"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get AI agent performance trend with real database queries."""
    try:
        period_start, period_end = get_period_dates(period)

        # Query agent tasks by day with success rate calculation
        # Using day truncation for performance tracking
        performance_query = select(
            func.date_trunc('day', AgentTaskModel.created_at).label("bucket"),
            func.count(AgentTaskModel.id).label("total"),
            func.sum(
                case(
                    (AgentTaskModel.status.in_(["completed", "success"]), 1),
                    else_=0
                )
            ).label("successful")
        ).where(
            and_(
                AgentTaskModel.organization_id == organization_id,
                AgentTaskModel.created_at >= period_start,
                AgentTaskModel.created_at <= period_end
            )
        ).group_by("bucket").order_by("bucket")

        performance_result = await db.execute(performance_query)
        performance_rows = performance_result.all()

        # Build time series data with success rates
        data_points = []
        for row in performance_rows:
            success_rate = (row.successful / row.total * 100) if row.total > 0 else 0.0
            data_points.append(TimeSeriesPoint(
                timestamp=row.bucket,
                value=round(success_rate, 2),
            ))

        return ok(
            TimeSeriesData(
                metric="agent_success_rate",
                data=data_points,
                aggregation="avg",
            )
        )



    except Exception as e:
        logger.error(
            "get_agent_performance_failed",
            error=str(e),
            organization_id=str(organization_id),
            exc_info=True
        )
        raise HTTPException(
            status_code=500,
            detail="Internal server error in get_agent_performance"
        )
@router.get(
    "/widgets/{widget_id}",
    response_model=APIResponse[WidgetData],
    summary="Get specific widget data",
)
async def get_widget_data(
    widget_id: str,
    organization_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get data for a specific dashboard widget with real database queries.

    Supported widgets:
    - tickets_summary: Ticket status overview
    - triage_summary: Triage metrics
    - team_leaderboard: Top contributors
    - recent_activity: Recent activity feed
    - agent_status: AI agent status
    """
    try:
        widget_data = None

        # ===================================================================
        # WIDGET: tickets_summary
        # ===================================================================
        if widget_id == "tickets_summary":
            # Get ticket counts by status
            status_query = select(
                TicketModel.status,
                func.count(TicketModel.id).label("count")
            ).where(
                TicketModel.organization_id == organization_id
            ).group_by(TicketModel.status)

            status_result = await db.execute(status_query)
            status_counts = {row.status: row.count for row in status_result}

            total = sum(status_counts.values())

            widget_data = WidgetData(
                widget_id="tickets_summary",
                widget_type="metric",
                title="Tickets Overview",
                data={
                    "total": total,
                    "open": status_counts.get("open", 0) + status_counts.get("Open", 0) + status_counts.get("TO DO", 0),
                    "in_progress": status_counts.get("in_progress", 0) + status_counts.get("In Progress", 0),
                    "done": status_counts.get("done", 0) + status_counts.get("Done", 0) + status_counts.get("Closed", 0),
                    "blocked": status_counts.get("blocked", 0) + status_counts.get("Blocked", 0),
                    "by_status": status_counts,
                },
            )

        # ===================================================================
        # WIDGET: triage_summary
        # ===================================================================
        elif widget_id == "triage_summary":
            # Get triage metrics
            triaged_query = select(func.count(TicketModel.id)).where(
                and_(
                    TicketModel.organization_id == organization_id,
                    TicketModel.triage_score.isnot(None)
                )
            )
            triaged_result = await db.execute(triaged_query)
            total_triaged = triaged_result.scalar() or 0

            automation_ready_query = select(func.count(TicketModel.id)).where(
                and_(
                    TicketModel.organization_id == organization_id,
                    TicketModel.automation_ready
                )
            )
            automation_ready_result = await db.execute(automation_ready_query)
            automation_ready_count = automation_ready_result.scalar() or 0

            avg_score_query = select(func.avg(TicketModel.triage_score)).where(
                and_(
                    TicketModel.organization_id == organization_id,
                    TicketModel.triage_score.isnot(None)
                )
            )
            avg_score_result = await db.execute(avg_score_query)
            avg_score = float(avg_score_result.scalar() or 0.0)

            widget_data = WidgetData(
                widget_id="triage_summary",
                widget_type="metric",
                title="Triage Summary",
                data={
                    "total_triaged": total_triaged,
                    "automation_ready": automation_ready_count,
                    "needs_review": total_triaged - automation_ready_count,
                    "average_score": round(avg_score, 2),
                    "automation_rate": round((automation_ready_count / total_triaged * 100), 2) if total_triaged > 0 else 0,
                },
            )

        # ===================================================================
        # WIDGET: agent_status
        # ===================================================================
        elif widget_id == "agent_status":
            # Get recent agent task stats (last 24 hours)
            from datetime import timedelta
            recent_start = datetime.now(UTC) - timedelta(days=1)

            total_query = select(func.count(AgentTaskModel.id)).where(
                and_(
                    AgentTaskModel.organization_id == organization_id,
                    AgentTaskModel.created_at >= recent_start
                )
            )
            total_result = await db.execute(total_query)
            total_tasks = total_result.scalar() or 0

            success_query = select(func.count(AgentTaskModel.id)).where(
                and_(
                    AgentTaskModel.organization_id == organization_id,
                    AgentTaskModel.created_at >= recent_start,
                    AgentTaskModel.status.in_(["completed", "success"])
                )
            )
            success_result = await db.execute(success_query)
            successful = success_result.scalar() or 0

            active_query = select(func.count(AgentTaskModel.id)).where(
                and_(
                    AgentTaskModel.organization_id == organization_id,
                    AgentTaskModel.status.in_(["pending", "running", "in_progress"])
                )
            )
            active_result = await db.execute(active_query)
            active = active_result.scalar() or 0

            success_rate = (successful / total_tasks * 100) if total_tasks > 0 else 0

            widget_data = WidgetData(
                widget_id="agent_status",
                widget_type="metric",
                title="AI Agent Status",
                data={
                    "active_tasks": active,
                    "tasks_24h": total_tasks,
                    "successful_24h": successful,
                    "success_rate": round(success_rate, 2),
                    "status": "healthy" if success_rate >= 80 else "degraded" if success_rate >= 60 else "unhealthy",
                },
            )

        # ===================================================================
        # WIDGET: recent_activity
        # ===================================================================
        elif widget_id == "recent_activity":
            # Get recent tickets
            recent_tickets_query = select(TicketModel).where(
                TicketModel.organization_id == organization_id
            ).order_by(TicketModel.updated_at.desc()).limit(5)

            recent_tickets_result = await db.execute(recent_tickets_query)
            recent_tickets = recent_tickets_result.scalars().all()

            # Get recent agent tasks
            recent_tasks_query = select(AgentTaskModel).where(
                AgentTaskModel.organization_id == organization_id
            ).order_by(AgentTaskModel.created_at.desc()).limit(5)

            recent_tasks_result = await db.execute(recent_tasks_query)
            recent_tasks = recent_tasks_result.scalars().all()

            # Build activity feed
            activity = []
            for ticket in recent_tickets:
                activity.append({
                    "type": "ticket",
                    "id": str(ticket.id),
                    "jira_key": ticket.jira_key,
                    "summary": ticket.summary,
                    "status": ticket.status,
                    "timestamp": ticket.updated_at.isoformat(),
                })

            for task in recent_tasks:
                activity.append({
                    "type": "agent_task",
                    "id": str(task.id),
                    "jira_key": task.jira_key,
                    "title": task.title,
                    "status": task.status,
                    "pr_url": task.pr_url,
                    "timestamp": task.created_at.isoformat(),
                })

            # Sort by timestamp
            activity.sort(key=lambda x: x["timestamp"], reverse=True)
            activity = activity[:10]

            widget_data = WidgetData(
                widget_id="recent_activity",
                widget_type="list",
                title="Recent Activity",
                data=activity,
            )

        # ===================================================================
        # WIDGET: team_leaderboard (placeholder - needs user tracking)
        # ===================================================================
        elif widget_id == "team_leaderboard":
            widget_data = WidgetData(
                widget_id="team_leaderboard",
                widget_type="table",
                title="Top Contributors",
                data=[],  # Would need user assignment tracking on tickets
            )

        # ===================================================================
        # UNKNOWN WIDGET
        # ===================================================================
        else:
            widget_data = WidgetData(
                widget_id=widget_id,
                widget_type="unknown",
                title="Unknown Widget",
                data=None,
            )

        return ok(widget_data)


    except Exception as e:
        logger.error(
            "get_widget_data_failed",
            error=str(e),
            organization_id=str(organization_id),
            exc_info=True
        )
        raise HTTPException(
            status_code=500,
            detail="Internal server error in get_widget_data"
        )
@router.get(
    "/export",
    summary="Export dashboard data",
    description="Export dashboard data as JSON for external processing.",
)
async def export_dashboard_data(
    organization_id: UUID,
    period: str = Query("30d", description="Time period"),
    format: str = Query("json", description="Export format: json, csv"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Export dashboard data for external processing or reporting with real database queries.

    Returns comprehensive metrics suitable for business intelligence tools.
    """
    try:
        period_start, period_end = get_period_dates(period)

        # ===================================================================
        # TICKETS METRICS
        # ===================================================================

        # Total tickets
        total_tickets_query = select(func.count(TicketModel.id)).where(
        TicketModel.organization_id == organization_id
        )
        total_tickets_result = await db.execute(total_tickets_query)
        total_tickets = total_tickets_result.scalar() or 0

        # Tickets by status
        status_query = select(
        TicketModel.status,
        func.count(TicketModel.id).label("count")
        ).where(
        TicketModel.organization_id == organization_id
        ).group_by(TicketModel.status)

        status_result = await db.execute(status_query)
        status_counts = {row.status: row.count for row in status_result}

        # ===================================================================
        # TRIAGE METRICS
        # ===================================================================

        triaged_query = select(func.count(TicketModel.id)).where(
        and_(
            TicketModel.organization_id == organization_id,
            TicketModel.triage_score.isnot(None)
        )
        )
        triaged_result = await db.execute(triaged_query)
        total_triaged = triaged_result.scalar() or 0

        automation_ready_query = select(func.count(TicketModel.id)).where(
        and_(
            TicketModel.organization_id == organization_id,
            TicketModel.automation_ready
        )
        )
        automation_ready_result = await db.execute(automation_ready_query)
        automation_ready_count = automation_ready_result.scalar() or 0

        avg_score_query = select(func.avg(TicketModel.triage_score)).where(
        and_(
            TicketModel.organization_id == organization_id,
            TicketModel.triage_score.isnot(None)
        )
        )
        avg_score_result = await db.execute(avg_score_query)
        avg_score = float(avg_score_result.scalar() or 0.0)

        # ===================================================================
        # PERFORMANCE METRICS
        # ===================================================================

        # Tickets resolved in period
        resolved_query = select(func.count(TicketModel.id)).where(
        and_(
            TicketModel.organization_id == organization_id,
            TicketModel.status.in_(["done", "Done", "Closed", "closed"]),
            TicketModel.updated_at >= period_start,
            TicketModel.updated_at <= period_end
        )
        )
        resolved_result = await db.execute(resolved_query)
        tickets_resolved = resolved_result.scalar() or 0

        # Average resolution time
        resolution_time_query = select(
        func.avg(
            func.extract('epoch', TicketModel.updated_at - TicketModel.created_at) / 3600
        )
        ).where(
        and_(
            TicketModel.organization_id == organization_id,
            TicketModel.status.in_(["done", "Done", "Closed", "closed"]),
            TicketModel.updated_at >= period_start,
            TicketModel.updated_at <= period_end
        )
        )
        resolution_time_result = await db.execute(resolution_time_query)
        avg_resolution_time = float(resolution_time_result.scalar() or 0.0)

        # Throughput
        period_days = (period_end - period_start).days
        throughput_per_week = (tickets_resolved / period_days * 7) if period_days > 0 else 0.0

        # ===================================================================
        # AGENT METRICS
        # ===================================================================

        dispatched_query = select(func.count(AgentTaskModel.id)).where(
        and_(
            AgentTaskModel.organization_id == organization_id,
            AgentTaskModel.created_at >= period_start,
            AgentTaskModel.created_at <= period_end
        )
        )
        dispatched_result = await db.execute(dispatched_query)
        total_dispatched = dispatched_result.scalar() or 0

        successful_query = select(func.count(AgentTaskModel.id)).where(
        and_(
            AgentTaskModel.organization_id == organization_id,
            AgentTaskModel.created_at >= period_start,
            AgentTaskModel.created_at <= period_end,
            AgentTaskModel.status.in_(["completed", "success"])
        )
        )
        successful_result = await db.execute(successful_query)
        successful_count = successful_result.scalar() or 0

        success_rate = (successful_count / total_dispatched * 100) if total_dispatched > 0 else 0.0

        # ===================================================================
        # BUILD EXPORT DATA
        # ===================================================================

        export_data = {
        "organization_id": str(organization_id),
        "period": period,
        "period_start": period_start.isoformat(),
        "period_end": period_end.isoformat(),
        "exported_at": datetime.now(UTC).isoformat(),
        "metrics": {
            "tickets": {
                "total": total_tickets,
                "open": status_counts.get("open", 0) + status_counts.get("Open", 0) + status_counts.get("TO DO", 0),
                "in_progress": status_counts.get("in_progress", 0) + status_counts.get("In Progress", 0),
                "done": status_counts.get("done", 0) + status_counts.get("Done", 0) + status_counts.get("Closed", 0),
                "blocked": status_counts.get("blocked", 0) + status_counts.get("Blocked", 0),
                "by_status": status_counts,
            },
            "triage": {
                "total_triaged": total_triaged,
                "automation_ready": automation_ready_count,
                "automation_rate": round((automation_ready_count / total_triaged * 100), 2) if total_triaged > 0 else 0,
                "average_score": round(avg_score, 2),
            },
            "performance": {
                "tickets_resolved": tickets_resolved,
                "resolution_time_hours": round(avg_resolution_time, 2),
                "cycle_time_hours": round(avg_resolution_time, 2),
                "throughput_per_week": round(throughput_per_week, 2),
            },
            "agents": {
                "dispatched": total_dispatched,
                "successful": successful_count,
                "failed": total_dispatched - successful_count,
                "success_rate": round(success_rate, 2),
            },
        },
        }


        return ok(export_data)

    except Exception as e:
        logger.error(
            "export_dashboard_data_failed",
            error=str(e),
            organization_id=str(organization_id),
            exc_info=True
        )
        raise HTTPException(
            status_code=500,
            detail="Internal server error in export_dashboard_data"
        )
