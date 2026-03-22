"""Tests for Jira integration."""

from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from jiraflow.integrations.jira import (
    JiraClient,
    JiraCloudResource,
    JiraComment,
    JiraIssue,
    JiraOAuthTokens,
    JiraProject,
    JiraTransition,
    JiraUser,
    JiraWebhookHandler,
)


class TestJiraOAuthTokens:
    """Tests for Jira OAuth tokens model."""

    def test_tokens_creation(self):
        """Tokens should be created with all fields."""
        expires_at = datetime.now(UTC) + timedelta(hours=1)
        tokens = JiraOAuthTokens(
            access_token="test-access-token",
            refresh_token="test-refresh-token",
            expires_at=expires_at,
            scope="read:jira-work write:jira-work",
        )

        assert tokens.access_token == "test-access-token"
        assert tokens.refresh_token == "test-refresh-token"
        assert tokens.scope == "read:jira-work write:jira-work"
        assert tokens.token_type == "Bearer"

    def test_tokens_with_defaults(self):
        """Tokens should have default token_type."""
        expires_at = datetime.now(UTC) + timedelta(hours=1)
        tokens = JiraOAuthTokens(
            access_token="test",
            refresh_token="test",
            expires_at=expires_at,
            scope="read:jira-work",
        )

        assert tokens.token_type == "Bearer"


class TestJiraCloudResource:
    """Tests for Jira cloud resource model."""

    def test_resource_creation(self):
        """Resource should be created with all fields."""
        resource = JiraCloudResource(
            id="resource-123",
            name="Test Site",
            url="https://test.atlassian.net",
            scopes=["read:jira-work"],
        )

        assert resource.id == "resource-123"
        assert resource.name == "Test Site"
        assert "atlassian.net" in resource.url
        assert "read:jira-work" in resource.scopes

    def test_resource_with_avatar(self):
        """Resource should accept optional avatar URL."""
        resource = JiraCloudResource(
            id="resource-123",
            name="Test Site",
            url="https://test.atlassian.net",
            scopes=["read:jira-work"],
            avatar_url="https://test.atlassian.net/avatar.png",
        )

        assert resource.avatar_url == "https://test.atlassian.net/avatar.png"


class TestJiraUser:
    """Tests for Jira user model."""

    def test_user_creation(self):
        """User should be created with required fields."""
        user = JiraUser(
            account_id="user-123",
            display_name="Test User",
        )

        assert user.account_id == "user-123"
        assert user.display_name == "Test User"
        assert user.active is True

    def test_user_with_optional_fields(self):
        """User should accept optional fields."""
        user = JiraUser(
            account_id="user-123",
            display_name="Test User",
            email="test@example.com",
            avatar_url="https://example.com/avatar.png",
            active=False,
        )

        assert user.email == "test@example.com"
        assert user.avatar_url == "https://example.com/avatar.png"
        assert user.active is False


class TestJiraProject:
    """Tests for Jira project model."""

    def test_project_creation(self):
        """Project should be created with required fields."""
        project = JiraProject(
            id="proj-123",
            key="TEST",
            name="Test Project",
            project_type_key="software",
            style="next-gen",
        )

        assert project.id == "proj-123"
        assert project.key == "TEST"
        assert project.name == "Test Project"
        assert project.is_private is False


class TestJiraClient:
    """Tests for Jira client."""

    @pytest.fixture
    def client(self):
        """Create Jira client fixture."""
        return JiraClient(
            client_id="test-client-id",
            client_secret="test-client-secret",
        )

    def test_client_initialization(self, client):
        """Client should initialize with config."""
        assert client is not None
        assert client.client_id == "test-client-id"

    def test_get_authorization_url(self, client):
        """Should generate valid authorization URL."""
        url = client.get_authorization_url(
            redirect_uri="https://app.example.com/callback",
            state="test-state",
        )

        assert "auth.atlassian.com" in url
        assert "client_id=test-client-id" in url
        assert "redirect_uri=" in url
        assert "state=test-state" in url

    def test_get_authorization_url_with_scopes(self, client):
        """Should include custom scopes."""
        url = client.get_authorization_url(
            redirect_uri="https://app.example.com/callback",
            state="test-state",
            scopes=["read:jira-work", "offline_access"],
        )

        assert "read%3Ajira-work" in url or "read:jira-work" in url

    @pytest.mark.asyncio
    async def test_exchange_code(self, client):
        """Should exchange auth code for tokens."""
        with patch.object(client, "_get_client") as mock_get_client:
            # Use MagicMock for response since .json() is synchronous
            mock_response = MagicMock()
            mock_response.json.return_value = {
                "access_token": "new-access-token",
                "refresh_token": "new-refresh-token",
                "expires_in": 3600,
                "scope": "read:jira-work",
            }
            mock_response.raise_for_status = MagicMock()

            # Use MagicMock for client with async post method
            mock_http_client = MagicMock()
            mock_http_client.post = AsyncMock(return_value=mock_response)
            mock_get_client.return_value = mock_http_client

            tokens = await client.exchange_code(
                code="auth-code",
                redirect_uri="https://app.example.com/callback",
            )

            assert tokens.access_token == "new-access-token"
            assert tokens.refresh_token == "new-refresh-token"

    @pytest.mark.asyncio
    async def test_get_accessible_resources(self, client):
        """Should fetch accessible Jira sites."""
        expires_at = datetime.now(UTC) + timedelta(hours=1)
        client.tokens = JiraOAuthTokens(
            access_token="test-token",
            refresh_token="test-refresh",
            expires_at=expires_at,
            scope="read:jira-work",
        )

        with patch.object(client, "_get_client") as mock_get_client:
            # Use MagicMock for response since .json() is synchronous
            mock_response = MagicMock()
            mock_response.json.return_value = [
                {
                    "id": "site-1",
                    "name": "Test Site",
                    "url": "https://test.atlassian.net",
                    "scopes": ["read:jira-work"],
                }
            ]
            mock_response.raise_for_status = MagicMock()

            # Use MagicMock for client with async get method
            mock_http_client = MagicMock()
            mock_http_client.get = AsyncMock(return_value=mock_response)
            mock_get_client.return_value = mock_http_client

            resources = await client.get_accessible_resources()

            assert len(resources) == 1
            assert resources[0].name == "Test Site"
            assert isinstance(resources[0], JiraCloudResource)


class TestJiraClientIssueOperations:
    """Tests for Jira client issue operations."""

    @pytest.fixture
    def client_with_tokens(self):
        """Create Jira client with tokens."""
        client = JiraClient(
            client_id="test-client-id",
            client_secret="test-client-secret",
        )
        expires_at = datetime.now(UTC) + timedelta(hours=1)
        client.tokens = JiraOAuthTokens(
            access_token="test-token",
            refresh_token="test-refresh",
            expires_at=expires_at,
            scope="read:jira-work write:jira-work",
        )
        client.cloud_id = "cloud-123"
        return client

    @pytest.mark.asyncio
    async def test_get_issue(self, client_with_tokens):
        """Should fetch issue by key."""
        with patch.object(client_with_tokens, "_api_request") as mock_request:
            mock_request.return_value = {
                "id": "12345",
                "key": "TEST-123",
                "self": "https://test.atlassian.net/rest/api/3/issue/12345",
                "fields": {
                    "summary": "Test Issue",
                    "description": None,
                    "issuetype": {"name": "Bug"},
                    "priority": {"name": "High"},
                    "status": {"name": "Open"},
                    "labels": [],
                    "components": [],
                    "reporter": None,
                    "assignee": None,
                    "created": "2024-01-01T00:00:00.000+0000",
                    "updated": "2024-01-01T00:00:00.000+0000",
                    "resolutiondate": None,
                    "comment": {"total": 0},
                    "attachment": [],
                },
            }

            issue = await client_with_tokens.get_issue("TEST-123")

            assert issue.key == "TEST-123"
            assert issue.summary == "Test Issue"
            assert issue.issue_type == "Bug"

    @pytest.mark.asyncio
    async def test_update_issue(self, client_with_tokens):
        """Should update issue fields."""
        with patch.object(client_with_tokens, "_api_request") as mock_request:
            mock_request.return_value = {}

            await client_with_tokens.update_issue(
                issue_key="TEST-123",
                fields={"summary": "Updated Summary"},
            )

            mock_request.assert_called_once()

    @pytest.mark.asyncio
    async def test_add_comment(self, client_with_tokens):
        """Should add comment to issue."""
        with patch.object(client_with_tokens, "_api_request") as mock_request:
            mock_request.return_value = {
                "id": "comment-123",
                "author": {"accountId": "user-1", "displayName": "Test User"},
                "created": "2024-01-01T00:00:00.000+0000",
                "updated": "2024-01-01T00:00:00.000+0000",
            }

            result = await client_with_tokens.add_comment(
                issue_key="TEST-123",
                body="Test comment",
            )

            assert result.id == "comment-123"
            assert result.body == "Test comment"
            assert isinstance(result, JiraComment)

    @pytest.mark.asyncio
    async def test_transition_issue(self, client_with_tokens):
        """Should transition issue status."""
        with patch.object(client_with_tokens, "_api_request") as mock_request:
            mock_request.return_value = {}

            await client_with_tokens.transition_issue(
                issue_key="TEST-123",
                transition_id="31",
            )

            mock_request.assert_called_once()

    @pytest.mark.asyncio
    async def test_create_issue(self, client_with_tokens):
        """Should create issue in Jira project."""
        mock_response = {
            "id": "10001",
            "key": "TEST-1",
            "self": "https://test.atlassian.net/rest/api/3/issue/10001",
        }

        with patch.object(client_with_tokens, "_api_request", new_callable=AsyncMock) as mock_api:
            mock_api.return_value = mock_response

            issue = await client_with_tokens.create_issue(
                project_key="TEST",
                summary="Test Issue",
                description="Test description",
                issue_type="Bug",
            )

            assert issue.id == "10001"
            assert issue.key == "TEST-1"
            mock_api.assert_called_once()


class TestJiraWebhookHandler:
    """Tests for Jira webhook handler."""

    @pytest.fixture
    def handler(self):
        """Create webhook handler fixture."""
        return JiraWebhookHandler(webhook_secret="test-secret")

    def test_handler_creation(self, handler):
        """Handler should be created with secret."""
        assert handler.webhook_secret == "test-secret"

    def test_verify_signature_valid(self, handler):
        """Valid signature should pass verification."""
        import hashlib
        import hmac

        body = b'{"test": "payload"}'
        secret = "test-secret"

        # Generate valid signature
        signature = (
            "sha256="
            + hmac.new(
                secret.encode(),
                body,
                hashlib.sha256,
            ).hexdigest()
        )

        result = handler.verify_signature(body, signature)
        assert result is True

    def test_verify_signature_invalid(self, handler):
        """Invalid signature should fail verification."""
        body = b'{"test": "payload"}'
        signature = "sha256=invalid-signature"

        result = handler.verify_signature(body, signature)
        assert result is False

    def test_verify_signature_no_secret(self):
        """Should raise ValueError when no secret is configured (fail-closed security)."""
        handler = JiraWebhookHandler(webhook_secret=None)
        body = b'{"test": "payload"}'
        signature = "sha256=anything"

        with pytest.raises(ValueError, match="Jira webhook secret not configured"):
            handler.verify_signature(body, signature)

    def test_parse_issue_created_event(self, handler):
        """Should parse issue created event."""
        payload = {
            "webhookEvent": "jira:issue_created",
            "issue": {
                "id": "12345",
                "key": "TEST-123",
                "fields": {
                    "summary": "New Issue",
                    "status": {"name": "Open"},
                    "project": {"key": "TEST"},
                },
            },
            "user": {"displayName": "Test User"},
        }

        event = handler.parse_event(payload)

        assert event["event_type"] == "jira:issue_created"
        assert event["issue"]["key"] == "TEST-123"
        assert event["issue"]["summary"] == "New Issue"

    def test_parse_issue_updated_event(self, handler):
        """Should parse issue updated event."""
        payload = {
            "webhookEvent": "jira:issue_updated",
            "issue": {
                "id": "12345",
                "key": "TEST-123",
                "fields": {
                    "summary": "Updated Issue",
                    "status": {"name": "In Progress"},
                    "project": {"key": "TEST"},
                },
            },
            "changelog": {
                "items": [{"field": "status", "fromString": "Open", "toString": "In Progress"}]
            },
        }

        event = handler.parse_event(payload)

        assert event["event_type"] == "jira:issue_updated"
        assert "changes" in event
        assert len(event["changes"]) == 1
        assert event["changes"][0]["field"] == "status"

    def test_parse_comment_event(self, handler):
        """Should parse comment added event."""
        payload = {
            "webhookEvent": "comment_created",
            "issue": {
                "id": "12345",
                "key": "TEST-123",
                "fields": {
                    "summary": "Issue with comment",
                    "status": {"name": "Open"},
                    "project": {"key": "TEST"},
                },
            },
            "comment": {
                "id": "comment-123",
                "body": "This is a comment",
                "author": {"displayName": "Test User"},
            },
        }

        event = handler.parse_event(payload)

        assert "comment" in event
        assert event["comment"]["id"] == "comment-123"
        assert event["comment"]["body"] == "This is a comment"

    def test_should_process_issue_created(self, handler):
        """Issue created event should be processed."""
        event = {
            "event_type": "jira:issue_created",
            "issue": {
                "key": "TEST-123",
                "project_key": "TEST",
            },
        }

        assert handler.should_process(event) is True

    def test_should_process_issue_updated(self, handler):
        """Issue updated event should be processed."""
        event = {
            "event_type": "jira:issue_updated",
            "issue": {
                "key": "TEST-123",
                "project_key": "TEST",
            },
        }

        assert handler.should_process(event) is True

    def test_should_not_process_comment_event(self, handler):
        """Comment event should not be processed by default."""
        event = {
            "event_type": "comment_created",
            "issue": {
                "key": "TEST-123",
                "project_key": "TEST",
            },
        }

        assert handler.should_process(event) is False

    def test_should_process_with_project_whitelist(self, handler):
        """Should respect project whitelist."""
        event = {
            "event_type": "jira:issue_created",
            "issue": {
                "key": "TEST-123",
                "project_key": "TEST",
            },
        }

        # Should pass - project is in whitelist
        assert handler.should_process(event, project_whitelist=["TEST", "OTHER"]) is True

        # Should fail - project not in whitelist
        assert handler.should_process(event, project_whitelist=["OTHER"]) is False

    def test_should_process_without_issue(self, handler):
        """Should handle events without issue data."""
        event = {
            "event_type": "jira:issue_created",
        }

        # Should still work but may fail project/label checks
        result = handler.should_process(event)
        assert result is True  # No filters applied, event type matches


class TestJiraIssueModel:
    """Tests for JiraIssue model."""

    def test_issue_creation(self):
        """Issue should be created with required fields."""
        issue = JiraIssue(
            id="12345",
            key="TEST-123",
            self_url="https://test.atlassian.net/rest/api/3/issue/12345",
            summary="Test Issue",
            issue_type="Bug",
            status="Open",
            created=datetime.now(UTC),
            updated=datetime.now(UTC),
        )

        assert issue.id == "12345"
        assert issue.key == "TEST-123"
        assert issue.summary == "Test Issue"
        assert issue.issue_type == "Bug"

    def test_issue_with_optional_fields(self):
        """Issue should accept optional fields."""
        reporter = JiraUser(account_id="user-1", display_name="Reporter")
        assignee = JiraUser(account_id="user-2", display_name="Assignee")

        issue = JiraIssue(
            id="12345",
            key="TEST-123",
            self_url="https://test.atlassian.net/rest/api/3/issue/12345",
            summary="Test Issue",
            description="Test description",
            issue_type="Bug",
            status="Open",
            priority="High",
            labels=["bug", "critical"],
            components=["backend"],
            reporter=reporter,
            assignee=assignee,
            created=datetime.now(UTC),
            updated=datetime.now(UTC),
            acceptance_criteria="Must work",
            story_points=5.0,
        )

        assert issue.description == "Test description"
        assert issue.priority == "High"
        assert "bug" in issue.labels
        assert issue.reporter.display_name == "Reporter"
        assert issue.story_points == 5.0


class TestJiraCommentModel:
    """Tests for JiraComment model."""

    def test_comment_creation(self):
        """Comment should be created with required fields."""
        author = JiraUser(account_id="user-1", display_name="Author")
        comment = JiraComment(
            id="comment-123",
            body="Test comment body",
            author=author,
            created=datetime.now(UTC),
            updated=datetime.now(UTC),
        )

        assert comment.id == "comment-123"
        assert comment.body == "Test comment body"
        assert comment.author.display_name == "Author"


class TestJiraTransitionModel:
    """Tests for JiraTransition model."""

    def test_transition_creation(self):
        """Transition should be created with required fields."""
        transition = JiraTransition(
            id="31",
            name="Start Progress",
            to_status="In Progress",
        )

        assert transition.id == "31"
        assert transition.name == "Start Progress"
        assert transition.to_status == "In Progress"
        assert transition.has_screen is False

    def test_transition_with_screen(self):
        """Transition should accept has_screen flag."""
        transition = JiraTransition(
            id="41",
            name="Resolve Issue",
            to_status="Done",
            has_screen=True,
        )

        assert transition.has_screen is True


class TestJiraCallbackEndpoint:
    """Tests for Jira callback endpoint persistence."""

    @pytest.fixture
    async def test_organization(self, async_client, db_init, db_user):
        """Create test organization in database with membership for db_user."""
        from uuid import uuid4

        from jiraflow.core.database import db
        from jiraflow.core.models import OrganizationMembershipModel, OrganizationModel

        async with db.session() as session:
            org = OrganizationModel(
                id=uuid4(),
                name="Test Org",
                slug=f"test-org-{uuid4().hex[:8]}",
            )
            session.add(org)
            await session.flush()

            membership = OrganizationMembershipModel(
                user_id=db_user.id,
                organization_id=org.id,
                role="owner",
                is_active=True,
            )
            session.add(membership)
            await session.commit()
            await session.refresh(org)
            return org

    @pytest.fixture
    def org_auth_headers(self, mock_user, test_organization) -> dict[str, str]:
        """Create auth headers with organization context."""
        from jiraflow.auth.jwt import create_access_token

        token = create_access_token(user_id=mock_user.id, org_id=test_organization.id)
        return {"Authorization": f"Bearer {token}"}

    @pytest.mark.asyncio
    async def test_list_jira_projects(self, async_client, test_organization, org_auth_headers):
        """Should list Jira projects for integration."""
        from uuid import uuid4

        from jiraflow.core.database import db
        from jiraflow.core.models import JiraIntegrationModel

        async with db.session() as session:
            integration = JiraIntegrationModel(
                id=uuid4(),
                organization_id=test_organization.id,
                cloud_id="cloud-123",
                site_url="https://test.atlassian.net",
                access_token="test-access-token",
                refresh_token="test-refresh-token",
                token_expires_at=datetime.utcnow() + timedelta(hours=1),
                scopes="read:jira-work write:jira-work",
            )
            session.add(integration)
            await session.commit()
            await session.refresh(integration)
            integration_id = integration.id

        mock_projects = [
            JiraProject(
                id="10000",
                key="TEST",
                name="Test Project",
                project_type_key="software",
                style="next-gen",
                is_private=False,
            ),
            JiraProject(
                id="10001",
                key="DEMO",
                name="Demo Project",
                project_type_key="business",
                style="classic",
                is_private=True,
            ),
        ]

        with patch("jiraflow.integrations.jira.JiraClient.get_projects") as mock_get_projects:
            mock_get_projects.return_value = mock_projects

            response = await async_client.get(
                f"/api/v1/integrations/jira/{integration_id}/projects",
                headers=org_auth_headers,
            )

            assert response.status_code == 200
            data = response.json()
            assert isinstance(data, list)
            assert len(data) == 2

            # Verify first project
            assert data[0]["id"] == "10000"
            assert data[0]["key"] == "TEST"
            assert data[0]["name"] == "Test Project"
            assert data[0]["project_type_key"] == "software"
            assert data[0]["style"] == "next-gen"
            assert data[0]["is_private"] is False

            # Verify second project
            assert data[1]["id"] == "10001"
            assert data[1]["key"] == "DEMO"
            assert data[1]["name"] == "Demo Project"
            assert data[1]["project_type_key"] == "business"
            assert data[1]["style"] == "classic"
            assert data[1]["is_private"] is True

    @pytest.mark.asyncio
    async def test_jira_callback_persists_integration(self, async_client, test_organization):
        """Callback should persist JiraIntegrationModel to database."""
        import base64

        from sqlalchemy import select

        from jiraflow.core.database import db
        from jiraflow.core.models import JiraIntegrationModel

        # Prepare state parameter
        redirect_uri = "https://app.example.com/integrations"
        redirect_uri_base64 = base64.urlsafe_b64encode(redirect_uri.encode()).decode()
        state = f"jira:{test_organization.id}:{redirect_uri_base64}"

        # Mock JiraClient methods
        with (
            patch("jiraflow.integrations.jira.JiraClient.exchange_code") as mock_exchange,
            patch(
                "jiraflow.integrations.jira.JiraClient.get_accessible_resources"
            ) as mock_resources,
        ):
            expires_at = datetime.utcnow() + timedelta(hours=1)
            mock_exchange.return_value = JiraOAuthTokens(
                access_token="test-access-token",
                refresh_token="test-refresh-token",
                expires_at=expires_at,
                scope="read:jira-work write:jira-work offline_access",
            )

            # Mock accessible resources
            mock_resources.return_value = [
                JiraCloudResource(
                    id="cloud-123",
                    name="Test Site",
                    url="https://test.atlassian.net",
                    scopes=["read:jira-work", "write:jira-work"],
                )
            ]

            # Call callback endpoint
            response = await async_client.get(
                f"/api/v1/integrations/jira/callback?code=test-auth-code&state={state}"
            )

            # Should return HTML
            assert response.status_code == 200
            assert "jira-connected" in response.text

            # Query database for integration
            async with db.session() as session:
                result = await session.execute(
                    select(JiraIntegrationModel).where(
                        JiraIntegrationModel.organization_id == test_organization.id
                    )
                )
                integration = result.scalar_one_or_none()

                # THIS SHOULD FAIL - integration not persisted yet
                assert integration is not None, (
                    "JiraIntegrationModel should be persisted to database"
                )
                assert integration.cloud_id == "cloud-123"
                assert integration.site_url == "https://test.atlassian.net"
                assert integration.access_token == "test-access-token"
                assert integration.refresh_token == "test-refresh-token"
                assert integration.scopes == "read:jira-work write:jira-work offline_access"
                assert integration.is_active is True

    @pytest.mark.asyncio
    async def test_create_jira_issue(self, async_client, test_organization, org_auth_headers):
        """Should create Jira issue via API endpoint."""
        from uuid import uuid4

        from jiraflow.core.database import db
        from jiraflow.core.models import JiraIntegrationModel
        from jiraflow.integrations.jira import JiraIssue

        async with db.session() as session:
            integration = JiraIntegrationModel(
                id=uuid4(),
                organization_id=test_organization.id,
                cloud_id="cloud-123",
                site_url="https://test.atlassian.net",
                access_token="test-access-token",
                refresh_token="test-refresh-token",
                token_expires_at=datetime.utcnow() + timedelta(hours=1),
                scopes="read:jira-work write:jira-work",
            )
            session.add(integration)
            await session.commit()
            await session.refresh(integration)
            integration_id = integration.id

        now = datetime.utcnow()
        mock_issue = JiraIssue(
            id="10001",
            key="TEST-1",
            self_url="https://test.atlassian.net/rest/api/3/issue/10001",
            summary="Test Issue",
            description="Test description",
            issue_type="Bug",
            status="Open",
            created=now,
            updated=now,
        )

        with patch("jiraflow.integrations.jira.JiraClient.create_issue") as mock_create_issue:
            mock_create_issue.return_value = mock_issue

            response = await async_client.post(
                f"/api/v1/integrations/jira/{integration_id}/issues",
                json={
                    "project_key": "TEST",
                    "summary": "Test Issue",
                    "description": "Test description",
                    "issue_type": "Bug",
                },
                headers=org_auth_headers,
            )

            assert response.status_code in (200, 201)
            data = response.json()
            assert data["id"] == "10001"
            assert data["key"] == "TEST-1"
            assert data["self_url"] == "https://test.atlassian.net/rest/api/3/issue/10001"
            assert data["summary"] == "Test Issue"
            assert data["issue_type"] == "Bug"
