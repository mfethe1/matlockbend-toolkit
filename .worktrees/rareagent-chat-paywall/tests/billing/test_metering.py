"""Tests for the metering module."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from jiraflow.billing.metering import (
    MeteringService,
    OverageConfig,
    report_agent_usage,
    report_pr_usage,
    report_ticket_usage,
)
from jiraflow.billing.models import PlanType, UsageType


class TestOverageConfig:
    def test_default_values(self):
        config = OverageConfig()

        assert config.enabled is True
        assert config.max_overage_percent == 200.0
        assert config.grace_period_hours == 24
        assert config.notify_at_percent == [80, 90, 100, 150]

    def test_custom_values(self):
        config = OverageConfig(
            enabled=False,
            max_overage_percent=150.0,
            grace_period_hours=48,
            notify_at_percent=[90, 100],
        )

        assert config.enabled is False
        assert config.max_overage_percent == 150.0


class TestMeteringService:
    @pytest.fixture
    def mock_db(self):
        return AsyncMock()

    @pytest.fixture
    def service(self, mock_db):
        return MeteringService(db=mock_db)

    def test_initialization_without_db(self):
        service = MeteringService()
        assert service.db is None

    def test_initialization_with_db(self, mock_db):
        service = MeteringService(db=mock_db)
        assert service.db is mock_db

    @pytest.mark.asyncio
    async def test_report_usage_requires_db(self):
        service = MeteringService(db=None)
        org_id = uuid4()

        result = await service.report_usage(
            organization_id=org_id,
            usage_type=UsageType.TICKETS,
            quantity=1,
        )

        assert result.success is False
        assert "Database session required" in result.error

    @pytest.mark.asyncio
    async def test_report_usage_org_not_found(self, mock_db):
        service = MeteringService(db=mock_db)
        org_id = uuid4()

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute = AsyncMock(return_value=mock_result)

        result = await service.report_usage(
            organization_id=org_id,
            usage_type=UsageType.TICKETS,
            quantity=1,
        )

        assert result.success is False
        assert "not found" in result.error

    @pytest.mark.asyncio
    async def test_report_usage_no_subscription(self, mock_db):
        from jiraflow.core.models import OrganizationModel

        service = MeteringService(db=mock_db)
        org_id = uuid4()

        mock_org = MagicMock(spec=OrganizationModel)
        mock_org.id = org_id
        mock_org.stripe_subscription_id = None

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_org
        mock_db.execute = AsyncMock(return_value=mock_result)

        result = await service.report_usage(
            organization_id=org_id,
            usage_type=UsageType.TICKETS,
            quantity=1,
        )

        assert result.success is True
        assert result.quantity == 1

    @pytest.mark.asyncio
    async def test_calculate_overage_within_limit(self, mock_db):
        service = MeteringService(db=mock_db)
        org_id = uuid4()

        overage = await service.calculate_overage(
            organization_id=org_id,
            usage_type=UsageType.TICKETS,
            current_usage=50,
            plan_type=PlanType.STARTER,
        )

        assert overage["has_overage"] is False
        assert overage["overage_quantity"] == 0
        assert overage["overage_cost_cents"] == 0

    @pytest.mark.asyncio
    async def test_calculate_overage_above_limit(self, mock_db):
        service = MeteringService(db=mock_db)
        org_id = uuid4()

        overage = await service.calculate_overage(
            organization_id=org_id,
            usage_type=UsageType.TICKETS,
            current_usage=150,
            plan_type=PlanType.STARTER,
        )

        assert overage["has_overage"] is True
        assert overage["overage_quantity"] == 50
        assert overage["overage_cost_cents"] == 2500
        assert overage["limit"] == 100

    @pytest.mark.asyncio
    async def test_calculate_overage_enterprise_unlimited(self, mock_db):
        service = MeteringService(db=mock_db)
        org_id = uuid4()

        overage = await service.calculate_overage(
            organization_id=org_id,
            usage_type=UsageType.TICKETS,
            current_usage=1000000,
            plan_type=PlanType.ENTERPRISE,
        )

        assert overage["has_overage"] is False
        assert overage["limit"] == -1

    @pytest.mark.asyncio
    async def test_get_billing_estimate(self, mock_db):
        service = MeteringService(db=mock_db)
        org_id = uuid4()

        estimate = await service.get_billing_estimate(
            organization_id=org_id,
            plan_type=PlanType.STARTER,
            usage_summary={
                "tickets": 150,
                "agent_runs": 50,
                "api_calls": 5000,
            },
        )

        assert estimate["base_plan"] == "Starter"
        assert estimate["base_cost_cents"] == 9900
        assert "overages" in estimate
        assert "estimated_total_cents" in estimate


class TestConvenienceFunctions:
    @pytest.mark.asyncio
    async def test_report_ticket_usage(self):
        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute = AsyncMock(return_value=mock_result)

        org_id = uuid4()
        result = await report_ticket_usage(mock_db, org_id, quantity=5)

        assert result.quantity == 5
        assert result.success is False

    @pytest.mark.asyncio
    async def test_report_agent_usage(self):
        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute = AsyncMock(return_value=mock_result)

        org_id = uuid4()
        result = await report_agent_usage(mock_db, org_id, minutes=30)

        assert result.quantity == 30

    @pytest.mark.asyncio
    async def test_report_pr_usage(self):
        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute = AsyncMock(return_value=mock_result)

        org_id = uuid4()
        result = await report_pr_usage(mock_db, org_id, quantity=2)

        assert result.quantity == 2
