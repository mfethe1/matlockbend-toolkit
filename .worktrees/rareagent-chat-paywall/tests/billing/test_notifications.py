"""Tests for the billing notifications module."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import httpx
import pytest

from jiraflow.billing.models import PlanType, UsageType
from jiraflow.billing.notifications import (
    BillingNotification,
    BillingNotificationService,
    get_billing_notification_service,
)


class TestBillingNotification:
    def test_default_values(self):
        org_id = uuid4()
        notification = BillingNotification(
            organization_id=org_id,
            organization_name="Test Org",
            event_type="test_event",
            title="Test Title",
            message="Test message",
        )

        assert notification.organization_id == org_id
        assert notification.organization_name == "Test Org"
        assert notification.event_type == "test_event"
        assert notification.title == "Test Title"
        assert notification.message == "Test message"
        assert notification.severity == "info"
        assert notification.data == {}
        assert notification.timestamp is not None

    def test_custom_severity_and_data(self):
        org_id = uuid4()
        notification = BillingNotification(
            organization_id=org_id,
            organization_name="Test Org",
            event_type="test_event",
            title="Test Title",
            message="Test message",
            severity="critical",
            data={"key": "value"},
        )

        assert notification.severity == "critical"
        assert notification.data == {"key": "value"}


class TestBillingNotificationService:
    @pytest.fixture
    def service(self):
        return BillingNotificationService(slack_webhook_url="https://hooks.slack.com/test")

    @pytest.fixture
    def service_no_webhook(self):
        return BillingNotificationService(slack_webhook_url=None)

    @pytest.fixture
    def mock_client(self):
        """Create a mock httpx client."""
        mock = AsyncMock(spec=httpx.AsyncClient)
        mock_response = MagicMock()
        mock_response.raise_for_status = MagicMock()
        mock.post = AsyncMock(return_value=mock_response)
        return mock

    @pytest.mark.asyncio
    async def test_initialization_with_webhook(self, service):
        assert service.slack_webhook_url == "https://hooks.slack.com/test"
        assert service._client is None

    @pytest.mark.asyncio
    async def test_client_lazy_initialization(self, service):
        client = service.client
        assert client is not None
        assert isinstance(client, httpx.AsyncClient)
        await service.close()

    @pytest.mark.asyncio
    async def test_close_client(self, service):
        _ = service.client  # Initialize client
        await service.close()
        assert service._client is None

    @pytest.mark.asyncio
    async def test_close_without_client(self, service):
        await service.close()  # Should not raise
        assert service._client is None

    @pytest.mark.asyncio
    async def test_notify_usage_warning_no_webhook(self, service_no_webhook):
        org_id = uuid4()
        result = await service_no_webhook.notify_usage_warning(
            organization_id=org_id,
            organization_name="Test Org",
            usage_type=UsageType.TICKETS,
            current_usage=80,
            limit=100,
            percent_used=80.0,
        )

        assert result is False

    @pytest.mark.asyncio
    async def test_notify_usage_warning_info_severity(self, service, mock_client):
        org_id = uuid4()
        service._client = mock_client

        result = await service.notify_usage_warning(
            organization_id=org_id,
            organization_name="Test Org",
            usage_type=UsageType.TICKETS,
            current_usage=80,
            limit=100,
            percent_used=80.0,
        )

        assert result is True
        mock_client.post.assert_called_once()
        call_args = mock_client.post.call_args
        payload = call_args.kwargs["json"]
        assert payload["attachments"][0]["color"] == "#36a64f"  # Green for info

    @pytest.mark.asyncio
    async def test_notify_usage_warning_warning_severity(self, service, mock_client):
        org_id = uuid4()
        service._client = mock_client

        result = await service.notify_usage_warning(
            organization_id=org_id,
            organization_name="Test Org",
            usage_type=UsageType.TICKETS,
            current_usage=95,
            limit=100,
            percent_used=95.0,
        )

        assert result is True
        call_args = mock_client.post.call_args
        payload = call_args.kwargs["json"]
        assert payload["attachments"][0]["color"] == "#ff9800"  # Orange for warning

    @pytest.mark.asyncio
    async def test_notify_usage_warning_critical_severity(self, service, mock_client):
        org_id = uuid4()
        service._client = mock_client

        result = await service.notify_usage_warning(
            organization_id=org_id,
            organization_name="Test Org",
            usage_type=UsageType.TICKETS,
            current_usage=100,
            limit=100,
            percent_used=100.0,
        )

        assert result is True
        call_args = mock_client.post.call_args
        payload = call_args.kwargs["json"]
        assert payload["attachments"][0]["color"] == "#dc3545"  # Red for critical

    @pytest.mark.asyncio
    async def test_notify_limit_exceeded(self, service, mock_client):
        org_id = uuid4()
        service._client = mock_client

        result = await service.notify_limit_exceeded(
            organization_id=org_id,
            organization_name="Test Org",
            usage_type=UsageType.TICKETS,
            current_usage=150,
            limit=100,
        )

        assert result is True
        call_args = mock_client.post.call_args
        payload = call_args.kwargs["json"]
        assert payload["attachments"][0]["color"] == "#dc3545"  # Red for critical

    @pytest.mark.asyncio
    async def test_notify_payment_failed(self, service, mock_client):
        org_id = uuid4()
        service._client = mock_client

        result = await service.notify_payment_failed(
            organization_id=org_id,
            organization_name="Test Org",
            invoice_id="inv_123",
            amount_due=9900,
            attempt_count=2,
        )

        assert result is True
        call_args = mock_client.post.call_args
        payload = call_args.kwargs["json"]
        blocks = payload["attachments"][0]["blocks"]
        # Find the message section
        message_block = [b for b in blocks if b.get("type") == "section" and "text" in b][0]
        assert "$99.00" in message_block["text"]["text"]
        assert "#2" in message_block["text"]["text"]

    @pytest.mark.asyncio
    async def test_notify_subscription_created(self, service, mock_client):
        org_id = uuid4()
        service._client = mock_client

        result = await service.notify_subscription_created(
            organization_id=org_id,
            organization_name="Test Org",
            plan_type=PlanType.TEAM,
        )

        assert result is True
        call_args = mock_client.post.call_args
        payload = call_args.kwargs["json"]
        blocks = payload["attachments"][0]["blocks"]
        header = [b for b in blocks if b.get("type") == "header"][0]
        assert header["text"]["text"] == "New Subscription"

    @pytest.mark.asyncio
    async def test_notify_subscription_cancelled_at_period_end(self, service, mock_client):
        org_id = uuid4()
        service._client = mock_client

        result = await service.notify_subscription_cancelled(
            organization_id=org_id,
            organization_name="Test Org",
            plan_type=PlanType.STARTER,
            cancel_at_period_end=True,
        )

        assert result is True
        call_args = mock_client.post.call_args
        payload = call_args.kwargs["json"]
        blocks = payload["attachments"][0]["blocks"]
        message_block = [b for b in blocks if b.get("type") == "section" and "text" in b][0]
        assert "period end" in message_block["text"]["text"]

    @pytest.mark.asyncio
    async def test_notify_subscription_cancelled_immediately(self, service, mock_client):
        org_id = uuid4()
        service._client = mock_client

        result = await service.notify_subscription_cancelled(
            organization_id=org_id,
            organization_name="Test Org",
            plan_type=PlanType.STARTER,
            cancel_at_period_end=False,
        )

        assert result is True
        call_args = mock_client.post.call_args
        payload = call_args.kwargs["json"]
        blocks = payload["attachments"][0]["blocks"]
        message_block = [b for b in blocks if b.get("type") == "section" and "text" in b][0]
        assert "immediately" in message_block["text"]["text"]

    @pytest.mark.asyncio
    async def test_notify_trial_expiring_warning_severity(self, service, mock_client):
        org_id = uuid4()
        service._client = mock_client

        result = await service.notify_trial_expiring(
            organization_id=org_id,
            organization_name="Test Org",
            days_remaining=2,
        )

        assert result is True
        call_args = mock_client.post.call_args
        payload = call_args.kwargs["json"]
        assert payload["attachments"][0]["color"] == "#ff9800"  # Orange for warning

    @pytest.mark.asyncio
    async def test_notify_trial_expiring_info_severity(self, service, mock_client):
        org_id = uuid4()
        service._client = mock_client

        result = await service.notify_trial_expiring(
            organization_id=org_id,
            organization_name="Test Org",
            days_remaining=7,
        )

        assert result is True
        call_args = mock_client.post.call_args
        payload = call_args.kwargs["json"]
        assert payload["attachments"][0]["color"] == "#36a64f"  # Green for info

    @pytest.mark.asyncio
    async def test_notify_invoice_paid(self, service, mock_client):
        org_id = uuid4()
        service._client = mock_client

        result = await service.notify_invoice_paid(
            organization_id=org_id,
            organization_name="Test Org",
            invoice_id="inv_456",
            amount_paid=29900,
        )

        assert result is True
        call_args = mock_client.post.call_args
        payload = call_args.kwargs["json"]
        blocks = payload["attachments"][0]["blocks"]
        message_block = [b for b in blocks if b.get("type") == "section" and "text" in b][0]
        assert "$299.00" in message_block["text"]["text"]

    @pytest.mark.asyncio
    async def test_slack_http_error(self, service):
        org_id = uuid4()
        mock_client = AsyncMock(spec=httpx.AsyncClient)
        mock_client.post = AsyncMock(side_effect=httpx.HTTPError("Connection failed"))
        service._client = mock_client

        result = await service.notify_invoice_paid(
            organization_id=org_id,
            organization_name="Test Org",
            invoice_id="inv_456",
            amount_paid=29900,
        )

        assert result is False

    @pytest.mark.asyncio
    async def test_slack_message_structure(self, service, mock_client):
        org_id = uuid4()
        service._client = mock_client

        await service.notify_usage_warning(
            organization_id=org_id,
            organization_name="Test Org",
            usage_type=UsageType.TICKETS,
            current_usage=80,
            limit=100,
            percent_used=80.0,
        )

        call_args = mock_client.post.call_args
        payload = call_args.kwargs["json"]

        # Verify Slack message structure
        assert "attachments" in payload
        assert len(payload["attachments"]) == 1
        attachment = payload["attachments"][0]
        assert "color" in attachment
        assert "blocks" in attachment

        blocks = attachment["blocks"]
        block_types = [b["type"] for b in blocks]
        assert "header" in block_types
        assert "section" in block_types
        assert "context" in block_types


class TestGetBillingNotificationService:
    def test_singleton_pattern(self):
        # Reset the global instance for testing
        import jiraflow.billing.notifications as notifications_module

        notifications_module._notification_service = None

        service1 = get_billing_notification_service()
        service2 = get_billing_notification_service()

        assert service1 is service2

    def test_returns_billing_notification_service(self):
        import jiraflow.billing.notifications as notifications_module

        notifications_module._notification_service = None

        service = get_billing_notification_service()
        assert isinstance(service, BillingNotificationService)
