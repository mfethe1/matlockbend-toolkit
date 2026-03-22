"""
Security tests for webhook endpoints.

Tests cover:
- Fail-closed signature verification
- Replay attack protection
- DoS prevention (size limits, Content-Type validation)
- Missing signature header handling
"""

import hashlib
import hmac
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient


class TestGitHubWebhookSecurity:
    """Security tests for GitHub webhook endpoint."""

    def test_github_webhook_missing_signature_header_fails(self, client: TestClient):
        """GitHub webhook without X-Hub-Signature-256 header should return 422."""
        payload = {"action": "created", "installation": {"id": 123}}

        response = client.post(
            "/api/v1/webhooks/github",
            json=payload,
            headers={"X-GitHub-Event": "installation"},
        )

        assert response.status_code == 422

    def test_github_webhook_secret_not_configured_fails_closed(self, client: TestClient):
        """GitHub webhook should fail closed when secret not configured."""
        payload = {"action": "created"}

        with patch("jiraflow.api.routes.webhooks.GitHubWebhookHandler") as mock_handler:
            mock_instance = MagicMock()
            mock_instance.verify_signature.side_effect = ValueError(
                "GitHub webhook secret not configured"
            )
            mock_handler.return_value = mock_instance

            response = client.post(
                "/api/v1/webhooks/github",
                json=payload,
                headers={
                    "X-GitHub-Event": "push",
                    "X-Hub-Signature-256": "sha256=test",
                },
            )

            assert response.status_code == 500
            assert "not properly configured" in response.json()["detail"]

    def test_github_webhook_invalid_signature_returns_401(self, client: TestClient):
        """GitHub webhook with invalid signature should return 401."""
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
            assert "Invalid webhook signature" in response.json()["detail"]

    def test_github_webhook_replay_protection(self, client: TestClient):
        """GitHub webhook with duplicate X-GitHub-Delivery should be rejected."""
        payload = {"action": "created", "installation": {"id": 123}}
        headers = {
            "X-GitHub-Event": "installation",
            "X-Hub-Signature-256": "sha256=valid",
            "X-GitHub-Delivery": "duplicate-delivery-123",
        }

        with patch("jiraflow.api.routes.webhooks.GitHubWebhookHandler") as mock_handler:
            mock_instance = MagicMock()
            mock_instance.verify_signature.return_value = True
            mock_instance.parse_event.return_value = {"event_type": "installation"}
            mock_handler.return_value = mock_instance

            with patch("jiraflow.core.cache.cache") as mock_cache:
                mock_cache.get = AsyncMock(return_value=None)
                mock_cache.set = AsyncMock(return_value=True)

                response1 = client.post(
                    "/api/v1/webhooks/github",
                    json=payload,
                    headers=headers,
                )
                assert response1.status_code == 200

                mock_cache.get = AsyncMock(return_value=True)

                response2 = client.post(
                    "/api/v1/webhooks/github",
                    json=payload,
                    headers=headers,
                )
                assert response2.status_code == 200
                data = response2.json()
                assert data["status"] == "duplicate"
                assert data["delivery_id"] == "duplicate-delivery-123"

    def test_github_webhook_payload_size_limit_1mb(self, client: TestClient):
        """GitHub webhook with >1MB payload should return 413."""
        large_payload = {"data": "x" * (1024 * 1024 + 1)}

        response = client.post(
            "/api/v1/webhooks/github",
            content=json.dumps(large_payload),
            headers={
                "X-GitHub-Event": "push",
                "X-Hub-Signature-256": "sha256=test",
                "Content-Type": "application/json",
            },
        )

        assert response.status_code == 413
        assert "exceeds 1MB limit" in response.json()["detail"]

    def test_github_webhook_invalid_content_type_returns_415(self, client: TestClient):
        """GitHub webhook with non-JSON Content-Type should return 415."""
        payload = {"action": "created"}

        response = client.post(
            "/api/v1/webhooks/github",
            content=json.dumps(payload),
            headers={
                "X-GitHub-Event": "push",
                "X-Hub-Signature-256": "sha256=test",
                "Content-Type": "application/xml",
            },
        )

        assert response.status_code == 415
        assert "application/json" in response.json()["detail"]


class TestJiraWebhookSecurity:
    """Security tests for Jira webhook endpoint."""

    def test_jira_webhook_secret_not_configured_fails_closed(self, client: TestClient):
        """Jira webhook should fail closed when secret not configured."""
        payload = {"webhookEvent": "jira:issue_created"}

        with patch("jiraflow.api.routes.webhooks.JiraWebhookHandler") as mock_handler:
            mock_instance = MagicMock()
            mock_instance.verify_signature.side_effect = ValueError(
                "Jira webhook secret not configured"
            )
            mock_handler.return_value = mock_instance

            response = client.post(
                "/api/v1/webhooks/jira?organization_id=12345678-1234-5678-1234-567812345678",
                json=payload,
                headers={"X-Hub-Signature-256": "sha256=test"},
            )

            assert response.status_code == 500
            assert "not properly configured" in response.json()["detail"]

    def test_jira_webhook_invalid_signature_returns_401(self, client: TestClient):
        """Jira webhook with invalid signature should return 401."""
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
            assert "Invalid webhook signature" in response.json()["detail"]

    def test_jira_webhook_replay_protection(self, client: TestClient):
        """Jira webhook with duplicate X-Atlassian-Webhook-Identifier should be rejected."""
        payload = {"webhookEvent": "jira:issue_created", "issue": {"key": "TEST-123"}}
        headers = {
            "X-Hub-Signature-256": "sha256=valid",
            "X-Atlassian-Webhook-Identifier": "duplicate-webhook-123",
        }

        with patch("jiraflow.api.routes.webhooks.JiraWebhookHandler") as mock_handler:
            mock_instance = MagicMock()
            mock_instance.verify_signature.return_value = True
            mock_instance.parse_event.return_value = {"event_type": "jira:issue_created"}
            mock_handler.return_value = mock_instance

            with patch("jiraflow.core.cache.cache") as mock_cache:
                mock_cache.get = AsyncMock(return_value=None)
                mock_cache.set = AsyncMock(return_value=True)

                response1 = client.post(
                    "/api/v1/webhooks/jira?organization_id=12345678-1234-5678-1234-567812345678",
                    json=payload,
                    headers=headers,
                )
                assert response1.status_code == 200

                mock_cache.get = AsyncMock(return_value=True)

                response2 = client.post(
                    "/api/v1/webhooks/jira?organization_id=12345678-1234-5678-1234-567812345678",
                    json=payload,
                    headers=headers,
                )
                assert response2.status_code == 200
                data = response2.json()
                assert data["status"] == "duplicate"
                assert data["webhook_identifier"] == "duplicate-webhook-123"

    def test_jira_webhook_payload_size_limit_1mb(self, client: TestClient):
        """Jira webhook with >1MB payload should return 413."""
        large_payload = {"webhookEvent": "jira:issue_created", "data": "x" * (1024 * 1024 + 1)}

        response = client.post(
            "/api/v1/webhooks/jira",
            content=json.dumps(large_payload),
            headers={
                "X-Hub-Signature-256": "sha256=test",
                "Content-Type": "application/json",
            },
        )

        assert response.status_code == 413
        assert "exceeds 1MB limit" in response.json()["detail"]

    def test_jira_webhook_invalid_content_type_returns_415(self, client: TestClient):
        """Jira webhook with non-JSON Content-Type should return 415."""
        payload = {"webhookEvent": "jira:issue_created"}

        response = client.post(
            "/api/v1/webhooks/jira",
            content=json.dumps(payload),
            headers={
                "X-Hub-Signature-256": "sha256=test",
                "Content-Type": "text/plain",
            },
        )

        assert response.status_code == 415
        assert "application/json" in response.json()["detail"]


class TestWebhookSignatureVerification:
    """Tests for HMAC-SHA256 signature verification implementation."""

    def test_github_signature_verification_correct_format(self):
        """GitHub signature verification uses correct HMAC-SHA256 format."""
        from jiraflow.core.config import settings
        from jiraflow.integrations.github import GitHubWebhookHandler

        secret = settings.github.webhook_secret.get_secret_value()
        payload = b'{"action": "created"}'

        handler = GitHubWebhookHandler(webhook_secret=secret)

        expected_signature = hmac.new(
            secret.encode(),
            payload,
            hashlib.sha256,
        ).hexdigest()

        assert handler.verify_signature(payload, f"sha256={expected_signature}")

    def test_github_signature_verification_rejects_wrong_signature(self):
        """GitHub signature verification rejects incorrect signatures."""
        from jiraflow.integrations.github import GitHubWebhookHandler

        handler = GitHubWebhookHandler(webhook_secret="test-secret")
        payload = b'{"action": "created"}'

        assert not handler.verify_signature(payload, "sha256=wrong")

    def test_github_signature_verification_timing_safe(self):
        """GitHub signature verification uses timing-safe comparison."""
        import hmac as hmac_module

        from jiraflow.integrations.github import GitHubWebhookHandler

        with patch.object(hmac_module, "compare_digest") as mock_compare:
            mock_compare.return_value = True

            handler = GitHubWebhookHandler(webhook_secret="test")
            handler.verify_signature(b"test", "sha256=test")

            mock_compare.assert_called_once()

    def test_jira_signature_verification_correct_format(self):
        """Jira signature verification uses correct HMAC-SHA256 format."""
        from jiraflow.integrations.jira import JiraWebhookHandler

        secret = "test-secret"
        payload = b'{"webhookEvent": "jira:issue_created"}'

        handler = JiraWebhookHandler(webhook_secret=secret)

        expected_signature = hmac.new(
            secret.encode(),
            payload,
            hashlib.sha256,
        ).hexdigest()

        assert handler.verify_signature(payload, f"sha256={expected_signature}")

    def test_jira_signature_verification_rejects_wrong_signature(self):
        """Jira signature verification rejects incorrect signatures."""
        from jiraflow.integrations.jira import JiraWebhookHandler

        handler = JiraWebhookHandler(webhook_secret="test-secret")
        payload = b'{"webhookEvent": "test"}'

        assert not handler.verify_signature(payload, "sha256=wrong")

    def test_webhook_signature_empty_signature_returns_false(self):
        """Webhook signature verification returns False for empty signatures."""
        from jiraflow.integrations.github import GitHubWebhookHandler

        handler = GitHubWebhookHandler(webhook_secret="test")

        assert not handler.verify_signature(b"payload", "")

    def test_webhook_signature_no_secret_raises_valueerror(self):
        """Webhook signature verification raises ValueError when secret not configured."""
        from jiraflow.integrations.github import GitHubWebhookHandler

        with patch("jiraflow.integrations.github.settings") as mock_settings:
            mock_settings.github.webhook_secret = None
            handler = GitHubWebhookHandler(webhook_secret=None)

            with pytest.raises(ValueError, match="webhook secret not configured"):
                handler.verify_signature(b"payload", "sha256=test")
