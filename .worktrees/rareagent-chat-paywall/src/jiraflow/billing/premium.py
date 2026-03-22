"""
Premium Feature Gating

Monetization layer that gates features based on subscription plan.
Integrates with the billing system to control access to premium features.
"""

from enum import Enum
from functools import wraps
from typing import Any, Callable
from uuid import UUID

import structlog
from fastapi import Depends, HTTPException, status
from pydantic import BaseModel, Field

from jiraflow.auth.dependencies import AuthContext, get_auth_context
from jiraflow.billing.models import PLANS, PlanType

logger = structlog.get_logger()


class PremiumFeature(str, Enum):
    """Premium features gated by plan tier."""

    AI_AUTO_DISPATCH = "ai_auto_dispatch"
    AI_PROJECT_CONTROLS = "ai_project_controls"
    SSO_ENABLED = "sso_enabled"
    AUDIT_LOGS = "audit_logs"
    CUSTOM_WORKFLOWS = "custom_workflows"
    PRIORITY_SUPPORT = "priority_support"
    CUSTOM_INTEGRATIONS = "custom_integrations"
    DEDICATED_SUPPORT = "dedicated_support"
    SLA_GUARANTEE = "sla_guarantee"
    SELF_HOSTED = "self_hosted"
    API_ACCESS = "api_access"
    WEBHOOKS = "webhooks"


FEATURE_PLAN_REQUIREMENTS: dict[PremiumFeature, PlanType] = {
    PremiumFeature.AI_AUTO_DISPATCH: PlanType.STARTER,
    PremiumFeature.AI_PROJECT_CONTROLS: PlanType.TEAM,
    PremiumFeature.SSO_ENABLED: PlanType.TEAM,
    PremiumFeature.AUDIT_LOGS: PlanType.PRO,
    PremiumFeature.CUSTOM_WORKFLOWS: PlanType.STARTER,
    PremiumFeature.PRIORITY_SUPPORT: PlanType.PRO,
    PremiumFeature.CUSTOM_INTEGRATIONS: PlanType.TEAM,
    PremiumFeature.DEDICATED_SUPPORT: PlanType.ENTERPRISE,
    PremiumFeature.SLA_GUARANTEE: PlanType.ENTERPRISE,
    PremiumFeature.SELF_HOSTED: PlanType.ENTERPRISE,
    PremiumFeature.API_ACCESS: PlanType.FREE,
    PremiumFeature.WEBHOOKS: PlanType.FREE,
}

PLAN_ORDER = {
    PlanType.FREE: 0,
    PlanType.STARTER: 1,
    PlanType.PRO: 2,
    PlanType.TEAM: 3,
    PlanType.ENTERPRISE: 4,
}


class FeatureCheckResult(BaseModel):
    allowed: bool
    feature: str
    current_plan: str
    required_plan: str | None = None
    message: str = ""


def get_plan_order(plan_type: PlanType) -> int:
    return PLAN_ORDER.get(plan_type, 0)


def check_feature_access(
    feature: PremiumFeature,
    plan_type: PlanType,
) -> FeatureCheckResult:
    required_plan = FEATURE_PLAN_REQUIREMENTS.get(feature, PlanType.ENTERPRISE)
    current_order = get_plan_order(plan_type)
    required_order = get_plan_order(required_plan)

    allowed = current_order >= required_order

    if allowed:
        return FeatureCheckResult(
            allowed=True,
            feature=feature.value,
            current_plan=plan_type.value,
            message=f"Feature '{feature.value}' is available on your {plan_type.value} plan",
        )

    return FeatureCheckResult(
        allowed=False,
        feature=feature.value,
        current_plan=plan_type.value,
        required_plan=required_plan.value,
        message=f"Feature '{feature.value}' requires {required_plan.value} plan or higher",
    )


def is_feature_enabled_for_plan(feature: PremiumFeature, plan_type: PlanType) -> bool:
    result = check_feature_access(feature, plan_type)
    return result.allowed


def get_available_features(plan_type: PlanType) -> list[PremiumFeature]:
    return [
        feature for feature in PremiumFeature if is_feature_enabled_for_plan(feature, plan_type)
    ]


def get_upgrade_features(current_plan: PlanType, target_plan: PlanType) -> list[PremiumFeature]:
    current_features = set(get_available_features(current_plan))
    target_features = set(get_available_features(target_plan))
    return list(target_features - current_features)


class RequirePremiumFeature:
    """
    FastAPI dependency to require a premium feature.

    Usage:
        @router.post("/auto-dispatch")
        async def auto_dispatch(
            _: None = Depends(RequirePremiumFeature(PremiumFeature.AI_AUTO_DISPATCH))
        ):
            ...
    """

    def __init__(self, feature: PremiumFeature):
        self.feature = feature

    async def __call__(
        self,
        auth: AuthContext = Depends(get_auth_context),
    ) -> FeatureCheckResult:
        if not auth.organization:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Organization context required",
            )

        try:
            plan_type = PlanType(auth.organization.plan.value)
        except ValueError:
            plan_type = PlanType.FREE

        result = check_feature_access(self.feature, plan_type)

        if not result.allowed:
            logger.info(
                "premium_feature_blocked",
                feature=self.feature.value,
                org_id=str(auth.organization.id),
                current_plan=plan_type.value,
                required_plan=result.required_plan,
            )
            raise HTTPException(
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
                detail={
                    "code": "premium_feature_required",
                    "feature": self.feature.value,
                    "current_plan": plan_type.value,
                    "required_plan": result.required_plan,
                    "message": result.message,
                    "upgrade_url": "/settings/billing",
                },
            )

        return result


def require_premium(feature: PremiumFeature):
    """
    Decorator to gate a function behind a premium feature check.

    Usage:
        @require_premium(PremiumFeature.AI_AUTO_DISPATCH)
        async def dispatch_agent(org_id: UUID, ...):
            ...
    """

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def wrapper(*args, **kwargs):
            auth_context = kwargs.get("auth") or kwargs.get("ctx")
            if not auth_context or not auth_context.organization:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Organization context required for premium features",
                )

            try:
                plan_type = PlanType(auth_context.organization.plan.value)
            except ValueError:
                plan_type = PlanType.FREE

            result = check_feature_access(feature, plan_type)
            if not result.allowed:
                raise HTTPException(
                    status_code=status.HTTP_402_PAYMENT_REQUIRED,
                    detail={
                        "code": "premium_feature_required",
                        "feature": feature.value,
                        "required_plan": result.required_plan,
                        "upgrade_url": "/settings/billing",
                    },
                )

            return await func(*args, **kwargs)

        return wrapper

    return decorator


class PremiumFeaturesService:
    """Service for managing premium feature access."""

    def check_access(
        self,
        feature: PremiumFeature,
        organization_plan: PlanType,
    ) -> FeatureCheckResult:
        return check_feature_access(feature, organization_plan)

    def get_available_features(self, plan_type: PlanType) -> list[str]:
        return [f.value for f in get_available_features(plan_type)]

    def get_all_features_status(
        self,
        plan_type: PlanType,
    ) -> dict[str, dict[str, Any]]:
        statuses = {}
        for feature in PremiumFeature:
            result = check_feature_access(feature, plan_type)
            statuses[feature.value] = {
                "enabled": result.allowed,
                "required_plan": FEATURE_PLAN_REQUIREMENTS.get(feature, PlanType.ENTERPRISE).value,
            }
        return statuses

    def get_plan_features(self, plan_type: PlanType) -> dict[str, bool]:
        plan = PLANS.get(plan_type)
        if not plan:
            return {}

        return {
            "ai_triage": plan.limits.ai_triage,
            "ai_auto_dispatch": plan.limits.ai_auto_dispatch,
            "ai_project_controls": plan.limits.ai_project_controls,
            "sso_enabled": plan.limits.sso_enabled,
            "audit_logs": plan.limits.audit_logs,
            "custom_workflows": plan.limits.custom_workflows,
            "priority_support": plan.limits.priority_support,
            "custom_integrations": plan.limits.custom_integrations,
            "dedicated_support": plan.limits.dedicated_support,
            "sla_guarantee": plan.limits.sla_guarantee,
            "self_hosted": plan.limits.self_hosted,
            "api_access": plan.limits.api_access,
            "webhooks": plan.limits.webhooks,
        }


def get_premium_service() -> PremiumFeaturesService:
    return PremiumFeaturesService()
