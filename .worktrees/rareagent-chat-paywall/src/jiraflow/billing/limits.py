from typing import Annotated

from fastapi import Depends, HTTPException, status
from structlog import get_logger

from jiraflow.auth.dependencies import AuthContext, get_auth_context
from jiraflow.billing.models import PlanType, UsageType
from jiraflow.billing.usage import UsageTracker, get_usage_tracker, UsageLimitResult

logger = get_logger()


class CheckLimit:
    """
    Dependency to check if an organization has exceeded its usage limits.

    Usage:
        @router.post("/tickets")
        async def create_ticket(
            limit_check: None = Depends(CheckLimit(UsageType.TICKETS))
        ):
            ...
    """

    def __init__(self, usage_type: UsageType, quantity: int = 1):
        self.usage_type = usage_type
        self.quantity = quantity

    async def __call__(
        self,
        auth: Annotated[AuthContext, Depends(get_auth_context)],
        tracker: Annotated[UsageTracker, Depends(get_usage_tracker)],
    ) -> None:
        if not auth.organization:
            # If no organization context, skip limit check (e.g. platform admin)
            return

        # Convert auth PlanTier to billing PlanType
        try:
            # PlanTier is Enum, so .value gets the string
            plan_type = PlanType(auth.organization.plan.value)
        except ValueError:
            # Fallback to FREE if plan is unknown or mismatched
            logger.warning(
                "check_limit_unknown_plan",
                org_id=str(auth.organization.id),
                plan=auth.organization.plan,
            )
            plan_type = PlanType.FREE

        result: UsageLimitResult = await tracker.check_limit(
            organization_id=auth.organization.id,
            usage_type=self.usage_type,
            plan_type=plan_type,
            requested_quantity=self.quantity,
        )

        if not result.allowed:
            logger.info(
                "usage_limit_exceeded",
                org_id=str(auth.organization.id),
                usage_type=self.usage_type.value,
                limit=result.limit,
                usage=result.current_usage,
            )
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail={
                    "code": "limit_exceeded",
                    "message": f"Monthly limit for {self.usage_type.value} exceeded.",
                    "limit": result.limit,
                    "current_usage": result.current_usage,
                    "plan": plan_type.value,
                    "upgrade_url": "/settings/billing",
                },
            )
