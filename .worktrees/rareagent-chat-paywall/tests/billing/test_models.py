"""Tests for billing models."""


from types import SimpleNamespace

from jiraflow.billing.models import (
    PLANS,
    BillingInterval,
    Plan,
    PlanLimits,
    PlanType,
    SubscriptionStatus,
    UsageType,
    apply_plan_overrides,
)


class TestPlanType:
    """Tests for plan type enum."""

    def test_all_plan_types_defined(self):
        """All expected plan types should be defined."""
        types = [t.value for t in PlanType]

        assert "free" in types
        assert "starter" in types
        assert "pro" in types  # New Pro tier
        assert "team" in types
        assert "enterprise" in types


class TestBillingInterval:
    """Tests for billing interval enum."""

    def test_billing_intervals_defined(self):
        """Monthly and annual intervals should be defined."""
        intervals = [i.value for i in BillingInterval]

        assert "monthly" in intervals
        assert "annual" in intervals


class TestSubscriptionStatus:
    """Tests for subscription status enum."""

    def test_subscription_statuses_defined(self):
        """All subscription statuses should be defined."""
        statuses = [s.value for s in SubscriptionStatus]

        assert "active" in statuses
        assert "trialing" in statuses
        assert "past_due" in statuses
        assert "canceled" in statuses
        # Note: "paused" is not a standard Stripe status, using "incomplete" instead
        assert "incomplete" in statuses


class TestUsageType:
    """Tests for usage type enum."""

    def test_usage_types_defined(self):
        """All usage types should be defined."""
        types = [t.value for t in UsageType]

        assert "ticket_processed" in types  # Singular form
        assert "agent_minutes" in types
        assert "api_calls" in types


class TestPlanLimits:
    """Tests for plan limits model."""

    def test_plan_limits_creation(self):
        """Plan limits should be created with all fields."""
        limits = PlanLimits(
            tickets_per_month=100,
            repositories=5,
            seats_included=3,
            agent_minutes_per_month=300,
            api_rate_limit=60,
            retention_days=30,
        )

        assert limits.tickets_per_month == 100
        assert limits.repositories == 5
        assert limits.seats_included == 3

    def test_plan_limits_default_features(self):
        """Feature flags should default to False."""
        limits = PlanLimits(
            tickets_per_month=100,
            repositories=5,
            seats_included=1,
        )

        assert limits.sso_enabled is False
        assert limits.audit_logs is False
        assert limits.priority_support is False
        assert limits.self_hosted is False


class TestPlan:
    """Tests for plan model."""

    def test_plan_creation(self):
        """Plan should be created with all fields."""
        limits = PlanLimits(
            tickets_per_month=50,
            repositories=1,
            seats_included=1,
        )

        plan = Plan(
            id="free",
            name="Free",
            description="Get started with basic features",
            type=PlanType.FREE,
            limits=limits,
            price_monthly=0,
            price_annual=0,
        )

        assert plan.id == "free"
        assert plan.name == "Free"
        assert plan.type == PlanType.FREE
        assert plan.price_monthly == 0

    def test_plan_annual_discount(self):
        """Annual price should be discounted."""
        limits = PlanLimits(
            tickets_per_month=200,
            repositories=5,
            seats_included=3,
        )

        plan = Plan(
            id="starter",
            name="Starter",
            description="For small teams",
            type=PlanType.STARTER,
            limits=limits,
            price_monthly=9900,  # $99
            price_annual=95000,  # $950 (save ~$200)
        )

        monthly_equivalent = plan.price_monthly * 12
        annual_savings = monthly_equivalent - plan.price_annual

        assert annual_savings > 0  # Annual should be cheaper


class TestPLANS:
    """Tests for predefined plans."""

    def test_apply_plan_overrides_sets_free_price_id(self):
        """apply_plan_overrides should wire Free plan Stripe price ID from settings."""
        free = PLANS[PlanType.FREE]
        original = free.stripe_price_id_monthly
        try:
            settings = SimpleNamespace(stripe_price_free_monthly="price_free_123")
            apply_plan_overrides(settings)
            assert free.stripe_price_id_monthly == "price_free_123"
        finally:
            free.stripe_price_id_monthly = original

    def test_all_plans_defined(self):
        """All plan types should have a definition."""
        assert PlanType.FREE in PLANS
        assert PlanType.STARTER in PLANS
        assert PlanType.PRO in PLANS  # New Pro tier
        assert PlanType.TEAM in PLANS
        assert PlanType.ENTERPRISE in PLANS

    def test_free_plan_is_free(self):
        """Free plan should have $0 price."""
        free_plan = PLANS[PlanType.FREE]

        assert free_plan.price_monthly == 0
        assert free_plan.price_annual == 0

    def test_pro_plan_pricing(self):
        """Pro plan should have correct pricing."""
        pro_plan = PLANS[PlanType.PRO]

        assert pro_plan.price_monthly == 19900  # $199
        assert pro_plan.price_annual == 199000  # $1990

    def test_plans_have_increasing_limits(self):
        """Higher tier plans should have more resources."""
        free = PLANS[PlanType.FREE]
        starter = PLANS[PlanType.STARTER]
        pro = PLANS[PlanType.PRO]
        team = PLANS[PlanType.TEAM]
        enterprise = PLANS[PlanType.ENTERPRISE]

        # Tickets should increase
        assert free.limits.tickets_per_month < starter.limits.tickets_per_month
        assert starter.limits.tickets_per_month < pro.limits.tickets_per_month
        assert pro.limits.tickets_per_month < team.limits.tickets_per_month
        assert team.limits.tickets_per_month <= enterprise.limits.tickets_per_month

        # Repositories should increase
        assert free.limits.repositories < starter.limits.repositories
        assert starter.limits.repositories < pro.limits.repositories
        assert pro.limits.repositories < team.limits.repositories

    def test_enterprise_has_all_features(self):
        """Enterprise plan should have all features."""
        enterprise = PLANS[PlanType.ENTERPRISE]

        assert enterprise.limits.sso_enabled is True
        assert enterprise.limits.audit_logs is True
        assert enterprise.limits.priority_support is True
        assert enterprise.limits.self_hosted is True

    def test_free_plan_has_limited_features(self):
        """Free plan should not have premium features."""
        free = PLANS[PlanType.FREE]

        assert free.limits.sso_enabled is False
        assert free.limits.audit_logs is False
        assert free.limits.priority_support is False
        assert free.limits.self_hosted is False

    def test_pro_plan_features(self):
        """Pro plan should have mid-tier features."""
        pro = PLANS[PlanType.PRO]

        assert pro.limits.priority_support is True
        assert pro.limits.audit_logs is True
        assert pro.limits.sso_enabled is False  # SSO is Team+
        assert pro.limits.ai_triage is True
        assert pro.limits.ai_auto_dispatch is True

    def test_team_plan_has_sso(self):
        """Team plan should include SSO."""
        team = PLANS[PlanType.TEAM]

        assert team.limits.sso_enabled is True

    def test_plans_have_sort_order(self):
        """Plans should have sort order for display."""
        for plan in PLANS.values():
            assert hasattr(plan, "sort_order")
            assert isinstance(plan.sort_order, int)

    def test_plans_sorted_by_price(self):
        """Sort order should match price ordering for standard plans."""
        # Exclude enterprise (custom pricing shows as $0)
        standard_plans = [p for p in PLANS.values() if p.type != PlanType.ENTERPRISE]
        sorted_plans = sorted(standard_plans, key=lambda p: p.sort_order)

        prices = [p.price_monthly for p in sorted_plans]
        assert prices == sorted(prices)  # Prices should be in order

    def test_visible_plans(self):
        """Most plans should be visible."""
        visible_count = sum(1 for p in PLANS.values() if p.is_visible)

        assert visible_count >= 4  # Free, Starter, Pro, Team visible

    def test_popular_plan_marked(self):
        """Pro plan should be marked as popular."""
        popular_plans = [p for p in PLANS.values() if p.is_popular]

        assert len(popular_plans) == 1
        assert popular_plans[0].type == PlanType.PRO  # Pro is now the popular choice
