"""Upgrade recommendations based on usage patterns."""

from uuid import UUID

import structlog
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from jiraflow.billing.models import PLANS, PlanType
from jiraflow.billing.usage import UsageSummaryResult, UsageTracker

logger = structlog.get_logger()


class UpgradeReason(BaseModel):
    reason_type: str
    message: str
    current_value: int | float
    limit_value: int
    usage_percent: float


class UpgradeRecommendation(BaseModel):
    should_upgrade: bool
    current_plan: PlanType
    recommended_plan: PlanType | None = None
    reasons: list[UpgradeReason] = Field(default_factory=list)
    estimated_monthly_savings: int = 0
    urgency: str = "low"
    message: str = ""


class SavingsAnalysis(BaseModel):
    current_plan: PlanType
    current_monthly_cost: int
    usage_summary: dict[str, int]
    potential_upgrades: list[dict]


class UpgradeRecommendationService:
    def __init__(self, db: AsyncSession | None = None):
        self.db = db
        self.usage_tracker = UsageTracker(db) if db else None

    async def analyze_upgrade_need(
        self,
        organization_id: UUID,
        current_plan: PlanType,
    ) -> UpgradeRecommendation:
        if current_plan == PlanType.ENTERPRISE:
            return UpgradeRecommendation(
                should_upgrade=False,
                current_plan=current_plan,
                message="You're on our highest tier plan.",
            )

        if not self.usage_tracker:
            return UpgradeRecommendation(
                should_upgrade=False,
                current_plan=current_plan,
                message="Unable to analyze usage without database connection.",
            )

        usage = await self.usage_tracker.get_usage_summary(organization_id)
        current_limits = PLANS[current_plan].limits

        reasons: list[UpgradeReason] = []

        tickets_percent = self._calc_percent(
            usage.tickets_processed, current_limits.tickets_per_month
        )
        if tickets_percent >= 80:
            reasons.append(
                UpgradeReason(
                    reason_type="tickets",
                    message=f"You've used {tickets_percent:.0f}% of your monthly ticket quota",
                    current_value=usage.tickets_processed,
                    limit_value=current_limits.tickets_per_month,
                    usage_percent=tickets_percent,
                )
            )

        agent_percent = self._calc_percent(usage.agent_runs, current_limits.agent_minutes_per_month)
        if agent_percent >= 80:
            reasons.append(
                UpgradeReason(
                    reason_type="agent_runs",
                    message=f"You've used {agent_percent:.0f}% of your agent minutes",
                    current_value=usage.agent_runs,
                    limit_value=current_limits.agent_minutes_per_month,
                    usage_percent=agent_percent,
                )
            )

        api_percent = self._calc_percent(usage.api_calls, current_limits.api_calls_per_month)
        if api_percent >= 80:
            reasons.append(
                UpgradeReason(
                    reason_type="api_calls",
                    message=f"You've used {api_percent:.0f}% of your API call limit",
                    current_value=usage.api_calls,
                    limit_value=current_limits.api_calls_per_month,
                    usage_percent=api_percent,
                )
            )

        if not reasons:
            return UpgradeRecommendation(
                should_upgrade=False,
                current_plan=current_plan,
                message="Your current plan fits your usage well.",
            )

        recommended_plan = self._find_best_plan(usage, current_plan)

        max_usage = max(r.usage_percent for r in reasons)
        urgency = "critical" if max_usage >= 100 else "high" if max_usage >= 90 else "medium"

        return UpgradeRecommendation(
            should_upgrade=True,
            current_plan=current_plan,
            recommended_plan=recommended_plan,
            reasons=reasons,
            urgency=urgency,
            message=self._generate_upgrade_message(recommended_plan, reasons, urgency),
        )

    def _calc_percent(self, current: int, limit: int) -> float:
        if limit <= 0 or limit >= 999999:
            return 0.0
        return (current / limit) * 100

    def _find_best_plan(
        self,
        usage: UsageSummaryResult,
        current_plan: PlanType,
    ) -> PlanType:
        plan_order = [PlanType.FREE, PlanType.STARTER, PlanType.TEAM, PlanType.ENTERPRISE]
        current_idx = plan_order.index(current_plan)

        for plan_type in plan_order[current_idx + 1 :]:
            plan = PLANS[plan_type]
            limits = plan.limits

            if (
                usage.tickets_processed < limits.tickets_per_month * 0.8
                and usage.agent_runs < limits.agent_minutes_per_month * 0.8
                and usage.api_calls < limits.api_calls_per_month * 0.8
            ):
                return plan_type

        return PlanType.ENTERPRISE

    def _generate_upgrade_message(
        self,
        recommended_plan: PlanType | None,
        reasons: list[UpgradeReason],
        urgency: str,
    ) -> str:
        if not recommended_plan:
            return "Consider upgrading to continue uninterrupted service."

        plan = PLANS[recommended_plan]

        if urgency == "critical":
            return f"You've exceeded limits. Upgrade to {plan.name} to restore full functionality."
        elif urgency == "high":
            return f"You're approaching limits. Upgrade to {plan.name} for more capacity."
        else:
            return f"Based on your usage, {plan.name} would be a better fit."

    async def calculate_savings_from_annual(
        self,
        organization_id: UUID,
        plan_type: PlanType,
    ) -> dict:
        plan = PLANS.get(plan_type)
        if not plan:
            return {"error": "Invalid plan type"}

        monthly_total = plan.price_monthly * 12
        annual_total = plan.price_annual

        if annual_total <= 0:
            return {
                "savings_available": False,
                "reason": "Annual billing not available for this plan",
            }

        savings = monthly_total - annual_total
        savings_percent = (savings / monthly_total * 100) if monthly_total > 0 else 0

        return {
            "savings_available": True,
            "monthly_billing_annual_cost": monthly_total,
            "annual_billing_cost": annual_total,
            "savings_cents": savings,
            "savings_dollars": savings / 100,
            "savings_percent": round(savings_percent, 1),
            "equivalent_free_months": round(savings / plan.price_monthly, 1)
            if plan.price_monthly > 0
            else 0,
        }

    async def get_plan_comparison(
        self,
        current_plan: PlanType,
        target_plan: PlanType,
    ) -> dict:
        current = PLANS.get(current_plan)
        target = PLANS.get(target_plan)

        if not current or not target:
            return {"error": "Invalid plan type"}

        price_diff = target.price_monthly - current.price_monthly
        is_upgrade = price_diff > 0

        improvements = []

        if target.limits.tickets_per_month > current.limits.tickets_per_month:
            increase = target.limits.tickets_per_month - current.limits.tickets_per_month
            improvements.append(f"+{increase:,} tickets/month")

        if target.limits.agent_minutes_per_month > current.limits.agent_minutes_per_month:
            increase = (
                target.limits.agent_minutes_per_month - current.limits.agent_minutes_per_month
            )
            improvements.append(f"+{increase} agent minutes/month")

        if target.limits.repositories > current.limits.repositories:
            if target.limits.repositories >= 999999:
                improvements.append("Unlimited repositories")
            else:
                increase = target.limits.repositories - current.limits.repositories
                improvements.append(f"+{increase} repositories")

        new_features = []
        if target.limits.sso_enabled and not current.limits.sso_enabled:
            new_features.append("SSO/SAML")
        if target.limits.audit_logs and not current.limits.audit_logs:
            new_features.append("Audit logs")
        if target.limits.priority_support and not current.limits.priority_support:
            new_features.append("Priority support")
        if target.limits.self_hosted and not current.limits.self_hosted:
            new_features.append("Self-hosted option")

        return {
            "current_plan": current_plan.value,
            "target_plan": target_plan.value,
            "is_upgrade": is_upgrade,
            "price_difference_cents": abs(price_diff),
            "price_difference_dollars": abs(price_diff) / 100,
            "improvements": improvements,
            "new_features": new_features,
        }


_recommendation_service: UpgradeRecommendationService | None = None


def get_recommendation_service(db: AsyncSession | None = None) -> UpgradeRecommendationService:
    global _recommendation_service
    if _recommendation_service is None or db is not None:
        _recommendation_service = UpgradeRecommendationService(db)
    return _recommendation_service
