"""Tests for subscription gating dependencies."""

from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from fastapi import HTTPException

from jiraflow.billing.gating import (
    ACTIVE_SUBSCRIPTION_STATUSES,
    GRACE_PERIOD_STATUSES,
    PLAN_TIER_ORDER,
    SubscriptionContext,
    get_organization_subscription,
    require_active_subscription,
    require_feature,
    require_plan,
)
from jiraflow.billing.models import PLANS, PlanLimits, PlanType


class TestPlanTierOrder:
    """Tests for plan tier ordering."""

    def test_free_is_lowest_tier(self):
        """Free should be the lowest tier."""
        assert PLAN_TIER_ORDER[PlanType.FREE] == 0

    def test_enterprise_is_highest_tier(self):
        """Enterprise should be the highest tier."""
        assert PLAN_TIER_ORDER[PlanType.ENTERPRISE] == 4

    def test_tiers_are_sequential(self):
        """Tiers should be in order: free < starter < pro < team < enterprise."""
        assert PLAN_TIER_ORDER[PlanType.FREE] < PLAN_TIER_ORDER[PlanType.STARTER]
        assert PLAN_TIER_ORDER[PlanType.STARTER] < PLAN_TIER_ORDER[PlanType.PRO]
        assert PLAN_TIER_ORDER[PlanType.PRO] < PLAN_TIER_ORDER[PlanType.TEAM]
        assert PLAN_TIER_ORDER[PlanType.TEAM] < PLAN_TIER_ORDER[PlanType.ENTERPRISE]


class TestSubscriptionStatuses:
    """Tests for subscription status categorization."""

    def test_active_statuses_include_active(self):
        """Active status should be in active statuses."""
        assert "active" in ACTIVE_SUBSCRIPTION_STATUSES

    def test_active_statuses_include_trialing(self):
        """Trialing status should be in active statuses."""
        assert "trialing" in ACTIVE_SUBSCRIPTION_STATUSES

    def test_grace_period_includes_past_due(self):
        """Past due should be in grace period statuses."""
        assert "past_due" in GRACE_PERIOD_STATUSES


class TestSubscriptionContext:
    """Tests for SubscriptionContext class."""

    @pytest.fixture
    def mock_org(self):
        """Create mock organization."""
        org = MagicMock()
        org.id = uuid4()
        org.name = "Test Org"
        org.plan = "starter"
        org.subscription_status = "active"
        return org

    def test_org_id_property(self, mock_org):
        """org_id property should return organization ID."""
        ctx = SubscriptionContext(
            organization=mock_org,
            plan_type=PlanType.STARTER,
            subscription_status="active",
            limits=PLANS[PlanType.STARTER].limits,
        )
        assert ctx.org_id == mock_org.id

    def test_plan_tier_returns_correct_value(self, mock_org):
        """plan_tier should return correct tier number."""
        ctx = SubscriptionContext(
            organization=mock_org,
            plan_type=PlanType.TEAM,
            subscription_status="active",
            limits=PLANS[PlanType.TEAM].limits,
        )
        assert ctx.plan_tier == PLAN_TIER_ORDER[PlanType.TEAM]

    def test_has_plan_or_higher_same_plan(self, mock_org):
        """Should return True when current plan equals required plan."""
        ctx = SubscriptionContext(
            organization=mock_org,
            plan_type=PlanType.TEAM,
            subscription_status="active",
            limits=PLANS[PlanType.TEAM].limits,
        )
        assert ctx.has_plan_or_higher(PlanType.TEAM) is True

    def test_has_plan_or_higher_higher_plan(self, mock_org):
        """Should return True when current plan exceeds required plan."""
        ctx = SubscriptionContext(
            organization=mock_org,
            plan_type=PlanType.ENTERPRISE,
            subscription_status="active",
            limits=PLANS[PlanType.ENTERPRISE].limits,
        )
        assert ctx.has_plan_or_higher(PlanType.STARTER) is True

    def test_has_plan_or_higher_lower_plan(self, mock_org):
        """Should return False when current plan is below required plan."""
        ctx = SubscriptionContext(
            organization=mock_org,
            plan_type=PlanType.FREE,
            subscription_status="active",
            limits=PLANS[PlanType.FREE].limits,
        )
        assert ctx.has_plan_or_higher(PlanType.TEAM) is False

    def test_has_feature_true(self, mock_org):
        """Should return True when plan has feature."""
        ctx = SubscriptionContext(
            organization=mock_org,
            plan_type=PlanType.TEAM,
            subscription_status="active",
            limits=PLANS[PlanType.TEAM].limits,
        )
        assert ctx.has_feature("sso_enabled") is True

    def test_has_feature_false(self, mock_org):
        """Should return False when plan lacks feature."""
        ctx = SubscriptionContext(
            organization=mock_org,
            plan_type=PlanType.FREE,
            subscription_status="active",
            limits=PLANS[PlanType.FREE].limits,
        )
        assert ctx.has_feature("sso_enabled") is False


class TestGetOrganizationSubscription:
    """Tests for get_organization_subscription dependency."""

    @pytest.fixture
    def mock_auth_context(self):
        """Create mock auth context."""
        ctx = MagicMock()
        ctx.org_id = uuid4()
        return ctx

    @pytest.fixture
    def mock_session(self):
        """Create mock database session."""
        return AsyncMock()

    @pytest.mark.asyncio
    async def test_raises_400_when_no_org_context(self, mock_session):
        """Should raise 400 when no organization context."""
        ctx = MagicMock()
        ctx.org_id = None

        with pytest.raises(HTTPException) as exc_info:
            await get_organization_subscription(ctx, mock_session)

        assert exc_info.value.status_code == 400
        assert "Organization context required" in str(exc_info.value.detail)

    @pytest.mark.asyncio
    async def test_raises_404_when_org_not_found(self, mock_auth_context, mock_session):
        """Should raise 404 when organization not found."""
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute = AsyncMock(return_value=mock_result)

        with pytest.raises(HTTPException) as exc_info:
            await get_organization_subscription(mock_auth_context, mock_session)

        assert exc_info.value.status_code == 404
        assert "Organization not found" in str(exc_info.value.detail)

    @pytest.mark.asyncio
    async def test_returns_subscription_context(self, mock_auth_context, mock_session):
        """Should return SubscriptionContext for valid org."""
        mock_org = MagicMock()
        mock_org.id = mock_auth_context.org_id
        mock_org.plan = "starter"
        mock_org.subscription_status = "active"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_org
        mock_session.execute = AsyncMock(return_value=mock_result)

        result = await get_organization_subscription(mock_auth_context, mock_session)

        assert isinstance(result, SubscriptionContext)
        assert result.plan_type == PlanType.STARTER
        assert result.subscription_status == "active"

    @pytest.mark.asyncio
    async def test_defaults_to_free_for_unknown_plan(self, mock_auth_context, mock_session):
        """Should default to FREE plan for unknown plan types."""
        mock_org = MagicMock()
        mock_org.id = mock_auth_context.org_id
        mock_org.plan = "invalid_plan"
        mock_org.subscription_status = "active"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_org
        mock_session.execute = AsyncMock(return_value=mock_result)

        result = await get_organization_subscription(mock_auth_context, mock_session)

        assert result.plan_type == PlanType.FREE

    @pytest.mark.asyncio
    async def test_detects_grace_period(self, mock_auth_context, mock_session):
        """Should set is_grace_period for past_due status."""
        mock_org = MagicMock()
        mock_org.id = mock_auth_context.org_id
        mock_org.plan = "starter"
        mock_org.subscription_status = "past_due"

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_org
        mock_session.execute = AsyncMock(return_value=mock_result)

        result = await get_organization_subscription(mock_auth_context, mock_session)

        assert result.is_grace_period is True


class TestRequireActiveSubscription:
    """Tests for require_active_subscription dependency."""

    @pytest.fixture
    def mock_org(self):
        """Create mock organization."""
        org = MagicMock()
        org.id = uuid4()
        return org

    @pytest.mark.asyncio
    async def test_raises_402_for_free_plan(self, mock_org):
        """Should raise 402 for free plan users."""
        sub_ctx = SubscriptionContext(
            organization=mock_org,
            plan_type=PlanType.FREE,
            subscription_status="active",
            limits=PLANS[PlanType.FREE].limits,
        )

        with pytest.raises(HTTPException) as exc_info:
            await require_active_subscription(sub_ctx)

        assert exc_info.value.status_code == 402
        assert exc_info.value.detail["error"] == "subscription_required"

    @pytest.mark.asyncio
    async def test_allows_active_subscription(self, mock_org):
        """Should allow active subscriptions."""
        sub_ctx = SubscriptionContext(
            organization=mock_org,
            plan_type=PlanType.STARTER,
            subscription_status="active",
            limits=PLANS[PlanType.STARTER].limits,
        )

        result = await require_active_subscription(sub_ctx)
        assert result == sub_ctx

    @pytest.mark.asyncio
    async def test_allows_trialing_subscription(self, mock_org):
        """Should allow trialing subscriptions."""
        sub_ctx = SubscriptionContext(
            organization=mock_org,
            plan_type=PlanType.STARTER,
            subscription_status="trialing",
            limits=PLANS[PlanType.STARTER].limits,
        )

        result = await require_active_subscription(sub_ctx)
        assert result == sub_ctx

    @pytest.mark.asyncio
    async def test_allows_grace_period(self, mock_org):
        """Should allow access during grace period (past_due)."""
        sub_ctx = SubscriptionContext(
            organization=mock_org,
            plan_type=PlanType.STARTER,
            subscription_status="past_due",
            limits=PLANS[PlanType.STARTER].limits,
            is_grace_period=True,
        )

        result = await require_active_subscription(sub_ctx)
        assert result == sub_ctx

    @pytest.mark.asyncio
    async def test_raises_402_for_canceled_subscription(self, mock_org):
        """Should raise 402 for canceled subscriptions."""
        sub_ctx = SubscriptionContext(
            organization=mock_org,
            plan_type=PlanType.STARTER,
            subscription_status="canceled",
            limits=PLANS[PlanType.STARTER].limits,
        )

        with pytest.raises(HTTPException) as exc_info:
            await require_active_subscription(sub_ctx)

        assert exc_info.value.status_code == 402
        assert exc_info.value.detail["error"] == "subscription_inactive"


class TestRequirePlan:
    """Tests for require_plan dependency factory."""

    @pytest.fixture
    def mock_org(self):
        """Create mock organization."""
        org = MagicMock()
        org.id = uuid4()
        return org

    @pytest.mark.asyncio
    async def test_allows_same_plan(self, mock_org):
        """Should allow access when user has required plan."""
        sub_ctx = SubscriptionContext(
            organization=mock_org,
            plan_type=PlanType.TEAM,
            subscription_status="active",
            limits=PLANS[PlanType.TEAM].limits,
        )

        checker = require_plan(PlanType.TEAM)
        result = await checker(sub_ctx)
        assert result == sub_ctx

    @pytest.mark.asyncio
    async def test_allows_higher_plan(self, mock_org):
        """Should allow access when user has higher plan."""
        sub_ctx = SubscriptionContext(
            organization=mock_org,
            plan_type=PlanType.ENTERPRISE,
            subscription_status="active",
            limits=PLANS[PlanType.ENTERPRISE].limits,
        )

        checker = require_plan(PlanType.STARTER)
        result = await checker(sub_ctx)
        assert result == sub_ctx

    @pytest.mark.asyncio
    async def test_raises_402_for_lower_plan(self, mock_org):
        """Should raise 402 when user has lower plan."""
        sub_ctx = SubscriptionContext(
            organization=mock_org,
            plan_type=PlanType.STARTER,
            subscription_status="active",
            limits=PLANS[PlanType.STARTER].limits,
        )

        checker = require_plan(PlanType.TEAM)
        with pytest.raises(HTTPException) as exc_info:
            await checker(sub_ctx)

        assert exc_info.value.status_code == 402
        assert exc_info.value.detail["error"] == "plan_upgrade_required"
        assert exc_info.value.detail["required_plan"] == "team"

    @pytest.mark.asyncio
    async def test_raises_402_for_free_when_paid_required(self, mock_org):
        """Should raise 402 for free plan when paid plan required."""
        sub_ctx = SubscriptionContext(
            organization=mock_org,
            plan_type=PlanType.FREE,
            subscription_status=None,
            limits=PLANS[PlanType.FREE].limits,
        )

        checker = require_plan(PlanType.STARTER)
        with pytest.raises(HTTPException) as exc_info:
            await checker(sub_ctx)

        assert exc_info.value.status_code == 402

    @pytest.mark.asyncio
    async def test_allows_free_when_free_required(self, mock_org):
        """Should allow free plan when free is minimum requirement."""
        sub_ctx = SubscriptionContext(
            organization=mock_org,
            plan_type=PlanType.FREE,
            subscription_status=None,
            limits=PLANS[PlanType.FREE].limits,
        )

        checker = require_plan(PlanType.FREE)
        result = await checker(sub_ctx)
        assert result == sub_ctx


class TestRequireFeature:
    """Tests for require_feature dependency factory."""

    @pytest.fixture
    def mock_org(self):
        """Create mock organization."""
        org = MagicMock()
        org.id = uuid4()
        return org

    @pytest.mark.asyncio
    async def test_allows_when_feature_available(self, mock_org):
        """Should allow access when feature is available."""
        sub_ctx = SubscriptionContext(
            organization=mock_org,
            plan_type=PlanType.TEAM,
            subscription_status="active",
            limits=PLANS[PlanType.TEAM].limits,
        )

        checker = require_feature("sso_enabled")
        result = await checker(sub_ctx)
        assert result == sub_ctx

    @pytest.mark.asyncio
    async def test_raises_402_when_feature_unavailable(self, mock_org):
        """Should raise 402 when feature is not available."""
        sub_ctx = SubscriptionContext(
            organization=mock_org,
            plan_type=PlanType.FREE,
            subscription_status=None,
            limits=PLANS[PlanType.FREE].limits,
        )

        checker = require_feature("sso_enabled")
        with pytest.raises(HTTPException) as exc_info:
            await checker(sub_ctx)

        assert exc_info.value.status_code == 402
        assert exc_info.value.detail["error"] == "feature_not_available"
        assert "sso_enabled" in exc_info.value.detail["message"]


class TestIntegration:
    """Integration tests for subscription gating."""

    @pytest.fixture
    def mock_org(self):
        """Create mock organization."""
        org = MagicMock()
        org.id = uuid4()
        return org

    @pytest.mark.asyncio
    async def test_enterprise_can_access_all_features(self, mock_org):
        """Enterprise plan should have access to all features."""
        sub_ctx = SubscriptionContext(
            organization=mock_org,
            plan_type=PlanType.ENTERPRISE,
            subscription_status="active",
            limits=PLANS[PlanType.ENTERPRISE].limits,
        )

        assert sub_ctx.has_feature("sso_enabled")
        assert sub_ctx.has_feature("audit_logs")
        assert sub_ctx.has_feature("custom_integrations")
        assert sub_ctx.has_feature("dedicated_support")
        assert sub_ctx.has_feature("sla_guarantee")
        assert sub_ctx.has_feature("self_hosted")

    @pytest.mark.asyncio
    async def test_free_has_limited_features(self, mock_org):
        """Free plan should have limited features."""
        sub_ctx = SubscriptionContext(
            organization=mock_org,
            plan_type=PlanType.FREE,
            subscription_status=None,
            limits=PLANS[PlanType.FREE].limits,
        )

        assert sub_ctx.has_feature("ai_triage") is True
        assert sub_ctx.has_feature("sso_enabled") is False
        assert sub_ctx.has_feature("audit_logs") is False
        assert sub_ctx.has_feature("dedicated_support") is False

    @pytest.mark.asyncio
    async def test_plan_comparison_chain(self, mock_org):
        """Plans should be properly ordered for comparison."""
        plans = [PlanType.FREE, PlanType.STARTER, PlanType.PRO, PlanType.TEAM, PlanType.ENTERPRISE]

        for i, plan in enumerate(plans):
            sub_ctx = SubscriptionContext(
                organization=mock_org,
                plan_type=plan,
                subscription_status="active",
                limits=PLANS[plan].limits,
            )

            for j, required_plan in enumerate(plans):
                if i >= j:
                    assert sub_ctx.has_plan_or_higher(required_plan) is True
                else:
                    assert sub_ctx.has_plan_or_higher(required_plan) is False
