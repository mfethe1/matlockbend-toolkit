"""
Usage Tracking and Limit Enforcement Tests

Comprehensive tests for:
- Usage recording and aggregation
- Plan limit checking
- Overage handling
- Rate limiting
"""

import asyncio
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from jiraflow.billing.models import (
    PLANS,
    PlanType,
    UsageType,
)
from jiraflow.billing.service import BillingService

# ============================================================================
# USAGE RECORDING TESTS
# ============================================================================


class TestUsageRecording:
    """Tests for usage event recording."""

    @pytest.fixture
    def service(self):
        return BillingService()

    @pytest.mark.asyncio
    async def test_record_single_ticket(self, service):
        """Record single ticket usage."""
        org_id = uuid4()
        sub_id = uuid4()

        usage = await service.record_usage(
            organization_id=org_id,
            subscription_id=sub_id,
            usage_type=UsageType.TICKET_PROCESSED,
            quantity=1,
        )

        assert usage.organization_id == org_id
        assert usage.subscription_id == sub_id
        assert usage.usage_type == UsageType.TICKET_PROCESSED
        assert usage.quantity == 1

    @pytest.mark.asyncio
    async def test_record_bulk_tickets(self, service):
        """Record bulk ticket processing."""
        org_id = uuid4()
        sub_id = uuid4()

        usage = await service.record_usage(
            organization_id=org_id,
            subscription_id=sub_id,
            usage_type=UsageType.TICKET_PROCESSED,
            quantity=100,
            metadata={"batch_id": "batch-123"},
        )

        assert usage.quantity == 100
        assert usage.metadata["batch_id"] == "batch-123"

    @pytest.mark.asyncio
    async def test_record_agent_minutes(self, service):
        """Record AI agent usage in minutes."""
        org_id = uuid4()
        sub_id = uuid4()

        usage = await service.record_usage(
            organization_id=org_id,
            subscription_id=sub_id,
            usage_type=UsageType.AGENT_MINUTES,
            quantity=45,
            metadata={
                "task_id": "task-456",
                "model": "gpt-4",
            },
        )

        assert usage.usage_type == UsageType.AGENT_MINUTES
        assert usage.quantity == 45

    @pytest.mark.asyncio
    async def test_record_api_calls(self, service):
        """Record API call usage."""
        org_id = uuid4()
        sub_id = uuid4()

        usage = await service.record_usage(
            organization_id=org_id,
            subscription_id=sub_id,
            usage_type=UsageType.API_CALLS,
            quantity=50,
            metadata={
                "endpoint": "/api/v1/tickets",
                "method": "GET",
            },
        )

        assert usage.usage_type == UsageType.API_CALLS
        assert usage.quantity == 50

    @pytest.mark.asyncio
    async def test_record_storage_usage(self, service):
        """Record storage usage in GB."""
        org_id = uuid4()
        sub_id = uuid4()

        usage = await service.record_usage(
            organization_id=org_id,
            subscription_id=sub_id,
            usage_type=UsageType.STORAGE_GB,
            quantity=5,
            metadata={"type": "attachments"},
        )

        assert usage.usage_type == UsageType.STORAGE_GB
        assert usage.quantity == 5

    @pytest.mark.asyncio
    async def test_usage_period_boundaries(self, service):
        """Usage should have correct period boundaries."""
        org_id = uuid4()
        sub_id = uuid4()

        usage = await service.record_usage(
            organization_id=org_id,
            subscription_id=sub_id,
            usage_type=UsageType.TICKET_PROCESSED,
            quantity=1,
        )

        # Period start should be first of month
        assert usage.period_start.day == 1
        assert usage.period_start.hour == 0
        assert usage.period_start.minute == 0

        # Period end should be after period start
        assert usage.period_end > usage.period_start


# ============================================================================
# USAGE SUMMARY TESTS
# ============================================================================


class TestUsageSummary:
    """Tests for usage aggregation and summary."""

    @pytest.fixture
    def service(self):
        return BillingService()

    @pytest.mark.asyncio
    async def test_get_usage_summary(self, service):
        """Get aggregated usage for a period."""
        org_id = uuid4()
        now = datetime.now(UTC)
        period_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        period_end = (period_start + timedelta(days=32)).replace(day=1)

        summary = await service.get_usage_summary(
            organization_id=org_id,
            period_start=period_start,
            period_end=period_end,
        )

        assert summary.organization_id == org_id
        assert summary.period_start == period_start
        assert summary.period_end == period_end
        assert hasattr(summary, "tickets_processed")
        assert hasattr(summary, "agent_minutes_used")
        assert hasattr(summary, "api_calls")

    @pytest.mark.asyncio
    async def test_summary_includes_limits(self, service):
        """Summary should include plan limits."""
        org_id = uuid4()
        now = datetime.now(UTC)

        summary = await service.get_usage_summary(
            organization_id=org_id,
            period_start=now,
            period_end=now + timedelta(days=30),
        )

        assert hasattr(summary, "tickets_limit")
        assert hasattr(summary, "agent_minutes_limit")
        assert hasattr(summary, "api_calls_limit")


# ============================================================================
# LIMIT CHECKING TESTS
# ============================================================================


class TestLimitChecking:
    """Tests for usage limit enforcement."""

    @pytest.fixture
    def mock_db_session(self):
        from unittest.mock import AsyncMock, MagicMock
        from jiraflow.core.models import OrganizationModel

        org_id = uuid4()
        mock_session = AsyncMock()

        mock_org = MagicMock(spec=OrganizationModel)
        mock_org.id = org_id
        mock_org.plan = "starter"

        mock_org_result = MagicMock()
        mock_org_result.scalar_one_or_none.return_value = mock_org

        mock_usage_result = MagicMock()
        mock_usage_result.scalars.return_value.all.return_value = []

        mock_session.execute = AsyncMock(side_effect=[mock_org_result, mock_usage_result])
        return mock_session, org_id

    @pytest.mark.asyncio
    async def test_check_under_limit(self, mock_db_session):
        """Should allow usage under limit."""
        mock_session, org_id = mock_db_session
        service = BillingService(db=mock_session)

        allowed, current, limit = await service.check_usage_limit(
            organization_id=org_id,
            usage_type=UsageType.TICKETS,
            requested_quantity=1,
        )

        assert allowed is True

    @pytest.mark.asyncio
    async def test_check_returns_current_usage(self, mock_db_session):
        """Should return current usage count."""
        mock_session, org_id = mock_db_session
        service = BillingService(db=mock_session)

        allowed, current, limit = await service.check_usage_limit(
            organization_id=org_id,
            usage_type=UsageType.API_CALLS,
            requested_quantity=100,
        )

        assert isinstance(current, int)
        assert current >= 0

    @pytest.mark.asyncio
    async def test_check_returns_limit(self, mock_db_session):
        """Should return plan limit."""
        mock_session, org_id = mock_db_session
        service = BillingService(db=mock_session)

        allowed, current, limit = await service.check_usage_limit(
            organization_id=org_id,
            usage_type=UsageType.TICKETS,
            requested_quantity=1,
        )

        assert isinstance(limit, int)
        assert limit > 0


# ============================================================================
# PLAN LIMITS TESTS
# ============================================================================


class TestPlanLimits:
    """Tests for plan limit definitions."""

    def test_free_plan_limits(self):
        """Free plan should have restricted limits."""
        plan = PLANS[PlanType.FREE]
        limits = plan.limits

        assert limits.tickets_per_month == 50
        assert limits.repositories == 1
        assert limits.agent_minutes_per_month == 30
        assert limits.seats_included == 3
        assert limits.max_seats == 3
        assert limits.sso_enabled is False
        assert limits.audit_logs is False

    def test_starter_plan_limits(self):
        """Starter plan should have moderate limits."""
        plan = PLANS[PlanType.STARTER]
        limits = plan.limits

        assert limits.tickets_per_month == 100
        assert limits.repositories == 3
        assert limits.agent_minutes_per_month == 120
        assert limits.seats_included == 5
        assert limits.custom_workflows is True
        assert limits.ai_auto_dispatch is True

    def test_pro_plan_limits(self):
        """Pro plan should have professional-grade limits."""
        plan = PLANS[PlanType.PRO]
        limits = plan.limits

        assert limits.tickets_per_month == 300
        assert limits.repositories == 5
        assert limits.agent_minutes_per_month == 300
        assert limits.seats_included == 10
        assert limits.max_seats == 25
        assert limits.price_per_additional_seat == 2000  # $20/seat
        assert limits.custom_workflows is True
        assert limits.priority_support is True
        assert limits.audit_logs is True
        assert limits.audit_log_retention_days == 30
        assert limits.sso_enabled is False  # SSO is Team+
        assert limits.ai_triage is True
        assert limits.ai_auto_dispatch is True

    def test_team_plan_limits(self):
        """Team plan should have generous limits."""
        plan = PLANS[PlanType.TEAM]
        limits = plan.limits

        assert limits.tickets_per_month == 500
        assert limits.repositories == 10
        assert limits.agent_minutes_per_month == 600
        assert limits.seats_included == 10
        assert limits.sso_enabled is True
        assert limits.audit_logs is True
        assert limits.custom_integrations is True

    def test_enterprise_plan_limits(self):
        """Enterprise plan should be unlimited."""
        plan = PLANS[PlanType.ENTERPRISE]
        limits = plan.limits

        assert limits.tickets_per_month == 999999
        assert limits.repositories == 999999
        assert limits.agent_minutes_per_month == 999999
        assert limits.self_hosted is True
        assert limits.sla_guarantee is True
        assert limits.dedicated_support is True

    def test_limits_increase_progressively(self):
        """Higher tiers should have more resources."""
        free = PLANS[PlanType.FREE].limits
        starter = PLANS[PlanType.STARTER].limits
        pro = PLANS[PlanType.PRO].limits
        team = PLANS[PlanType.TEAM].limits
        enterprise = PLANS[PlanType.ENTERPRISE].limits

        # Tickets
        assert free.tickets_per_month < starter.tickets_per_month
        assert starter.tickets_per_month < pro.tickets_per_month
        assert pro.tickets_per_month < team.tickets_per_month
        assert team.tickets_per_month < enterprise.tickets_per_month

        # Repositories
        assert free.repositories < starter.repositories
        assert starter.repositories < pro.repositories
        assert pro.repositories < team.repositories

        # Agent minutes
        assert free.agent_minutes_per_month < starter.agent_minutes_per_month
        assert starter.agent_minutes_per_month < pro.agent_minutes_per_month
        assert pro.agent_minutes_per_month < team.agent_minutes_per_month

    def test_premium_features_gated(self):
        """Premium features should be tier-gated."""
        free = PLANS[PlanType.FREE].limits
        starter = PLANS[PlanType.STARTER].limits
        pro = PLANS[PlanType.PRO].limits
        team = PLANS[PlanType.TEAM].limits

        # SSO - Team+ only
        assert free.sso_enabled is False
        assert starter.sso_enabled is False
        assert pro.sso_enabled is False
        assert team.sso_enabled is True

        # Audit logs - Pro+ (but Team has longer retention)
        assert free.audit_logs is False
        assert starter.audit_logs is False
        assert pro.audit_logs is True
        assert team.audit_logs is True

        # Priority support - Pro+
        assert free.priority_support is False
        assert starter.priority_support is False
        assert pro.priority_support is True
        assert team.priority_support is True

    def test_ai_features_progression(self):
        """AI features should progress through tiers."""
        free = PLANS[PlanType.FREE].limits
        starter = PLANS[PlanType.STARTER].limits
        pro = PLANS[PlanType.PRO].limits
        team = PLANS[PlanType.TEAM].limits

        # All plans have AI triage
        assert free.ai_triage is True
        assert starter.ai_triage is True
        assert pro.ai_triage is True
        assert team.ai_triage is True

        # Auto-dispatch requires paid plan
        assert free.ai_auto_dispatch is False
        assert starter.ai_auto_dispatch is True
        assert pro.ai_auto_dispatch is True
        assert team.ai_auto_dispatch is True

        # Project controls require team+
        assert free.ai_project_controls is False
        assert starter.ai_project_controls is False
        assert pro.ai_project_controls is False
        assert team.ai_project_controls is True


# ============================================================================
# SUBSCRIPTION EFFECTIVE LIMITS TESTS
# ============================================================================


class TestSubscriptionEffectiveLimits:
    """Tests for subscription-level limit calculations."""

    def test_subscription_default_limits(self):
        """Subscription should use plan defaults."""
        from jiraflow.billing.models import BillingInterval, Subscription

        now = datetime.now(UTC)
        subscription = Subscription(
            organization_id=uuid4(),
            plan_type=PlanType.STARTER,
            billing_interval=BillingInterval.MONTHLY,
            current_period_start=now,
            current_period_end=now + timedelta(days=30),
        )

        limits = subscription.get_effective_limits()

        assert limits.tickets_per_month == 100
        assert limits.repositories == 3

    def test_subscription_custom_limits(self):
        """Subscription should apply custom limit overrides."""
        from jiraflow.billing.models import BillingInterval, Subscription

        now = datetime.now(UTC)
        subscription = Subscription(
            organization_id=uuid4(),
            plan_type=PlanType.STARTER,
            billing_interval=BillingInterval.MONTHLY,
            current_period_start=now,
            current_period_end=now + timedelta(days=30),
            custom_limits={
                "tickets_per_month": 200,  # Override
                "repositories": 10,  # Override
            },
        )

        limits = subscription.get_effective_limits()

        assert limits.tickets_per_month == 200
        assert limits.repositories == 10
        # Other limits should still be from plan
        assert limits.agent_minutes_per_month == 120


# ============================================================================
# OVERAGE HANDLING TESTS
# ============================================================================


class TestOverageHandling:
    """Tests for overage scenarios."""

    @pytest.mark.asyncio
    async def test_soft_limit_warning(self):
        """Should warn at soft limit threshold."""
        # This would integrate with notification system
        # Currently placeholder for future implementation
        pass

    @pytest.mark.asyncio
    async def test_hard_limit_rejection(self):
        """Should reject at hard limit."""
        # This would integrate with limit enforcement
        # Currently placeholder for future implementation
        pass


# ============================================================================
# CONCURRENT USAGE TESTS
# ============================================================================


class TestConcurrentUsage:
    """Tests for concurrent usage recording."""

    @pytest.mark.asyncio
    async def test_concurrent_recordings(self):
        """Should handle concurrent usage recordings."""
        service = BillingService()
        org_id = uuid4()
        sub_id = uuid4()

        async def record_usage(i: int):
            return await service.record_usage(
                organization_id=org_id,
                subscription_id=sub_id,
                usage_type=UsageType.TICKET_PROCESSED,
                quantity=1,
                metadata={"index": i},
            )

        tasks = [record_usage(i) for i in range(100)]
        results = await asyncio.gather(*tasks)

        assert len(results) == 100
        assert all(r.quantity == 1 for r in results)

    @pytest.mark.asyncio
    async def test_concurrent_limit_checks(self):
        """Should handle concurrent limit checks."""
        from unittest.mock import AsyncMock, MagicMock
        from jiraflow.core.models import OrganizationModel

        org_id = uuid4()
        mock_session = AsyncMock()

        mock_org = MagicMock(spec=OrganizationModel)
        mock_org.id = org_id
        mock_org.plan = "starter"

        mock_org_result = MagicMock()
        mock_org_result.scalar_one_or_none.return_value = mock_org

        mock_usage_result = MagicMock()
        mock_usage_result.scalars.return_value.all.return_value = []

        mock_session.execute = AsyncMock(
            side_effect=lambda _: mock_org_result if "org" in str(_).lower() else mock_usage_result
        )

        def make_mock_result(stmt):
            stmt_str = str(stmt)
            if "organization" in stmt_str.lower():
                return mock_org_result
            return mock_usage_result

        mock_session.execute = AsyncMock(side_effect=make_mock_result)

        service = BillingService(db=mock_session)

        async def check_limit(i: int):
            return await service.check_usage_limit(
                organization_id=org_id,
                usage_type=UsageType.API_CALLS,
                requested_quantity=1,
            )

        tasks = [check_limit(i) for i in range(100)]
        results = await asyncio.gather(*tasks)

        assert len(results) == 100
        assert all(r[0] for r in results)


# ============================================================================
# USAGE METADATA TESTS
# ============================================================================


class TestUsageMetadata:
    """Tests for usage metadata tracking."""

    @pytest.mark.asyncio
    async def test_endpoint_tracking(self):
        """Should track API endpoint in metadata."""
        service = BillingService()

        usage = await service.record_usage(
            organization_id=uuid4(),
            subscription_id=uuid4(),
            usage_type=UsageType.API_CALLS,
            quantity=1,
            metadata={
                "endpoint": "/api/v1/tickets/123",
                "method": "PATCH",
                "response_code": 200,
            },
        )

        assert usage.metadata["endpoint"] == "/api/v1/tickets/123"
        assert usage.metadata["method"] == "PATCH"
        assert usage.metadata["response_code"] == 200

    @pytest.mark.asyncio
    async def test_agent_task_tracking(self):
        """Should track agent task details in metadata."""
        service = BillingService()

        usage = await service.record_usage(
            organization_id=uuid4(),
            subscription_id=uuid4(),
            usage_type=UsageType.AGENT_MINUTES,
            quantity=15,
            metadata={
                "task_id": str(uuid4()),
                "ticket_id": "PROJ-123",
                "model": "claude-3-opus",
                "tokens_used": 4500,
            },
        )

        assert "task_id" in usage.metadata
        assert usage.metadata["ticket_id"] == "PROJ-123"
        assert usage.metadata["model"] == "claude-3-opus"

    @pytest.mark.asyncio
    async def test_batch_processing_tracking(self):
        """Should track batch processing details."""
        service = BillingService()

        usage = await service.record_usage(
            organization_id=uuid4(),
            subscription_id=uuid4(),
            usage_type=UsageType.TICKET_PROCESSED,
            quantity=50,
            metadata={
                "batch_id": "batch-20260131-001",
                "source": "jira_webhook",
                "processing_time_ms": 2500,
            },
        )

        assert usage.metadata["batch_id"] == "batch-20260131-001"
        assert usage.metadata["source"] == "jira_webhook"
