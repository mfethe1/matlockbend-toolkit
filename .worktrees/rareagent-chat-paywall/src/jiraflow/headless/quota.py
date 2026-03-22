# SPDX-License-Identifier: MIT
"""
Quota and Rate Limit Management

Manages API quotas, rate limits, and usage tracking for
subscription-based billing.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any
from uuid import UUID


class QuotaType(str, Enum):
    """Types of quotas."""

    TASKS = "tasks"  # Agent tasks per month
    API_CALLS = "api_calls"  # API calls per month
    STORAGE = "storage"  # Storage in bytes
    INTEGRATIONS = "integrations"  # Number of integrations
    TEAM_MEMBERS = "team_members"  # Team members
    REPOSITORIES = "repositories"  # Connected repositories


class RateLimitType(str, Enum):
    """Types of rate limits."""

    REQUESTS_PER_SECOND = "requests_per_second"
    REQUESTS_PER_MINUTE = "requests_per_minute"
    REQUESTS_PER_HOUR = "requests_per_hour"
    CONCURRENT_TASKS = "concurrent_tasks"


@dataclass
class QuotaLimit:
    """A quota limit definition."""

    quota_type: QuotaType
    limit: int
    period: str  # "monthly", "daily", "unlimited"
    overage_allowed: bool = False
    overage_price_per_unit: float | None = None  # For usage-based billing


@dataclass
class QuotaUsage:
    """Current quota usage."""

    quota_type: QuotaType
    used: int
    limit: int
    period_start: datetime
    period_end: datetime
    percent_used: float

    @property
    def remaining(self) -> int:
        """Get remaining quota."""
        return max(0, self.limit - self.used)

    @property
    def is_exceeded(self) -> bool:
        """Check if quota is exceeded."""
        return self.used >= self.limit


@dataclass
class RateLimitState:
    """Current rate limit state."""

    limit_type: RateLimitType
    limit: int
    remaining: int
    reset_at: datetime
    retry_after: int | None = None

    @property
    def is_exceeded(self) -> bool:
        """Check if rate limit is exceeded."""
        return self.remaining <= 0


@dataclass
class PlanQuotas:
    """Quota configuration for a plan."""

    plan_id: str
    plan_name: str
    quotas: dict[QuotaType, QuotaLimit]
    rate_limits: dict[RateLimitType, int]


class QuotaManager:
    """
    Manages quotas and rate limits for organizations.

    Features:
    - Plan-based quota configuration
    - Real-time usage tracking
    - Rate limiting with sliding windows
    - Overage billing support
    - Usage analytics
    """

    def __init__(self) -> None:
        # Plan definitions
        self._plans: dict[str, PlanQuotas] = {}

        # Organization data
        self._org_plans: dict[UUID, str] = {}  # org_id -> plan_id
        self._org_quotas: dict[UUID, dict[QuotaType, int]] = {}  # Current period usage
        self._org_rate_limits: dict[UUID, dict[str, list[datetime]]] = {}  # Request timestamps

        # Initialize default plans
        self._initialize_default_plans()

    def get_plan_quotas(self, plan_id: str) -> PlanQuotas | None:
        """Get quota configuration for a plan."""
        return self._plans.get(plan_id)

    def set_organization_plan(
        self,
        organization_id: UUID,
        plan_id: str,
    ) -> bool:
        """Set the plan for an organization."""
        if plan_id not in self._plans:
            return False

        self._org_plans[organization_id] = plan_id

        # Reset quotas for new period
        if organization_id not in self._org_quotas:
            self._org_quotas[organization_id] = dict.fromkeys(QuotaType, 0)

        return True

    async def check_quota(
        self,
        organization_id: UUID,
        quota_type: str | QuotaType,
        amount: int = 1,
    ) -> bool:
        """Check if organization has quota available."""
        if isinstance(quota_type, str):
            quota_type = QuotaType(quota_type)

        plan_id = self._org_plans.get(organization_id, "free")
        plan = self._plans.get(plan_id)

        if not plan:
            return False

        quota_limit = plan.quotas.get(quota_type)
        if not quota_limit:
            return True  # No limit defined

        if quota_limit.period == "unlimited":
            return True

        current_usage = self._org_quotas.get(organization_id, {}).get(quota_type, 0)

        if current_usage + amount <= quota_limit.limit:
            return True

        # Check if overage is allowed
        return quota_limit.overage_allowed

    async def record_usage(
        self,
        organization_id: UUID,
        quota_type: str | QuotaType,
        amount: int = 1,
    ) -> QuotaUsage:
        """Record quota usage."""
        if isinstance(quota_type, str):
            quota_type = QuotaType(quota_type)

        if organization_id not in self._org_quotas:
            self._org_quotas[organization_id] = dict.fromkeys(QuotaType, 0)

        self._org_quotas[organization_id][quota_type] = (
            self._org_quotas[organization_id].get(quota_type, 0) + amount
        )

        return await self.get_quota_usage(organization_id, quota_type)

    async def get_quota_usage(
        self,
        organization_id: UUID,
        quota_type: str | QuotaType,
    ) -> QuotaUsage:
        """Get current quota usage."""
        if isinstance(quota_type, str):
            quota_type = QuotaType(quota_type)

        plan_id = self._org_plans.get(organization_id, "free")
        plan = self._plans.get(plan_id)

        limit = 0
        if plan and quota_type in plan.quotas:
            limit = plan.quotas[quota_type].limit

        used = self._org_quotas.get(organization_id, {}).get(quota_type, 0)

        now = datetime.now(UTC)
        # Assuming monthly periods starting on the 1st
        period_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if now.month == 12:
            period_end = period_start.replace(year=now.year + 1, month=1)
        else:
            period_end = period_start.replace(month=now.month + 1)

        percent_used = (used / limit * 100) if limit > 0 else 0

        return QuotaUsage(
            quota_type=quota_type,
            used=used,
            limit=limit,
            period_start=period_start,
            period_end=period_end,
            percent_used=percent_used,
        )

    async def get_usage(self, organization_id: UUID) -> dict[str, Any]:
        """Get all quota usage for an organization."""
        plan_id = self._org_plans.get(organization_id, "free")
        self._plans.get(plan_id)

        usage: dict[str, Any] = {}

        for quota_type in QuotaType:
            quota_usage = await self.get_quota_usage(organization_id, quota_type)
            usage[quota_type.value] = {
                "used": quota_usage.used,
                "limit": quota_usage.limit,
                "remaining": quota_usage.remaining,
                "percent_used": round(quota_usage.percent_used, 1),
                "is_exceeded": quota_usage.is_exceeded,
            }

        return {
            "plan": plan_id,
            "period_start": datetime.now(UTC).replace(day=1).isoformat(),
            "usage": usage,
        }

    async def check_rate_limit(
        self,
        organization_id: UUID | None,
        endpoint: str,
    ) -> tuple[bool, dict[str, Any]]:
        """Check if request is within rate limits."""
        if not organization_id:
            # Anonymous rate limit
            return True, {}

        plan_id = self._org_plans.get(organization_id, "free")
        plan = self._plans.get(plan_id)

        if not plan:
            return True, {}

        now = datetime.now(UTC)
        key = f"{organization_id}:{endpoint}"

        if key not in self._org_rate_limits:
            self._org_rate_limits[key] = []

        # Clean old timestamps (older than 1 hour)
        cutoff = now - timedelta(hours=1)
        self._org_rate_limits[key] = [ts for ts in self._org_rate_limits[key] if ts > cutoff]

        timestamps = self._org_rate_limits[key]

        # Check per-minute limit
        minute_limit = plan.rate_limits.get(RateLimitType.REQUESTS_PER_MINUTE, 60)
        minute_ago = now - timedelta(minutes=1)
        minute_count = len([ts for ts in timestamps if ts > minute_ago])

        if minute_count >= minute_limit:
            return False, {
                "limit_type": "requests_per_minute",
                "limit": minute_limit,
                "remaining": 0,
                "retry_after": 60,
            }

        # Check per-second limit
        second_limit = plan.rate_limits.get(RateLimitType.REQUESTS_PER_SECOND, 10)
        second_ago = now - timedelta(seconds=1)
        second_count = len([ts for ts in timestamps if ts > second_ago])

        if second_count >= second_limit:
            return False, {
                "limit_type": "requests_per_second",
                "limit": second_limit,
                "remaining": 0,
                "retry_after": 1,
            }

        # Record this request
        self._org_rate_limits[key].append(now)

        return True, {
            "limit": minute_limit,
            "remaining": minute_limit - minute_count - 1,
            "reset_at": (minute_ago + timedelta(minutes=1)).isoformat(),
        }

    def reset_quotas(self, organization_id: UUID) -> None:
        """Reset quotas for a new billing period."""
        self._org_quotas[organization_id] = dict.fromkeys(QuotaType, 0)

    def _initialize_default_plans(self) -> None:
        """Initialize default plan configurations."""
        # Free plan
        self._plans["free"] = PlanQuotas(
            plan_id="free",
            plan_name="Free",
            quotas={
                QuotaType.TASKS: QuotaLimit(QuotaType.TASKS, 50, "monthly"),
                QuotaType.API_CALLS: QuotaLimit(QuotaType.API_CALLS, 1000, "monthly"),
                QuotaType.REPOSITORIES: QuotaLimit(QuotaType.REPOSITORIES, 1, "unlimited"),
                QuotaType.INTEGRATIONS: QuotaLimit(QuotaType.INTEGRATIONS, 2, "unlimited"),
                QuotaType.TEAM_MEMBERS: QuotaLimit(QuotaType.TEAM_MEMBERS, 1, "unlimited"),
            },
            rate_limits={
                RateLimitType.REQUESTS_PER_SECOND: 5,
                RateLimitType.REQUESTS_PER_MINUTE: 30,
                RateLimitType.CONCURRENT_TASKS: 1,
            },
        )

        # Starter plan
        self._plans["starter"] = PlanQuotas(
            plan_id="starter",
            plan_name="Starter",
            quotas={
                QuotaType.TASKS: QuotaLimit(
                    QuotaType.TASKS,
                    200,
                    "monthly",
                    overage_allowed=True,
                    overage_price_per_unit=0.50,
                ),
                QuotaType.API_CALLS: QuotaLimit(QuotaType.API_CALLS, 10000, "monthly"),
                QuotaType.REPOSITORIES: QuotaLimit(QuotaType.REPOSITORIES, 5, "unlimited"),
                QuotaType.INTEGRATIONS: QuotaLimit(QuotaType.INTEGRATIONS, 5, "unlimited"),
                QuotaType.TEAM_MEMBERS: QuotaLimit(QuotaType.TEAM_MEMBERS, 5, "unlimited"),
            },
            rate_limits={
                RateLimitType.REQUESTS_PER_SECOND: 10,
                RateLimitType.REQUESTS_PER_MINUTE: 100,
                RateLimitType.CONCURRENT_TASKS: 3,
            },
        )

        # Team plan
        self._plans["team"] = PlanQuotas(
            plan_id="team",
            plan_name="Team",
            quotas={
                QuotaType.TASKS: QuotaLimit(
                    QuotaType.TASKS,
                    500,
                    "monthly",
                    overage_allowed=True,
                    overage_price_per_unit=0.40,
                ),
                QuotaType.API_CALLS: QuotaLimit(QuotaType.API_CALLS, 50000, "monthly"),
                QuotaType.REPOSITORIES: QuotaLimit(
                    QuotaType.REPOSITORIES, -1, "unlimited"
                ),  # -1 = unlimited
                QuotaType.INTEGRATIONS: QuotaLimit(QuotaType.INTEGRATIONS, -1, "unlimited"),
                QuotaType.TEAM_MEMBERS: QuotaLimit(QuotaType.TEAM_MEMBERS, 25, "unlimited"),
            },
            rate_limits={
                RateLimitType.REQUESTS_PER_SECOND: 20,
                RateLimitType.REQUESTS_PER_MINUTE: 300,
                RateLimitType.CONCURRENT_TASKS: 10,
            },
        )

        # Enterprise plan
        self._plans["enterprise"] = PlanQuotas(
            plan_id="enterprise",
            plan_name="Enterprise",
            quotas={
                QuotaType.TASKS: QuotaLimit(QuotaType.TASKS, -1, "unlimited"),
                QuotaType.API_CALLS: QuotaLimit(QuotaType.API_CALLS, -1, "unlimited"),
                QuotaType.REPOSITORIES: QuotaLimit(QuotaType.REPOSITORIES, -1, "unlimited"),
                QuotaType.INTEGRATIONS: QuotaLimit(QuotaType.INTEGRATIONS, -1, "unlimited"),
                QuotaType.TEAM_MEMBERS: QuotaLimit(QuotaType.TEAM_MEMBERS, -1, "unlimited"),
            },
            rate_limits={
                RateLimitType.REQUESTS_PER_SECOND: 100,
                RateLimitType.REQUESTS_PER_MINUTE: 1000,
                RateLimitType.CONCURRENT_TASKS: 50,
            },
        )
