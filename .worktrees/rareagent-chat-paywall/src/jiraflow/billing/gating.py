"""
Subscription Gating Dependencies
FastAPI dependencies for enforcing subscription-based access control.
"""

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

import structlog
from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from jiraflow.auth.dependencies import AuthContext, get_auth_context
from jiraflow.billing.models import PLANS, PlanLimits, PlanType, SubscriptionStatus
from jiraflow.core.database import get_session
from jiraflow.core.models import OrganizationModel

logger = structlog.get_logger()


# Plan tier ordering for comparison
PLAN_TIER_ORDER: dict[PlanType, int] = {
    PlanType.FREE: 0,
    PlanType.STARTER: 1,
    PlanType.PRO: 2,
    PlanType.TEAM: 3,
    PlanType.ENTERPRISE: 4,
}

# Subscription statuses that allow access
ACTIVE_SUBSCRIPTION_STATUSES = {
    SubscriptionStatus.ACTIVE.value,
    SubscriptionStatus.TRIALING.value,
    "active",
    "trialing",
}

# Statuses that indicate grace period (still allow access but should warn)
GRACE_PERIOD_STATUSES = {
    SubscriptionStatus.PAST_DUE.value,
    "past_due",
}


class SubscriptionContext:
    """
    Subscription context for the current request.

    Contains organization, plan, limits, and subscription status.
    """

    def __init__(
        self,
        organization: OrganizationModel,
        plan_type: PlanType,
        subscription_status: str | None,
        limits: PlanLimits,
        is_grace_period: bool = False,
    ):
        self.organization = organization
        self.plan_type = plan_type
        self.subscription_status = subscription_status
        self.limits = limits
        self.is_grace_period = is_grace_period

    @property
    def org_id(self) -> UUID:
        """Get organization ID."""
        return self.organization.id

    @property
    def plan_tier(self) -> int:
        """Get numeric plan tier for comparison."""
        return PLAN_TIER_ORDER.get(self.plan_type, 0)

    def has_plan_or_higher(self, required_plan: PlanType) -> bool:
        """Check if current plan meets or exceeds required plan tier."""
        required_tier = PLAN_TIER_ORDER.get(required_plan, 0)
        return self.plan_tier >= required_tier

    def has_feature(self, feature: str) -> bool:
        """Check if plan includes a specific feature."""
        return getattr(self.limits, feature, False)


async def get_organization_subscription(
    ctx: Annotated[AuthContext, Depends(get_auth_context)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> SubscriptionContext:
    """
    Get subscription context for the current organization.

    Does NOT enforce subscription - just provides context.
    Use `require_active_subscription` or `require_plan` for enforcement.
    """
    if not ctx.org_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Organization context required",
        )

    # Fetch organization with subscription info
    result = await session.execute(
        select(OrganizationModel).where(OrganizationModel.id == ctx.org_id)
    )
    org = result.scalar_one_or_none()

    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found",
        )

    # Determine plan type
    try:
        plan_type = PlanType(org.plan.lower()) if org.plan else PlanType.FREE
    except ValueError:
        plan_type = PlanType.FREE
        logger.warning(
            "unknown_plan_type_defaulting_to_free",
            organization_id=str(org.id),
            plan=org.plan,
        )

    # Get plan limits
    plan = PLANS.get(plan_type, PLANS[PlanType.FREE])
    limits = plan.limits

    # Check if in grace period
    is_grace_period = org.subscription_status in GRACE_PERIOD_STATUSES

    return SubscriptionContext(
        organization=org,
        plan_type=plan_type,
        subscription_status=org.subscription_status,
        limits=limits,
        is_grace_period=is_grace_period,
    )


async def require_active_subscription(
    sub_ctx: Annotated[SubscriptionContext, Depends(get_organization_subscription)],
) -> SubscriptionContext:
    """
    Require an active (paid) subscription.

    Free tier users will be blocked.
    Users in grace period (past_due) will be allowed with warning logged.

    Usage:
        @router.post("/premium-feature")
        async def premium_feature(
            sub: SubscriptionContext = Depends(require_active_subscription)
        ):
            ...
    """
    # Free tier - no subscription required but no paid features
    if sub_ctx.plan_type == PlanType.FREE:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail={
                "error": "subscription_required",
                "message": "This feature requires a paid subscription",
                "upgrade_url": "/billing/upgrade",
            },
        )

    # Check subscription status
    if sub_ctx.subscription_status not in ACTIVE_SUBSCRIPTION_STATUSES:
        # Check grace period
        if sub_ctx.is_grace_period:
            logger.warning(
                "subscription_in_grace_period",
                organization_id=str(sub_ctx.org_id),
                status=sub_ctx.subscription_status,
            )
            # Allow access but log warning
            return sub_ctx

        # Subscription is not active
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail={
                "error": "subscription_inactive",
                "message": "Your subscription is not active. Please update your payment method.",
                "status": sub_ctx.subscription_status,
                "billing_url": "/billing",
            },
        )

    return sub_ctx


def require_plan(min_plan: PlanType) -> Callable:
    """
    Dependency factory that requires a minimum plan tier.

    Usage:
        @router.post("/sso-config")
        async def configure_sso(
            sub: SubscriptionContext = Depends(require_plan(PlanType.TEAM))
        ):
            ...
    """

    async def plan_checker(
        sub_ctx: Annotated[SubscriptionContext, Depends(get_organization_subscription)],
    ) -> SubscriptionContext:
        # First check if subscription is active (for paid plans)
        if min_plan != PlanType.FREE:
            if sub_ctx.plan_type == PlanType.FREE:
                raise HTTPException(
                    status_code=status.HTTP_402_PAYMENT_REQUIRED,
                    detail={
                        "error": "plan_upgrade_required",
                        "message": f"This feature requires the {min_plan.value} plan or higher",
                        "current_plan": sub_ctx.plan_type.value,
                        "required_plan": min_plan.value,
                        "upgrade_url": "/billing/upgrade",
                    },
                )

            # Check subscription status for paid plans
            if sub_ctx.subscription_status not in ACTIVE_SUBSCRIPTION_STATUSES:
                if not sub_ctx.is_grace_period:
                    raise HTTPException(
                        status_code=status.HTTP_402_PAYMENT_REQUIRED,
                        detail={
                            "error": "subscription_inactive",
                            "message": "Your subscription is not active",
                            "status": sub_ctx.subscription_status,
                            "billing_url": "/billing",
                        },
                    )

        # Check plan tier
        if not sub_ctx.has_plan_or_higher(min_plan):
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail={
                    "error": "plan_upgrade_required",
                    "message": f"This feature requires the {min_plan.value} plan or higher",
                    "current_plan": sub_ctx.plan_type.value,
                    "required_plan": min_plan.value,
                    "upgrade_url": "/billing/upgrade",
                },
            )

        return sub_ctx

    return plan_checker


def require_feature(feature: str) -> Callable:
    """
    Dependency factory that requires a specific plan feature.

    Usage:
        @router.post("/audit-log")
        async def get_audit_log(
            sub: SubscriptionContext = Depends(require_feature("audit_logs"))
        ):
            ...
    """

    async def feature_checker(
        sub_ctx: Annotated[SubscriptionContext, Depends(get_organization_subscription)],
    ) -> SubscriptionContext:
        if not sub_ctx.has_feature(feature):
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail={
                    "error": "feature_not_available",
                    "message": f"The '{feature}' feature is not available on your current plan",
                    "current_plan": sub_ctx.plan_type.value,
                    "upgrade_url": "/billing/upgrade",
                },
            )

        return sub_ctx

    return feature_checker


async def check_subscription_expiry(
    sub_ctx: Annotated[SubscriptionContext, Depends(get_organization_subscription)],
) -> SubscriptionContext:
    """
    Check if subscription period has expired.

    This is a soft check - logs warning but doesn't block.
    Use for background jobs that should gracefully handle expiry.
    """
    org = sub_ctx.organization

    if org.current_period_end:
        now = datetime.now(UTC)
        if org.current_period_end < now:
            logger.warning(
                "subscription_period_expired",
                organization_id=str(org.id),
                period_end=org.current_period_end.isoformat(),
                current_time=now.isoformat(),
            )

    return sub_ctx


# Type aliases for common dependencies
Subscription = Annotated[SubscriptionContext, Depends(get_organization_subscription)]
PaidSubscription = Annotated[SubscriptionContext, Depends(require_active_subscription)]
