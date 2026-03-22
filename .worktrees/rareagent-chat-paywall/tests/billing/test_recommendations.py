"""Tests for upgrade recommendations."""

from uuid import uuid4

import pytest

from jiraflow.billing.models import PLANS, PlanType
from jiraflow.billing.recommendations import UpgradeRecommendationService


class TestUpgradeRecommendationService:
    @pytest.fixture
    def service(self):
        return UpgradeRecommendationService()

    @pytest.mark.asyncio
    async def test_enterprise_no_upgrade_needed(self, service):
        result = await service.analyze_upgrade_need(
            organization_id=uuid4(),
            current_plan=PlanType.ENTERPRISE,
        )

        assert result.should_upgrade is False
        assert result.recommended_plan is None
        assert "highest" in result.message.lower()

    @pytest.mark.asyncio
    async def test_free_plan_can_recommend_upgrade(self, service):
        result = await service.analyze_upgrade_need(
            organization_id=uuid4(),
            current_plan=PlanType.FREE,
        )

        assert result.current_plan == PlanType.FREE

    @pytest.mark.asyncio
    async def test_annual_savings_calculation(self, service):
        savings = await service.calculate_savings_from_annual(
            organization_id=uuid4(),
            plan_type=PlanType.STARTER,
        )

        assert savings["savings_available"] is True
        assert savings["savings_cents"] > 0
        assert savings["savings_percent"] > 0

    @pytest.mark.asyncio
    async def test_annual_savings_enterprise_not_available(self, service):
        savings = await service.calculate_savings_from_annual(
            organization_id=uuid4(),
            plan_type=PlanType.ENTERPRISE,
        )

        assert savings["savings_available"] is False

    @pytest.mark.asyncio
    async def test_plan_comparison_upgrade(self, service):
        comparison = await service.get_plan_comparison(
            current_plan=PlanType.FREE,
            target_plan=PlanType.STARTER,
        )

        assert comparison["is_upgrade"] is True
        assert comparison["price_difference_cents"] > 0
        assert len(comparison["improvements"]) > 0

    @pytest.mark.asyncio
    async def test_plan_comparison_downgrade(self, service):
        comparison = await service.get_plan_comparison(
            current_plan=PlanType.TEAM,
            target_plan=PlanType.STARTER,
        )

        assert comparison["is_upgrade"] is False

    @pytest.mark.asyncio
    async def test_plan_comparison_includes_features(self, service):
        comparison = await service.get_plan_comparison(
            current_plan=PlanType.STARTER,
            target_plan=PlanType.TEAM,
        )

        assert "SSO/SAML" in comparison["new_features"]
        assert "Audit logs" in comparison["new_features"]


class TestPlanLimitsVerification:
    def test_free_plan_limits_are_lowest(self):
        free = PLANS[PlanType.FREE].limits
        starter = PLANS[PlanType.STARTER].limits

        assert free.tickets_per_month < starter.tickets_per_month
        assert free.repositories < starter.repositories

    def test_enterprise_has_unlimited_resources(self):
        enterprise = PLANS[PlanType.ENTERPRISE].limits

        assert enterprise.tickets_per_month >= 999999
        assert enterprise.repositories >= 999999

    def test_team_has_sso(self):
        team = PLANS[PlanType.TEAM].limits

        assert team.sso_enabled is True

    def test_starter_no_sso(self):
        starter = PLANS[PlanType.STARTER].limits

        assert starter.sso_enabled is False
