"""Tests for webhook endpoints."""

import json
from datetime import UTC
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError


class TestJiraWebhook:
    """Tests for Jira webhook endpoint."""

    def test_jira_webhook_valid_signature(self, client: TestClient):
        """Jira webhook with valid signature should succeed."""
        payload = {
            "webhookEvent": "jira:issue_created",
            "issue": {
                "key": "TEST-123",
                "fields": {
                    "summary": "Test Issue",
                    "issuetype": {"name": "Bug"},
                },
            },
        }

        with patch("jiraflow.api.routes.webhooks.JiraWebhookHandler") as mock_handler:
            mock_instance = MagicMock()
            mock_instance.verify_signature.return_value = True
            mock_instance.parse_event.return_value = {
                "event_type": "issue_created",
                "issue": {"key": "TEST-123"},
            }
            mock_instance.should_process.return_value = True
            mock_handler.return_value = mock_instance

            response = client.post(
                "/api/v1/webhooks/jira?organization_id=12345678-1234-5678-1234-567812345678",
                json=payload,
                headers={"X-Hub-Signature-256": "sha256=valid"},
            )

            assert response.status_code == 200
            data = response.json()
            assert data["status"] in ["queued", "skipped"]

    def test_jira_webhook_invalid_signature(self, client: TestClient):
        """Jira webhook with invalid signature should fail."""
        payload = {"webhookEvent": "jira:issue_created"}

        with patch("jiraflow.api.routes.webhooks.JiraWebhookHandler") as mock_handler:
            mock_instance = MagicMock()
            mock_instance.verify_signature.return_value = False
            mock_handler.return_value = mock_instance

            response = client.post(
                "/api/v1/webhooks/jira",
                json=payload,
                headers={"X-Hub-Signature-256": "sha256=invalid"},
            )

            assert response.status_code == 401


class TestGitHubWebhook:
    """Tests for GitHub webhook endpoint."""

    def test_github_webhook_installation_created(self, client: TestClient):
        """GitHub installation webhook should succeed."""
        payload = {
            "action": "created",
            "installation": {
                "id": 12345,
                "account": {"login": "test-org"},
            },
        }

        with (
            patch("jiraflow.api.routes.webhooks.GitHubWebhookHandler") as mock_handler,
            patch("jiraflow.core.cache.cache") as mock_cache,
        ):
            mock_instance = MagicMock()
            mock_instance.verify_signature.return_value = True
            mock_instance.parse_event.return_value = {
                "event_type": "installation",
                "action": "created",
            }
            mock_handler.return_value = mock_instance

            # Mock cache to avoid duplicate detection
            mock_cache.get = AsyncMock(return_value=None)
            mock_cache.set = AsyncMock()

            response = client.post(
                "/api/v1/webhooks/github",
                json=payload,
                headers={
                    "X-GitHub-Event": "installation",
                    "X-Hub-Signature-256": "sha256=valid",
                    "X-GitHub-Delivery": "delivery-123",
                },
            )

            assert response.status_code == 200
            assert response.json()["status"] == "processed"

    def test_github_webhook_pull_request_merged(self, client: TestClient):
        """GitHub PR merged webhook should succeed."""
        payload = {
            "action": "closed",
            "pull_request": {
                "number": 42,
                "merged": True,
            },
            "repository": {"full_name": "org/repo"},
        }

        with patch("jiraflow.api.routes.webhooks.GitHubWebhookHandler") as mock_handler:
            mock_instance = MagicMock()
            mock_instance.verify_signature.return_value = True
            mock_instance.parse_event.return_value = {
                "event_type": "pull_request",
                "action": "closed",
            }
            mock_handler.return_value = mock_instance

            response = client.post(
                "/api/v1/webhooks/github",
                json=payload,
                headers={
                    "X-GitHub-Event": "pull_request",
                    "X-Hub-Signature-256": "sha256=valid",
                },
            )

            assert response.status_code == 200

    def test_github_webhook_invalid_signature(self, client: TestClient):
        """GitHub webhook with invalid signature should fail."""
        payload = {"action": "created"}

        with patch("jiraflow.api.routes.webhooks.GitHubWebhookHandler") as mock_handler:
            mock_instance = MagicMock()
            mock_instance.verify_signature.return_value = False
            mock_handler.return_value = mock_instance

            response = client.post(
                "/api/v1/webhooks/github",
                json=payload,
                headers={
                    "X-GitHub-Event": "push",
                    "X-Hub-Signature-256": "sha256=invalid",
                },
            )

            assert response.status_code == 401


class TestStripeWebhook:
    """Tests for Stripe webhook endpoint."""

    def test_stripe_webhook_subscription_created(self, client: TestClient):
        """Stripe subscription created webhook should succeed."""
        from uuid import uuid4

        org_id = str(uuid4())
        payload = {
            "type": "customer.subscription.created",
            "data": {
                "object": {
                    "id": "sub_123",
                    "customer": "cus_123",
                    "status": "active",
                },
            },
        }

        with (
            patch("jiraflow.api.routes.webhooks.BillingService") as mock_service,
            patch("jiraflow.core.database.db") as mock_db,
            patch("jiraflow.billing.webhooks.handle_subscription_created") as mock_handler,
        ):
            mock_instance = AsyncMock()
            mock_instance.handle_webhook.return_value = {
                "event_type": "customer.subscription.created",
                "event_id": "evt_123",
                "subscription_id": "sub_123",
                "organization_id": org_id,
                "status": "active",
                "customer_id": "cus_123",
            }
            mock_service.return_value = mock_instance

            mock_session = AsyncMock()
            # idempotency check: event not yet processed
            mock_result = MagicMock()
            mock_result.scalar_one_or_none.return_value = None
            mock_session.execute = AsyncMock(return_value=mock_result)
            mock_db.session.return_value.__aenter__.return_value = mock_session

            response = client.post(
                "/api/v1/webhooks/stripe",
                content=json.dumps(payload),
                headers={
                    "Stripe-Signature": "t=1234,v1=signature",
                    "Content-Type": "application/json",
                },
            )

            assert response.status_code == 200
            assert response.json()["status"] == "processed"
            assert mock_handler.called

    def test_stripe_webhook_payload_too_large(self, client: TestClient):
        """Stripe webhook should reject overly large payloads (DoS protection)."""
        large_body = b"a" * (1_048_576 + 1)

        response = client.post(
            "/api/v1/webhooks/stripe",
            content=large_body,
            headers={
                "Stripe-Signature": "t=1234,v1=signature",
                "Content-Type": "application/json",
            },
        )

        assert response.status_code == 413

    def test_stripe_webhook_duplicate_event_id(self, client: TestClient):
        """Stripe webhook with an already-seen event_id should short-circuit."""
        payload = {
            "type": "customer.subscription.created",
            "data": {"object": {"id": "sub_123", "customer": "cus_123", "status": "active"}},
        }

        with (
            patch("jiraflow.api.routes.webhooks.BillingService") as mock_service,
            patch("jiraflow.core.database.db") as mock_db,
            patch("jiraflow.billing.webhooks.handle_subscription_created") as mock_handler,
        ):
            mock_instance = AsyncMock()
            mock_instance.handle_webhook.return_value = {
                "event_type": "customer.subscription.created",
                "event_id": "evt_dup",
                "subscription_id": "sub_123",
                "organization_id": "12345678-1234-5678-1234-567812345678",
                "status": "active",
                "customer_id": "cus_123",
            }
            mock_service.return_value = mock_instance

            mock_session = AsyncMock()
            mock_result = MagicMock()
            mock_result.scalar_one_or_none.return_value = object()
            mock_session.execute = AsyncMock(return_value=mock_result)
            mock_db.session.return_value.__aenter__.return_value = mock_session

            response = client.post(
                "/api/v1/webhooks/stripe",
                content=json.dumps(payload),
                headers={
                    "Stripe-Signature": "t=1234,v1=signature",
                    "Content-Type": "application/json",
                },
            )

            assert response.status_code == 200
            assert response.json()["status"] == "duplicate"
            assert not mock_handler.called

    def test_stripe_webhook_duplicate_event_id_race_rolls_back(
        self, client: TestClient
    ):
        """If the idempotency insert hits a unique-constraint race, we should rollback and return duplicate."""
        payload = {
            "type": "customer.subscription.created",
            "data": {"object": {"id": "sub_123", "customer": "cus_123", "status": "active"}},
        }

        with (
            patch("jiraflow.api.routes.webhooks.BillingService") as mock_service,
            patch("jiraflow.core.database.db") as mock_db,
            patch("jiraflow.billing.webhooks.handle_subscription_created") as mock_handler,
        ):
            mock_instance = AsyncMock()
            mock_instance.handle_webhook.return_value = {
                "event_type": "customer.subscription.created",
                "event_id": "evt_race",
                "subscription_id": "sub_123",
                "organization_id": "12345678-1234-5678-1234-567812345678",
                "status": "active",
                "customer_id": "cus_123",
            }
            mock_service.return_value = mock_instance

            mock_session = AsyncMock()
            # idempotency check: event not yet processed
            mock_result = MagicMock()
            mock_result.scalar_one_or_none.return_value = None
            mock_session.execute = AsyncMock(return_value=mock_result)

            # flush fails with a unique constraint (another worker inserted first)
            mock_session.flush = AsyncMock(
                side_effect=IntegrityError("stmt", "params", Exception("unique_violation"))
            )
            mock_session.rollback = AsyncMock()

            mock_db.session.return_value.__aenter__.return_value = mock_session

            response = client.post(
                "/api/v1/webhooks/stripe",
                content=json.dumps(payload),
                headers={
                    "Stripe-Signature": "t=1234,v1=signature",
                    "Content-Type": "application/json",
                },
            )

            assert response.status_code == 200
            assert response.json()["status"] == "duplicate"
            assert mock_session.rollback.await_count == 1
            assert not mock_handler.called

    def test_stripe_webhook_invoice_paid(self, client: TestClient):
        """Stripe invoice paid webhook should succeed."""
        payload = {
            "type": "invoice.paid",
            "data": {
                "object": {
                    "id": "in_123",
                    "subscription": "sub_123",
                    "amount_paid": 9900,
                },
            },
        }

        with patch("jiraflow.api.routes.webhooks.BillingService") as mock_service:
            mock_instance = AsyncMock()
            mock_instance.handle_webhook.return_value = {
                "event_type": "invoice.paid",
                "event_id": "evt_123",
            }
            mock_service.return_value = mock_instance

            response = client.post(
                "/api/v1/webhooks/stripe",
                content=json.dumps(payload),
                headers={
                    "Stripe-Signature": "t=1234,v1=signature",
                    "Content-Type": "application/json",
                },
            )

            assert response.status_code == 200

    def test_stripe_webhook_invalid_signature(self, client: TestClient):
        """Stripe webhook with invalid signature should fail."""
        payload = {"type": "test"}

        with patch("jiraflow.api.routes.webhooks.BillingService") as mock_service:
            mock_instance = AsyncMock()
            mock_instance.handle_webhook.side_effect = ValueError("Invalid signature")
            mock_service.return_value = mock_instance

            response = client.post(
                "/api/v1/webhooks/stripe",
                content=json.dumps(payload),
                headers={
                    "Stripe-Signature": "invalid",
                    "Content-Type": "application/json",
                },
            )

            assert response.status_code == 400


class TestSlackWebhook:
    """Tests for Slack webhook endpoint."""

    def test_slack_url_verification(self, client: TestClient):
        """Slack URL verification challenge should be echoed."""
        payload = {
            "type": "url_verification",
            "challenge": "test-challenge-token",
        }

        response = client.post(
            "/api/v1/webhooks/slack",
            json=payload,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["challenge"] == "test-challenge-token"

    def test_slack_event_callback(self, client: TestClient):
        """Slack event callback should be processed."""
        payload = {
            "type": "event_callback",
            "event": {
                "type": "message",
                "text": "Hello",
                "user": "U123",
            },
        }

        response = client.post(
            "/api/v1/webhooks/slack",
            json=payload,
        )

        assert response.status_code == 200
        assert response.json()["status"] == "processed"


class TestJiraWebhookIssueUpdated:
    """Tests for Jira issue:updated webhook event."""

    def test_jira_webhook_issue_updated_updates_existing_ticket(
        self, app: FastAPI, client: TestClient
    ):
        """Test that issue:updated event updates existing ticket fields - mock DB version."""
        from datetime import datetime, timedelta
        from uuid import uuid4

        from sqlalchemy.ext.asyncio import AsyncSession

        from jiraflow.core.database import get_session
        from jiraflow.core.models import JiraIntegrationModel, TicketModel

        org_id = uuid4()
        ticket_id = uuid4()

        # Create mock ticket that will be returned
        mock_ticket = TicketModel(
            id=ticket_id,
            organization_id=org_id,
            jira_key="TEST-123",
            jira_id="10001",
            project_key="TEST",
            summary="Original Summary",
            description="Original Description",
            issue_type="Bug",
            status="Open",
            priority="Medium",
        )

        mock_integration = JiraIntegrationModel(
            id=uuid4(),
            organization_id=org_id,
            cloud_id="test-cloud-id",
            access_token="test-token",
            refresh_token="test-refresh",
            token_expires_at=datetime.now(UTC) + timedelta(hours=1),
            is_active=True,
        )

        payload = {
            "webhookEvent": "jira:issue_updated",
            "issue": {
                "id": "10001",
                "key": "TEST-123",
                "fields": {
                    "summary": "Updated Summary",
                    "description": "Updated Description",
                    "status": {"name": "In Progress"},
                    "priority": {"name": "High"},
                    "issuetype": {"name": "Bug"},
                    "project": {"key": "TEST"},
                    "created": "2024-01-01T00:00:00Z",
                    "updated": "2024-01-01T02:00:00Z",
                },
            },
        }

        # Setup database session mock
        mock_session = AsyncMock(spec=AsyncSession)

        # Mock database queries
        # First query - find integration
        integration_result = MagicMock()
        integration_result.scalar_one_or_none.return_value = mock_integration

        # Second query - find ticket
        ticket_result = MagicMock()
        ticket_result.scalar_one_or_none.return_value = mock_ticket

        # Configure execute to return appropriate results
        mock_session.execute.side_effect = [integration_result, ticket_result]

        # Override FastAPI dependency
        async def override_get_session():
            return mock_session

        app.dependency_overrides[get_session] = override_get_session

        try:
            # Mock webhook handler
            with patch("jiraflow.api.routes.webhooks.JiraWebhookHandler") as mock_handler:
                # Setup handler mock
                mock_instance = MagicMock()
                mock_instance.verify_signature.return_value = True
                mock_instance.parse_event.return_value = {
                    "event_type": "jira:issue_updated",
                    "issue": payload["issue"],
                }
                mock_instance.should_process.return_value = True
                mock_handler.return_value = mock_instance

                # ACT - Send webhook
                response = client.post(
                    f"/api/v1/webhooks/jira?organization_id={str(org_id)}",
                    json=payload,
                    headers={"X-Hub-Signature-256": "sha256=valid"},
                )

            # ASSERT - Expect "success" status from issue:updated handler
            assert response.status_code == 200
            data = response.json()
            print(f"Response data: {data}")  # Debug output
            assert data["status"] == "success", (
                f"Expected 'success' but got '{data['status']}'. Reason: {data.get('reason', 'N/A')}"
            )
            assert "ticket_id" in data
            assert data["ticket_id"] == str(ticket_id)

            # Verify ticket fields were updated
            assert mock_ticket.summary == "Updated Summary"
            assert mock_ticket.description == "Updated Description"
            assert mock_ticket.status == "In Progress"
            assert mock_ticket.priority == "High"

            # Verify commit was called
            mock_session.commit.assert_awaited_once()
            mock_session.refresh.assert_awaited_once_with(mock_ticket)
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()


class TestGitHubIssueWebhook:
    """Tests for GitHub issue webhook events."""

    def test_github_issue_opened_creates_ticket(self, app: FastAPI, client: TestClient):
        """Test that issue.opened event creates a TicketModel with GitHub source."""
        from uuid import uuid4

        from sqlalchemy.ext.asyncio import AsyncSession

        from jiraflow.core.database import get_session
        from jiraflow.core.models import GitHubIntegrationModel, TicketModel

        org_id = uuid4()
        installation_id = 12345

        # Create mock GitHub integration
        mock_integration = GitHubIntegrationModel(
            id=uuid4(),
            organization_id=org_id,
            installation_id=installation_id,
            account_login="test-org",
            is_active=True,
        )

        payload = {
            "action": "opened",
            "issue": {
                "number": 123,
                "title": "Test Issue",
                "body": "Test description",
                "state": "open",
            },
            "repository": {
                "name": "test-repo",
                "full_name": "org/test-repo",
            },
            "installation": {
                "id": installation_id,
            },
        }

        # Setup database session mock
        mock_session = AsyncMock(spec=AsyncSession)

        # Mock database queries
        # First query - find GitHub integration by installation_id
        integration_result = MagicMock()
        integration_result.scalar_one_or_none.return_value = mock_integration

        # Second query - check for duplicate ticket
        duplicate_result = MagicMock()
        duplicate_result.scalar_one_or_none.return_value = None

        # Configure execute to return appropriate results
        mock_session.execute.side_effect = [integration_result, duplicate_result]

        # Track the ticket that gets added
        added_ticket = None

        def capture_add(obj):
            nonlocal added_ticket
            if isinstance(obj, TicketModel):
                added_ticket = obj
                # Simulate database assigning an ID
                obj.id = uuid4()

        mock_session.add.side_effect = capture_add

        # Override FastAPI dependency
        async def override_get_session():
            return mock_session

        app.dependency_overrides[get_session] = override_get_session

        try:
            # Mock webhook handler, cache, and queue
            with (
                patch("jiraflow.api.routes.webhooks.GitHubWebhookHandler") as mock_handler,
                patch("jiraflow.worker.queue.get_pool") as mock_pool,
                patch("jiraflow.core.cache.cache") as mock_cache,
            ):
                # Setup handler mock
                mock_instance = MagicMock()
                mock_instance.verify_signature.return_value = True
                mock_handler.return_value = mock_instance

                # Setup cache mock (no duplicates)
                mock_cache.get = AsyncMock(return_value=None)
                mock_cache.set = AsyncMock()

                # Setup queue mock
                mock_pool_instance = AsyncMock()
                mock_pool.return_value = mock_pool_instance

                # ACT - Send webhook
                response = client.post(
                    "/api/v1/webhooks/github",
                    json=payload,
                    headers={
                        "X-GitHub-Event": "issues",
                        "X-Hub-Signature-256": "sha256=valid",
                        "X-GitHub-Delivery": "delivery-123",
                    },
                )

            # ASSERT - Expect "success" status
            assert response.status_code == 200
            data = response.json()
            print(f"Response data: {data}")  # Debug output
            assert data["status"] == "success", (
                f"Expected 'success' but got '{data['status']}'. Reason: {data.get('reason', 'N/A')}"
            )
            assert "ticket_id" in data

            # Verify ticket was created with correct fields
            assert added_ticket is not None, "No ticket was added to session"
            assert added_ticket.source_type == "github"
            assert added_ticket.jira_key == "test-repo#123"
            assert added_ticket.github_issue_number == 123
            assert added_ticket.github_repo == "org/test-repo"
            assert added_ticket.summary == "Test Issue"
            assert added_ticket.description == "Test description"
            assert added_ticket.issue_type == "Issue"
            assert added_ticket.status == "open"
            assert added_ticket.project_key == "org/test-repo"
            assert added_ticket.organization_id == org_id

            # Verify database operations
            mock_session.add.assert_called_once()
            mock_session.commit.assert_awaited_once()
            mock_session.refresh.assert_awaited_once()

            # Verify triage was queued
            mock_pool_instance.enqueue_job.assert_awaited_once_with(
                "process_ticket_created", ticket_id=str(added_ticket.id)
            )
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_github_issue_edited_updates_ticket(self, app: FastAPI, client: TestClient):
        """Test that editing a GitHub issue updates the ticket and triggers re-triage."""
        from uuid import uuid4

        from sqlalchemy.ext.asyncio import AsyncSession

        from jiraflow.core.database import get_session
        from jiraflow.core.models import GitHubIntegrationModel, TicketModel

        org_id = uuid4()
        ticket_id = uuid4()
        installation_id = 12345

        # Create mock GitHub integration
        mock_integration = GitHubIntegrationModel(
            id=uuid4(),
            organization_id=org_id,
            installation_id=installation_id,
            account_login="test-org",
            is_active=True,
        )

        # Create existing ticket
        mock_ticket = TicketModel(
            id=ticket_id,
            organization_id=org_id,
            source_type="github",
            jira_key="test-repo#123",
            project_key="org/test-repo",
            summary="Original Title",
            description="Original description",
            issue_type="Issue",
            status="open",
            github_issue_number=123,
            github_repo="org/test-repo",
        )

        payload = {
            "action": "edited",
            "issue": {
                "number": 123,
                "title": "Updated Title",
                "body": "Updated description",
                "state": "open",
            },
            "repository": {
                "name": "test-repo",
                "full_name": "org/test-repo",
            },
            "installation": {
                "id": installation_id,
            },
        }

        # Setup database session mock
        mock_session = AsyncMock(spec=AsyncSession)

        # Mock database queries
        # First query - find GitHub integration by installation_id
        integration_result = MagicMock()
        integration_result.scalar_one_or_none.return_value = mock_integration

        # Second query - find existing ticket
        ticket_result = MagicMock()
        ticket_result.scalar_one_or_none.return_value = mock_ticket

        # Configure execute to return appropriate results
        mock_session.execute.side_effect = [integration_result, ticket_result]

        # Override FastAPI dependency
        async def override_get_session():
            return mock_session

        app.dependency_overrides[get_session] = override_get_session

        try:
            # Mock webhook handler, cache, and queue
            with (
                patch("jiraflow.api.routes.webhooks.GitHubWebhookHandler") as mock_handler,
                patch("jiraflow.worker.queue.get_pool") as mock_pool,
                patch("jiraflow.core.cache.cache") as mock_cache,
            ):
                # Setup handler mock
                mock_instance = MagicMock()
                mock_instance.verify_signature.return_value = True
                mock_handler.return_value = mock_instance

                # Setup cache mock (no duplicates)
                mock_cache.get = AsyncMock(return_value=None)
                mock_cache.set = AsyncMock()

                # Setup queue mock
                mock_pool_instance = AsyncMock()
                mock_pool.return_value = mock_pool_instance

                # ACT - Send webhook
                response = client.post(
                    "/api/v1/webhooks/github",
                    json=payload,
                    headers={
                        "X-GitHub-Event": "issues",
                        "X-Hub-Signature-256": "sha256=valid",
                        "X-GitHub-Delivery": "delivery-123",
                    },
                )

            # ASSERT - Expect "success" status with retriaged flag
            assert response.status_code == 200
            data = response.json()
            print(f"Response data: {data}")  # Debug output
            assert data["status"] == "success", (
                f"Expected 'success' but got '{data['status']}'. Reason: {data.get('reason', 'N/A')}"
            )
            assert "ticket_id" in data
            assert data["ticket_id"] == str(ticket_id)
            assert data.get("retriaged") == "true", "Expected retriaged flag to be 'true'"

            # Verify ticket fields were updated
            assert mock_ticket.summary == "Updated Title"
            assert mock_ticket.description == "Updated description"
            assert mock_ticket.status == "open"

            # Verify database operations
            mock_session.commit.assert_awaited_once()
            mock_session.refresh.assert_awaited_once_with(mock_ticket)

            # Verify re-triage was queued
            mock_pool_instance.enqueue_job.assert_awaited_once_with(
                "process_ticket_created", ticket_id=str(ticket_id)
            )
        finally:
            # Clean up dependency override
            app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_github_issue_unknown_installation(self, app: FastAPI, client: TestClient):
        """Test that unknown installation returns ignored status."""
        from sqlalchemy.ext.asyncio import AsyncSession

        from jiraflow.core.database import get_session

        unknown_installation_id = 99999

        payload = {
            "action": "opened",
            "issue": {
                "number": 123,
                "title": "Test Issue",
                "body": "Test description",
                "state": "open",
            },
            "repository": {
                "name": "test-repo",
                "full_name": "org/test-repo",
            },
            "installation": {
                "id": unknown_installation_id,
            },
        }

        mock_session = AsyncMock(spec=AsyncSession)

        integration_result = MagicMock()
        integration_result.scalar_one_or_none.return_value = None

        mock_session.execute.return_value = integration_result

        async def override_get_session():
            return mock_session

        app.dependency_overrides[get_session] = override_get_session

        try:
            with (
                patch("jiraflow.api.routes.webhooks.GitHubWebhookHandler") as mock_handler,
                patch("jiraflow.core.cache.cache") as mock_cache,
            ):
                mock_instance = MagicMock()
                mock_instance.verify_signature.return_value = True
                mock_handler.return_value = mock_instance

                mock_cache.get = AsyncMock(return_value=None)
                mock_cache.set = AsyncMock()

                response = client.post(
                    "/api/v1/webhooks/github",
                    json=payload,
                    headers={
                        "X-GitHub-Event": "issues",
                        "X-Hub-Signature-256": "sha256=valid",
                        "X-GitHub-Delivery": "delivery-123",
                    },
                )

            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "ignored"
            assert data["reason"] == "no_integration"
        finally:
            app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_github_issue_null_body(self, app: FastAPI, client: TestClient):
        """Test that null body is handled gracefully."""
        from uuid import uuid4

        from sqlalchemy.ext.asyncio import AsyncSession

        from jiraflow.core.database import get_session
        from jiraflow.core.models import GitHubIntegrationModel, TicketModel

        org_id = uuid4()
        installation_id = 12345

        mock_integration = GitHubIntegrationModel(
            id=uuid4(),
            organization_id=org_id,
            installation_id=installation_id,
            account_login="test-org",
            is_active=True,
        )

        payload = {
            "action": "opened",
            "issue": {
                "number": 123,
                "title": "Test Issue",
                "body": None,
                "state": "open",
            },
            "repository": {
                "name": "test-repo",
                "full_name": "org/test-repo",
            },
            "installation": {
                "id": installation_id,
            },
        }

        mock_session = AsyncMock(spec=AsyncSession)

        integration_result = MagicMock()
        integration_result.scalar_one_or_none.return_value = mock_integration

        duplicate_result = MagicMock()
        duplicate_result.scalar_one_or_none.return_value = None

        mock_session.execute.side_effect = [integration_result, duplicate_result]

        added_ticket = None

        def capture_add(obj):
            nonlocal added_ticket
            if isinstance(obj, TicketModel):
                added_ticket = obj
                obj.id = uuid4()

        mock_session.add.side_effect = capture_add

        async def override_get_session():
            return mock_session

        app.dependency_overrides[get_session] = override_get_session

        try:
            with (
                patch("jiraflow.api.routes.webhooks.GitHubWebhookHandler") as mock_handler,
                patch("jiraflow.worker.queue.get_pool") as mock_pool,
                patch("jiraflow.core.cache.cache") as mock_cache,
            ):
                mock_instance = MagicMock()
                mock_instance.verify_signature.return_value = True
                mock_handler.return_value = mock_instance

                mock_cache.get = AsyncMock(return_value=None)
                mock_cache.set = AsyncMock()

                mock_pool_instance = AsyncMock()
                mock_pool.return_value = mock_pool_instance

                response = client.post(
                    "/api/v1/webhooks/github",
                    json=payload,
                    headers={
                        "X-GitHub-Event": "issues",
                        "X-Hub-Signature-256": "sha256=valid",
                        "X-GitHub-Delivery": "delivery-123",
                    },
                )

            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "success"
            assert added_ticket is not None
            assert added_ticket.description == ""
        finally:
            app.dependency_overrides.clear()

    @pytest.mark.asyncio
    async def test_github_issue_oversized_body_truncated(self, app: FastAPI, client: TestClient):
        """Test that oversized body is truncated."""
        from uuid import uuid4

        from sqlalchemy.ext.asyncio import AsyncSession

        from jiraflow.core.database import get_session
        from jiraflow.core.models import GitHubIntegrationModel, TicketModel

        org_id = uuid4()
        installation_id = 12345

        mock_integration = GitHubIntegrationModel(
            id=uuid4(),
            organization_id=org_id,
            installation_id=installation_id,
            account_login="test-org",
            is_active=True,
        )

        oversized_body = "x" * 15000

        payload = {
            "action": "opened",
            "issue": {
                "number": 123,
                "title": "Test Issue",
                "body": oversized_body,
                "state": "open",
            },
            "repository": {
                "name": "test-repo",
                "full_name": "org/test-repo",
            },
            "installation": {
                "id": installation_id,
            },
        }

        mock_session = AsyncMock(spec=AsyncSession)

        integration_result = MagicMock()
        integration_result.scalar_one_or_none.return_value = mock_integration

        duplicate_result = MagicMock()
        duplicate_result.scalar_one_or_none.return_value = None

        mock_session.execute.side_effect = [integration_result, duplicate_result]

        added_ticket = None

        def capture_add(obj):
            nonlocal added_ticket
            if isinstance(obj, TicketModel):
                added_ticket = obj
                obj.id = uuid4()

        mock_session.add.side_effect = capture_add

        async def override_get_session():
            return mock_session

        app.dependency_overrides[get_session] = override_get_session

        try:
            with (
                patch("jiraflow.api.routes.webhooks.GitHubWebhookHandler") as mock_handler,
                patch("jiraflow.worker.queue.get_pool") as mock_pool,
                patch("jiraflow.core.cache.cache") as mock_cache,
            ):
                mock_instance = MagicMock()
                mock_instance.verify_signature.return_value = True
                mock_handler.return_value = mock_instance

                mock_cache.get = AsyncMock(return_value=None)
                mock_cache.set = AsyncMock()

                mock_pool_instance = AsyncMock()
                mock_pool.return_value = mock_pool_instance

                response = client.post(
                    "/api/v1/webhooks/github",
                    json=payload,
                    headers={
                        "X-GitHub-Event": "issues",
                        "X-Hub-Signature-256": "sha256=valid",
                        "X-GitHub-Delivery": "delivery-123",
                    },
                )

            assert response.status_code == 200
            data = response.json()
            assert data["status"] == "success"
            assert added_ticket is not None
            assert len(added_ticket.description) == 10240 + len("\n\n[truncated]")
            assert added_ticket.description.endswith("\n\n[truncated]")
        finally:
            app.dependency_overrides.clear()


class TestWebhookHealth:
    """Tests for webhook health check."""

    def test_webhook_health_check(self, client: TestClient):
        """Webhook health check should return status."""
        response = client.get("/api/v1/webhooks/health")

        assert response.status_code == 200
        assert response.headers.get("cache-control") == "no-store, max-age=0"
        data = response.json()
        assert data["status"] == "healthy"
        assert "jira" in data
        assert "github" in data
        assert "stripe" in data
