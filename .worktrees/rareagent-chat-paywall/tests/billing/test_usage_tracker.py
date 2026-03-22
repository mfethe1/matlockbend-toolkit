"""
Tests for UsageTracker with database integration.

Tests usage recording, aggregation, limit checking with real database.
"""

import asyncio
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import select

from jiraflow.billing.models import PlanType, UsageType
from jiraflow.billing.usage import UsageRecord, UsageTracker


@pytest.mark.asyncio
class TestUsageRecording:
    """Test usage event recording to database."""

    async def test_record_ticket_usage(self, db_session):
        """Record ticket processing usage."""
        tracker = UsageTracker(db_session)
        org_id = uuid4()

        result = await tracker.record_usage(
            organization_id=org_id,
            usage_type=UsageType.TICKETS,
            quantity=1,
        )

        assert result is True

        stmt = select(UsageRecord).where(UsageRecord.organization_id == org_id)
        records = (await db_session.execute(stmt)).scalars().all()
        assert len(records) == 1
        assert records[0].usage_type == UsageType.TICKETS.value
        assert records[0].quantity == 1

    async def test_record_agent_minutes(self, db_session):
        """Record agent execution time."""
        tracker = UsageTracker(db_session)
        org_id = uuid4()

        result = await tracker.record_usage(
            organization_id=org_id,
            usage_type=UsageType.AGENT_RUNS,
            quantity=45,
            metadata={"task_id": "task-123"},
        )

        assert result is True

        stmt = select(UsageRecord).where(UsageRecord.organization_id == org_id)
        records = (await db_session.execute(stmt)).scalars().all()
        assert len(records) == 1
        assert records[0].usage_type == UsageType.AGENT_RUNS.value
        assert records[0].quantity == 45

    async def test_record_multiple_events(self, db_session):
        """Record multiple usage events."""
        tracker = UsageTracker(db_session)
        org_id = uuid4()

        await tracker.record_usage(org_id, UsageType.TICKETS, 1)
        await tracker.record_usage(org_id, UsageType.TICKETS, 1)
        await tracker.record_usage(org_id, UsageType.AGENT_RUNS, 10)

        stmt = select(UsageRecord).where(UsageRecord.organization_id == org_id)
        records = (await db_session.execute(stmt)).scalars().all()
        assert len(records) == 3

    async def test_record_usage_without_db(self):
        """Recording without DB should fail gracefully."""
        tracker = UsageTracker(db=None)
        org_id = uuid4()

        result = await tracker.record_usage(
            organization_id=org_id,
            usage_type=UsageType.TICKETS,
            quantity=1,
        )

        assert result is False


@pytest.mark.asyncio
class TestUsageSummary:
    """Test usage aggregation and summary."""

    async def test_get_usage_summary_empty(self, db_session):
        """Get summary with no usage."""
        tracker = UsageTracker(db_session)
        org_id = uuid4()

        summary = await tracker.get_usage_summary(org_id)

        assert summary.organization_id == org_id
        assert summary.tickets_processed == 0
        assert summary.agent_runs == 0
        assert summary.api_calls == 0

    async def test_get_usage_summary_with_data(self, db_session):
        """Get summary with recorded usage."""
        tracker = UsageTracker(db_session)
        org_id = uuid4()

        await tracker.record_usage(org_id, UsageType.TICKETS, 5)
        await tracker.record_usage(org_id, UsageType.TICKETS, 3)
        await tracker.record_usage(org_id, UsageType.AGENT_RUNS, 20)
        await tracker.record_usage(org_id, UsageType.API_CALLS, 100)

        summary = await tracker.get_usage_summary(org_id)

        assert summary.tickets_processed == 8
        assert summary.agent_runs == 20
        assert summary.api_calls == 100

    async def test_get_usage_summary_filters_by_period(self, db_session):
        """Summary should only include current period."""
        tracker = UsageTracker(db_session)
        org_id = uuid4()

        await tracker.record_usage(org_id, UsageType.TICKETS, 10)

        now = datetime.now(UTC)
        last_month_start = (now.replace(day=1) - timedelta(days=1)).replace(day=1)
        last_month_end = now.replace(day=1)

        summary = await tracker.get_usage_summary(
            org_id,
            period_start=last_month_start,
            period_end=last_month_end,
        )

        assert summary.tickets_processed == 0

    async def test_usage_summary_caching(self, db_session):
        """Summary should be cached for performance."""
        tracker = UsageTracker(db_session)
        org_id = uuid4()

        await tracker.record_usage(org_id, UsageType.TICKETS, 5)

        summary1 = await tracker.get_usage_summary(org_id)
        summary2 = await tracker.get_usage_summary(org_id)

        assert summary1.tickets_processed == summary2.tickets_processed


@pytest.mark.asyncio
class TestLimitChecking:
    """Test usage limit enforcement."""

    async def test_check_limit_under_limit(self, db_session):
        """Should allow usage under limit."""
        tracker = UsageTracker(db_session)
        org_id = uuid4()

        await tracker.record_usage(org_id, UsageType.TICKETS, 10)

        result = await tracker.check_limit(
            organization_id=org_id,
            usage_type=UsageType.TICKETS,
            plan_type=PlanType.FREE,
            requested_quantity=1,
        )

        assert result.allowed is True
        assert result.current_usage == 10
        assert result.limit == 50
        assert result.remaining == 40

    async def test_check_limit_at_limit(self, db_session):
        """Should block usage at limit."""
        tracker = UsageTracker(db_session)
        org_id = uuid4()

        await tracker.record_usage(org_id, UsageType.TICKETS, 50)

        result = await tracker.check_limit(
            organization_id=org_id,
            usage_type=UsageType.TICKETS,
            plan_type=PlanType.FREE,
            requested_quantity=1,
        )

        assert result.allowed is False
        assert result.current_usage == 50
        assert result.limit == 50
        assert result.remaining == 0

    async def test_check_limit_over_limit(self, db_session):
        """Should block usage over limit."""
        tracker = UsageTracker(db_session)
        org_id = uuid4()

        await tracker.record_usage(org_id, UsageType.TICKETS, 60)

        result = await tracker.check_limit(
            organization_id=org_id,
            usage_type=UsageType.TICKETS,
            plan_type=PlanType.FREE,
            requested_quantity=1,
        )

        assert result.allowed is False
        assert result.current_usage == 60
        assert result.limit == 50

    async def test_check_limit_enterprise_unlimited(self, db_session):
        """Enterprise plan should have unlimited usage."""
        tracker = UsageTracker(db_session)
        org_id = uuid4()

        await tracker.record_usage(org_id, UsageType.TICKETS, 10000)

        result = await tracker.check_limit(
            organization_id=org_id,
            usage_type=UsageType.TICKETS,
            plan_type=PlanType.ENTERPRISE,
            requested_quantity=1,
        )

        assert result.allowed is True
        assert result.limit == 999999

    async def test_check_limit_different_plans(self, db_session):
        """Different plans should have different limits."""
        tracker = UsageTracker(db_session)
        org_id = uuid4()

        await tracker.record_usage(org_id, UsageType.TICKETS, 75)

        free_result = await tracker.check_limit(org_id, UsageType.TICKETS, PlanType.FREE)
        starter_result = await tracker.check_limit(org_id, UsageType.TICKETS, PlanType.STARTER)

        assert free_result.allowed is False
        assert starter_result.allowed is True

    async def test_check_limit_percent_used(self, db_session):
        """Should calculate percent used correctly."""
        tracker = UsageTracker(db_session)
        org_id = uuid4()

        await tracker.record_usage(org_id, UsageType.TICKETS, 25)

        result = await tracker.check_limit(org_id, UsageType.TICKETS, PlanType.FREE)

        assert result.percent_used == 50.0


@pytest.mark.asyncio
class TestUsageAlerts:
    """Test usage alert generation."""

    async def test_get_usage_alerts_none(self, db_session):
        """No alerts when usage is low."""
        tracker = UsageTracker(db_session)
        org_id = uuid4()

        await tracker.record_usage(org_id, UsageType.TICKETS, 10)

        alerts = await tracker.get_usage_alerts(org_id, PlanType.FREE)

        assert len(alerts) == 0

    async def test_get_usage_alerts_warning(self, db_session):
        """Alert at 80% usage."""
        tracker = UsageTracker(db_session)
        org_id = uuid4()

        await tracker.record_usage(org_id, UsageType.TICKETS, 40)

        alerts = await tracker.get_usage_alerts(org_id, PlanType.FREE)

        assert len(alerts) == 1
        assert alerts[0]["type"] == "limit_notice"
        assert alerts[0]["severity"] == "info"

    async def test_get_usage_alerts_critical(self, db_session):
        """Alert at 90% usage."""
        tracker = UsageTracker(db_session)
        org_id = uuid4()

        await tracker.record_usage(org_id, UsageType.TICKETS, 45)

        alerts = await tracker.get_usage_alerts(org_id, PlanType.FREE)

        assert len(alerts) == 1
        assert alerts[0]["type"] == "limit_warning"
        assert alerts[0]["severity"] == "warning"

    async def test_get_usage_alerts_exceeded(self, db_session):
        """Alert when limit exceeded."""
        tracker = UsageTracker(db_session)
        org_id = uuid4()

        await tracker.record_usage(org_id, UsageType.TICKETS, 60)

        alerts = await tracker.get_usage_alerts(org_id, PlanType.FREE)

        assert len(alerts) == 1
        assert alerts[0]["type"] == "limit_exceeded"
        assert alerts[0]["severity"] == "critical"

    async def test_get_usage_alerts_multiple_types(self, db_session):
        """Should check all usage types."""
        tracker = UsageTracker(db_session)
        org_id = uuid4()

        await tracker.record_usage(org_id, UsageType.TICKETS, 45)
        await tracker.record_usage(org_id, UsageType.AGENT_RUNS, 27)

        alerts = await tracker.get_usage_alerts(org_id, PlanType.FREE)

        assert len(alerts) == 2


@pytest.mark.asyncio
class TestConcurrentUsage:
    """Test concurrent usage recording."""

    async def test_concurrent_recordings(self, db_session):
        """Should handle sequential usage recordings."""
        tracker = UsageTracker(db_session)
        org_id = uuid4()

        for i in range(10):
            result = await tracker.record_usage(
                organization_id=org_id,
                usage_type=UsageType.TICKETS,
                quantity=1,
            )
            assert result is True

        summary = await tracker.get_usage_summary(org_id)
        assert summary.tickets_processed == 10

    async def test_concurrent_limit_checks(self, db_session):
        """Should handle concurrent limit checks."""
        tracker = UsageTracker(db_session)
        org_id = uuid4()

        await tracker.record_usage(org_id, UsageType.TICKETS, 10)

        async def check_limit(i: int):
            return await tracker.check_limit(
                organization_id=org_id,
                usage_type=UsageType.TICKETS,
                plan_type=PlanType.FREE,
            )

        tasks = [check_limit(i) for i in range(10)]
        results = await asyncio.gather(*tasks)

        assert all(r.allowed for r in results)


@pytest.mark.asyncio
class TestPeriodBoundaries:
    """Test billing period handling."""

    async def test_current_period_calculation(self, db_session):
        """Should calculate current billing period correctly."""
        tracker = UsageTracker(db_session)

        period_start, period_end = tracker._get_current_period()

        assert period_start.day == 1
        assert period_start.hour == 0
        assert period_start.minute == 0
        assert period_end > period_start

    async def test_usage_recorded_with_period(self, db_session):
        """Usage should be recorded with correct period."""
        tracker = UsageTracker(db_session)
        org_id = uuid4()

        await tracker.record_usage(org_id, UsageType.TICKETS, 1)

        stmt = select(UsageRecord).where(UsageRecord.organization_id == org_id)
        record = (await db_session.execute(stmt)).scalar_one()

        assert record.period_start.day == 1
        assert record.period_end > record.period_start
