"""
Stripe Metered Billing Module

Implements usage-based billing by reporting usage to Stripe for overage charges.
Organizations can exceed plan limits and pay for additional usage.
"""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import stripe
import structlog
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from jiraflow.billing.models import PLANS, PlanType, UsageType
from jiraflow.core.config import settings
from jiraflow.core.models import OrganizationModel

logger = structlog.get_logger()


# Overage pricing per unit (in cents)
OVERAGE_PRICES = {
    UsageType.TICKETS: 50,  # $0.50 per extra ticket
    UsageType.AGENT_RUNS: 100,  # $1.00 per extra agent run
    UsageType.API_CALLS: 1,  # $0.01 per 100 extra API calls
    UsageType.PR_GENERATIONS: 200,  # $2.00 per extra PR generated
}


class OverageConfig(BaseModel):
    """Configuration for overage billing."""

    enabled: bool = True
    max_overage_percent: float = 200.0  # Max 2x plan limit
    grace_period_hours: int = 24  # Grace period before blocking
    notify_at_percent: list[int] = Field(default_factory=lambda: [80, 90, 100, 150])


class UsageMeterResult(BaseModel):
    """Result of metering usage to Stripe."""

    success: bool
    stripe_usage_record_id: str | None = None
    quantity: int
    timestamp: datetime
    error: str | None = None


class MeteringService:
    """
    Reports usage to Stripe for metered billing.

    Features:
    - Reports usage to Stripe subscription items
    - Supports overage billing for usage above plan limits
    - Aggregates usage for efficient reporting
    - Handles idempotency to prevent duplicate charges
    """

    def __init__(self, db: AsyncSession | None = None):
        api_key = settings.billing.stripe_secret_key
        if api_key:
            stripe.api_key = api_key.get_secret_value()
        self.db = db
        self.overage_config = OverageConfig()

    async def report_usage(
        self,
        organization_id: UUID,
        usage_type: UsageType,
        quantity: int,
        timestamp: datetime | None = None,
        idempotency_key: str | None = None,
    ) -> UsageMeterResult:
        """
        Report usage to Stripe for metered billing.

        Args:
            organization_id: Organization UUID
            usage_type: Type of usage being reported
            quantity: Amount of usage
            timestamp: When the usage occurred (defaults to now)
            idempotency_key: Unique key to prevent duplicate reports

        Returns:
            UsageMeterResult with success status and Stripe record ID
        """
        timestamp = timestamp or datetime.now(UTC)

        if self.db is None:
            return UsageMeterResult(
                success=False,
                quantity=quantity,
                timestamp=timestamp,
                error="Database session required",
            )

        try:
            # Get organization
            result = await self.db.execute(
                select(OrganizationModel).where(OrganizationModel.id == organization_id)
            )
            org = result.scalar_one_or_none()

            if not org:
                return UsageMeterResult(
                    success=False,
                    quantity=quantity,
                    timestamp=timestamp,
                    error=f"Organization {organization_id} not found",
                )

            if not org.stripe_subscription_id:
                logger.debug(
                    "skipping_usage_report_no_subscription",
                    organization_id=str(organization_id),
                )
                return UsageMeterResult(
                    success=True,
                    quantity=quantity,
                    timestamp=timestamp,
                )

            # Get subscription to find meter subscription item
            subscription = stripe.Subscription.retrieve(
                org.stripe_subscription_id,
                expand=["items.data"],
            )

            # Find metered subscription item for this usage type
            meter_item_id = self._find_meter_item(subscription, usage_type)

            if not meter_item_id:
                # No metered billing configured for this usage type
                logger.debug(
                    "no_meter_item_for_usage_type",
                    organization_id=str(organization_id),
                    usage_type=usage_type.value,
                )
                return UsageMeterResult(
                    success=True,
                    quantity=quantity,
                    timestamp=timestamp,
                )

            # Create usage record in Stripe
            record_params: dict[str, Any] = {
                "subscription_item": meter_item_id,
                "quantity": quantity,
                "timestamp": int(timestamp.timestamp()),
                "action": "increment",
            }

            if idempotency_key:
                record_params["idempotency_key"] = idempotency_key

            usage_record = stripe.SubscriptionItem.create_usage_record(**record_params)

            logger.info(
                "usage_reported_to_stripe",
                organization_id=str(organization_id),
                usage_type=usage_type.value,
                quantity=quantity,
                stripe_record_id=usage_record.id,
            )

            return UsageMeterResult(
                success=True,
                stripe_usage_record_id=usage_record.id,
                quantity=quantity,
                timestamp=timestamp,
            )

        except stripe.error.StripeError as e:
            logger.error(
                "stripe_usage_report_failed",
                organization_id=str(organization_id),
                usage_type=usage_type.value,
                error=str(e),
            )
            return UsageMeterResult(
                success=False,
                quantity=quantity,
                timestamp=timestamp,
                error=str(e),
            )
        except Exception as e:
            logger.error(
                "usage_report_failed",
                organization_id=str(organization_id),
                usage_type=usage_type.value,
                error=str(e),
            )
            return UsageMeterResult(
                success=False,
                quantity=quantity,
                timestamp=timestamp,
                error=str(e),
            )

    def _find_meter_item(
        self,
        subscription: stripe.Subscription,
        usage_type: UsageType,
    ) -> str | None:
        """Find the subscription item ID for a usage type's meter."""
        # Map usage types to Stripe price metadata keys
        usage_type_keys = {
            UsageType.TICKETS: "tickets_meter",
            UsageType.AGENT_RUNS: "agent_meter",
            UsageType.API_CALLS: "api_meter",
            UsageType.PR_GENERATIONS: "pr_meter",
        }

        meter_key = usage_type_keys.get(usage_type)
        if not meter_key:
            return None

        for item in subscription["items"]["data"]:
            price = item.get("price", {})
            metadata = price.get("metadata", {})
            if metadata.get("meter_type") == meter_key:
                return item["id"]

        return None

    async def calculate_overage(
        self,
        organization_id: UUID,
        usage_type: UsageType,
        current_usage: int,
        plan_type: PlanType,
    ) -> dict[str, Any]:
        """
        Calculate overage for usage above plan limit.

        Returns:
            Dict with overage details including quantity and cost
        """
        plan = PLANS.get(plan_type, PLANS[PlanType.FREE])
        limits = plan.limits

        # Get limit for this usage type
        limit = 0
        if usage_type == UsageType.TICKETS:
            limit = limits.tickets_per_month
        elif usage_type == UsageType.AGENT_RUNS:
            limit = limits.agent_minutes_per_month
        elif usage_type == UsageType.API_CALLS:
            limit = limits.api_calls_per_month
        elif usage_type == UsageType.PR_GENERATIONS:
            limit = limits.tickets_per_month // 10

        # Enterprise has unlimited
        if limit >= 999999:
            return {
                "has_overage": False,
                "overage_quantity": 0,
                "overage_cost_cents": 0,
                "limit": -1,
                "current_usage": current_usage,
            }

        overage_quantity = max(0, current_usage - limit)
        unit_price = OVERAGE_PRICES.get(usage_type, 0)
        overage_cost = overage_quantity * unit_price

        # Apply max overage limit
        max_overage = int(limit * (self.overage_config.max_overage_percent / 100))
        if overage_quantity > max_overage:
            overage_quantity = max_overage
            overage_cost = overage_quantity * unit_price

        return {
            "has_overage": overage_quantity > 0,
            "overage_quantity": overage_quantity,
            "overage_cost_cents": overage_cost,
            "overage_cost_dollars": overage_cost / 100,
            "unit_price_cents": unit_price,
            "limit": limit,
            "current_usage": current_usage,
            "max_allowed": limit + max_overage,
        }

    async def get_billing_estimate(
        self,
        organization_id: UUID,
        plan_type: PlanType,
        usage_summary: dict[str, int],
    ) -> dict[str, Any]:
        """
        Get estimated bill including base plan and overages.

        Args:
            organization_id: Organization UUID
            plan_type: Current plan type
            usage_summary: Dict of usage type to quantity

        Returns:
            Billing estimate with breakdown
        """
        plan = PLANS.get(plan_type, PLANS[PlanType.FREE])
        base_cost = plan.price_monthly

        overages = []
        total_overage = 0

        for usage_type_str, quantity in usage_summary.items():
            try:
                usage_type = UsageType(usage_type_str)
                overage = await self.calculate_overage(
                    organization_id=organization_id,
                    usage_type=usage_type,
                    current_usage=quantity,
                    plan_type=plan_type,
                )
                if overage["has_overage"]:
                    overages.append(
                        {
                            "usage_type": usage_type_str,
                            **overage,
                        }
                    )
                    total_overage += overage["overage_cost_cents"]
            except ValueError:
                continue

        return {
            "base_plan": plan.name,
            "base_cost_cents": base_cost,
            "base_cost_dollars": base_cost / 100,
            "overages": overages,
            "total_overage_cents": total_overage,
            "total_overage_dollars": total_overage / 100,
            "estimated_total_cents": base_cost + total_overage,
            "estimated_total_dollars": (base_cost + total_overage) / 100,
        }


async def report_ticket_usage(
    db: AsyncSession,
    organization_id: UUID,
    quantity: int = 1,
) -> UsageMeterResult:
    """Convenience function to report ticket usage."""
    service = MeteringService(db)
    return await service.report_usage(
        organization_id=organization_id,
        usage_type=UsageType.TICKETS,
        quantity=quantity,
    )


async def report_agent_usage(
    db: AsyncSession,
    organization_id: UUID,
    minutes: int,
) -> UsageMeterResult:
    """Convenience function to report agent usage in minutes."""
    service = MeteringService(db)
    return await service.report_usage(
        organization_id=organization_id,
        usage_type=UsageType.AGENT_RUNS,
        quantity=minutes,
    )


async def report_pr_usage(
    db: AsyncSession,
    organization_id: UUID,
    quantity: int = 1,
) -> UsageMeterResult:
    """Convenience function to report PR generation usage."""
    service = MeteringService(db)
    return await service.report_usage(
        organization_id=organization_id,
        usage_type=UsageType.PR_GENERATIONS,
        quantity=quantity,
    )
