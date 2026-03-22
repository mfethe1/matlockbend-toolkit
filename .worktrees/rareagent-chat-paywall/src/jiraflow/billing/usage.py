"""
Usage Tracking Module

Records and tracks usage events per organization for billing and limit enforcement.
"""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import structlog
from fastapi import Depends
from pydantic import BaseModel
from sqlalchemy import Column, DateTime, Integer, String, func, select
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.ext.asyncio import AsyncSession

from jiraflow.billing.models import PLANS, PlanType, UsageType
from jiraflow.core.database import Base, get_session

logger = structlog.get_logger()


class UsageRecord(Base):
    """Usage record for tracking billable events."""

    __tablename__ = "usage_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    organization_id = Column(PGUUID(as_uuid=True), nullable=False, index=True)
    usage_type = Column(String(50), nullable=False)
    quantity = Column(Integer, default=1)
    period_start = Column(DateTime(timezone=True), nullable=False, index=True)
    period_end = Column(DateTime(timezone=True), nullable=False)
    recorded_at = Column(DateTime(timezone=True), default=lambda: datetime.now(UTC))
    extra_data = Column(String(1024), nullable=True)  # JSON string for additional metadata


class UsageSummaryResult(BaseModel):
    """Aggregated usage for a billing period."""

    organization_id: UUID
    period_start: datetime
    period_end: datetime
    tickets_processed: int = 0
    agent_runs: int = 0
    api_calls: int = 0
    pr_generations: int = 0


class UsageLimitResult(BaseModel):
    """Result of usage limit check."""

    allowed: bool
    current_usage: int
    limit: int
    usage_type: str
    remaining: int
    percent_used: float


class UsageTracker:
    """
    Tracks and enforces usage limits per organization.

    Features:
    - Records usage events (tickets, agent runs, API calls, PRs)
    - Calculates period usage totals
    - Checks against plan limits
    - Supports caching for performance
    """

    def __init__(self, db: AsyncSession | None = None):
        self.db = db
        self._cache: dict[str, tuple[datetime, Any]] = {}
        self._cache_ttl_seconds = 60  # 1 minute cache

    def _get_current_period(self) -> tuple[datetime, datetime]:
        """Get current billing period (monthly)."""
        now = datetime.now(UTC)
        period_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        # Calculate period end (first of next month)
        if now.month == 12:
            period_end = period_start.replace(year=now.year + 1, month=1)
        else:
            period_end = period_start.replace(month=now.month + 1)

        return period_start, period_end

    async def record_usage(
        self,
        organization_id: UUID,
        usage_type: UsageType,
        quantity: int = 1,
        metadata: dict[str, Any] | None = None,
    ) -> bool:
        """
        Record a usage event.

        Args:
            organization_id: Organization UUID
            usage_type: Type of usage (tickets, agent_runs, api_calls, etc.)
            quantity: Number of units consumed
            metadata: Optional additional context

        Returns:
            True if recorded successfully
        """
        if self.db is None:
            logger.warning("Usage tracking disabled - no database session")
            return False

        period_start, period_end = self._get_current_period()

        try:
            record = UsageRecord(
                organization_id=organization_id,
                usage_type=usage_type.value,
                quantity=quantity,
                period_start=period_start,
                period_end=period_end,
                extra_data=str(metadata) if metadata else None,
            )

            self.db.add(record)
            await self.db.commit()

            # Invalidate cache
            cache_key = f"{organization_id}:{period_start.isoformat()}"
            self._cache.pop(cache_key, None)

            logger.info(
                "usage_recorded",
                organization_id=str(organization_id),
                usage_type=usage_type.value,
                quantity=quantity,
            )

            return True

        except Exception as e:
            logger.error(
                "usage_record_failed",
                organization_id=str(organization_id),
                usage_type=usage_type.value,
                error=str(e),
            )
            await self.db.rollback()
            return False

    async def get_usage_summary(
        self,
        organization_id: UUID,
        period_start: datetime | None = None,
        period_end: datetime | None = None,
    ) -> UsageSummaryResult:
        """
        Get aggregated usage for a billing period.

        Args:
            organization_id: Organization UUID
            period_start: Start of period (defaults to current period)
            period_end: End of period (defaults to current period)

        Returns:
            UsageSummaryResult with totals by type
        """
        if period_start is None or period_end is None:
            period_start, period_end = self._get_current_period()

        # Check cache
        cache_key = f"{organization_id}:{period_start.isoformat()}"
        if cache_key in self._cache:
            cached_time, cached_result = self._cache[cache_key]
            if (datetime.now(UTC) - cached_time).seconds < self._cache_ttl_seconds:
                return cached_result

        result = UsageSummaryResult(
            organization_id=organization_id,
            period_start=period_start,
            period_end=period_end,
        )

        if self.db is None:
            return result

        try:
            # Query aggregated usage by type
            query = (
                select(
                    UsageRecord.usage_type,
                    func.sum(UsageRecord.quantity).label("total"),
                )
                .where(
                    UsageRecord.organization_id == organization_id,
                    UsageRecord.period_start >= period_start,
                    UsageRecord.period_end <= period_end,
                )
                .group_by(UsageRecord.usage_type)
            )

            rows = await self.db.execute(query)

            for row in rows:
                usage_type = row.usage_type
                total = row.total or 0

                if usage_type == UsageType.TICKETS.value:
                    result.tickets_processed = total
                elif usage_type == UsageType.AGENT_RUNS.value:
                    result.agent_runs = total
                elif usage_type == UsageType.API_CALLS.value:
                    result.api_calls = total
                elif usage_type == UsageType.PR_GENERATIONS.value:
                    result.pr_generations = total

            # Cache result
            self._cache[cache_key] = (datetime.now(UTC), result)

            return result

        except Exception as e:
            logger.error(
                "usage_summary_failed",
                organization_id=str(organization_id),
                error=str(e),
            )
            return result

    async def check_limit(
        self,
        organization_id: UUID,
        usage_type: UsageType,
        plan_type: PlanType,
        requested_quantity: int = 1,
    ) -> UsageLimitResult:
        """
        Check if usage is within plan limits.

        Args:
            organization_id: Organization UUID
            usage_type: Type of usage to check
            plan_type: Current plan type
            requested_quantity: Amount being requested

        Returns:
            UsageLimitResult with allowed status and details
        """
        # Get plan limits
        plan = PLANS.get(plan_type, PLANS[PlanType.FREE])
        limits = plan.limits

        # Get limit for this usage type
        limit = 0
        if usage_type == UsageType.TICKETS:
            limit = limits.tickets_per_month
        elif usage_type == UsageType.AGENT_RUNS:
            limit = limits.agent_minutes_per_month  # Using as agent runs
        elif usage_type == UsageType.API_CALLS:
            limit = limits.api_calls_per_month
        elif usage_type == UsageType.PR_GENERATIONS:
            limit = limits.tickets_per_month // 10  # 10% of tickets can be PRs

        # Enterprise has unlimited
        if limit == -1:
            return UsageLimitResult(
                allowed=True,
                current_usage=0,
                limit=-1,
                usage_type=usage_type.value,
                remaining=-1,
                percent_used=0.0,
            )

        # Get current usage
        summary = await self.get_usage_summary(organization_id)

        current_usage = 0
        if usage_type == UsageType.TICKETS:
            current_usage = summary.tickets_processed
        elif usage_type == UsageType.AGENT_RUNS:
            current_usage = summary.agent_runs
        elif usage_type == UsageType.API_CALLS:
            current_usage = summary.api_calls
        elif usage_type == UsageType.PR_GENERATIONS:
            current_usage = summary.pr_generations

        remaining = max(0, limit - current_usage)
        allowed = (current_usage + requested_quantity) <= limit
        percent_used = (current_usage / limit * 100) if limit > 0 else 0.0

        return UsageLimitResult(
            allowed=allowed,
            current_usage=current_usage,
            limit=limit,
            usage_type=usage_type.value,
            remaining=remaining,
            percent_used=round(percent_used, 2),
        )

    async def get_usage_alerts(
        self,
        organization_id: UUID,
        plan_type: PlanType,
    ) -> list[dict[str, Any]]:
        """
        Get usage alerts for approaching or exceeded limits.

        Returns list of alerts for usage at 80%, 90%, 100%+.
        """
        alerts = []

        for usage_type in [UsageType.TICKETS, UsageType.AGENT_RUNS, UsageType.API_CALLS]:
            result = await self.check_limit(organization_id, usage_type, plan_type)

            if result.limit == -1:
                continue  # Unlimited

            if result.percent_used >= 100:
                alerts.append(
                    {
                        "type": "limit_exceeded",
                        "severity": "critical",
                        "usage_type": usage_type.value,
                        "message": f"{usage_type.value} limit exceeded ({result.percent_used:.0f}%)",
                        "current": result.current_usage,
                        "limit": result.limit,
                    }
                )
            elif result.percent_used >= 90:
                alerts.append(
                    {
                        "type": "limit_warning",
                        "severity": "warning",
                        "usage_type": usage_type.value,
                        "message": f"{usage_type.value} approaching limit ({result.percent_used:.0f}%)",
                        "current": result.current_usage,
                        "limit": result.limit,
                    }
                )
            elif result.percent_used >= 80:
                alerts.append(
                    {
                        "type": "limit_notice",
                        "severity": "info",
                        "usage_type": usage_type.value,
                        "message": f"{usage_type.value} at {result.percent_used:.0f}% of limit",
                        "current": result.current_usage,
                        "limit": result.limit,
                    }
                )

        return alerts


# Global tracker instance
usage_tracker: UsageTracker | None = None


def get_usage_tracker(db: AsyncSession = Depends(get_session)) -> UsageTracker:
    """Get or create usage tracker instance."""
    global usage_tracker
    # Always return a new tracker with the current session.
    # We avoid the global singleton pattern for session-bound instances in FastAPI context.
    return UsageTracker(db)
