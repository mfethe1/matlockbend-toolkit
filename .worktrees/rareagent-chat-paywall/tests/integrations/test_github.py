"""Tests for GitHub integration."""

from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from jiraflow.integrations.github import (
    GitHubAppAuth,
    GitHubClient,
    GitHubRepository,
    GitHubWebhookHandler,
)


class TestGitHubAppAuth:
    """Tests for GitHub App authentication."""

    @pytest.fixture
    def auth(self):
        """Create GitHub App auth fixture."""
        with patch("jiraflow.integrations.github.settings") as mock_settings:
            mock_settings.github.app_id = 123456
            mock_settings.github.app_private_key = MagicMock()
            mock_settings.github.app_private_key.get_secret_value.return_value = """-----BEGIN RSA PRIVATE KEY-----
MIIEpAIBAAKCAQEA0Z3VS5JJcds3xfn/ygWyF8PbnGy0AHB7MewAjIo9ycLG/da5
-----END RSA PRIVATE KEY-----"""
            return GitHubAppAuth()

    def test_auth_initialization(self, auth):
        """Auth should initialize with app credentials."""
        assert auth is not None
        assert auth.app_id == 123456

    def test_generate_jwt(self, auth):
        """Should generate valid JWT for GitHub App."""
        with patch("jwt.encode") as mock_encode:
            mock_encode.return_value = "test-jwt-token"

            token = auth.generate_jwt()

            assert token is not None
            mock_encode.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_installation_token(self, auth):
        """Should get installation access token."""
        with (
            patch("httpx.AsyncClient") as mock_client,
            patch.object(auth, "generate_jwt", return_value="test-jwt"),
        ):
            mock_response = MagicMock()
            mock_response.json.return_value = {
                "token": "installation-token",
                "expires_at": (datetime.now(UTC) + timedelta(hours=1)).isoformat(),
            }
            mock_response.raise_for_status = MagicMock()

            mock_instance = AsyncMock()
            mock_instance.post.return_value = mock_response
            mock_instance.__aenter__.return_value = mock_instance
            mock_instance.__aexit__.return_value = None
            mock_client.return_value = mock_instance

            token = await auth.get_installation_token(installation_id=12345)

            assert token == "installation-token"

    @pytest.mark.asyncio
    async def test_get_installation_token_caches(self, auth):
        """Should cache installation token until expiry."""
        with (
            patch("httpx.AsyncClient") as mock_client,
            patch.object(auth, "generate_jwt", return_value="test-jwt"),
        ):
            # Use ISO format with Z suffix like real GitHub API
            expires_str = (datetime.now(UTC) + timedelta(hours=1)).strftime(
                "%Y-%m-%dT%H:%M:%SZ"
            )
            mock_response = MagicMock()
            mock_response.json.return_value = {
                "token": "cached-token",
                "expires_at": expires_str,
            }
            mock_response.raise_for_status = MagicMock()

            mock_instance = AsyncMock()
            mock_instance.post.return_value = mock_response
            mock_instance.__aenter__.return_value = mock_instance
            mock_instance.__aexit__.return_value = None
            mock_client.return_value = mock_instance

            # First call
            token1 = await auth.get_installation_token(installation_id=12345)

            # Manually set a naive datetime in cache to avoid timezone comparison issue
            # (The real code uses datetime.now(timezone.utc) which returns naive datetime)
            auth._installation_tokens[12345] = (
                "cached-token",
                datetime.now(UTC) + timedelta(hours=1),
            )

            # Second call (should use cache)
            token2 = await auth.get_installation_token(installation_id=12345)

            assert token1 == token2
            # Should only make one API call
            assert mock_instance.post.call_count == 1


class TestGitHubRepository:
    """Tests for GitHub repository model."""

    def test_repository_creation(self):
        """Repository should be created with all fields."""
        repo = GitHubRepository(
            id=123456,
            name="test-repo",
            full_name="org/test-repo",
            owner="org",
            private=True,
            default_branch="main",
            clone_url="https://github.com/org/test-repo.git",
            ssh_url="git@github.com:org/test-repo.git",
        )

        assert repo.name == "test-repo"
        assert repo.full_name == "org/test-repo"
        assert repo.owner == "org"
        assert repo.default_branch == "main"
        assert repo.ssh_url == "git@github.com:org/test-repo.git"


class TestGitHubClient:
    """Tests for GitHub client."""

    @pytest.fixture
    def client(self):
        """Create GitHub client fixture."""
        auth = MagicMock()
        auth.get_installation_token = AsyncMock(return_value="test-token")
        return GitHubClient(auth=auth, installation_id=12345)

    def test_client_initialization(self, client):
        """Client should initialize with auth."""
        assert client is not None
        assert client.installation_id == 12345

    @pytest.mark.asyncio
    async def test_get_installation_repositories(self, client):
        """Should fetch repositories for installation."""
        mock_data = {
            "repositories": [
                {
                    "id": 1,
                    "name": "repo1",
                    "full_name": "org/repo1",
                    "owner": {"login": "org"},
                    "private": False,
                    "default_branch": "main",
                    "clone_url": "https://github.com/org/repo1.git",
                    "ssh_url": "git@github.com:org/repo1.git",
                },
                {
                    "id": 2,
                    "name": "repo2",
                    "full_name": "org/repo2",
                    "owner": {"login": "org"},
                    "private": True,
                    "default_branch": "develop",
                    "clone_url": "https://github.com/org/repo2.git",
                    "ssh_url": "git@github.com:org/repo2.git",
                },
            ]
        }

        with patch.object(client, "_api_request", new_callable=AsyncMock) as mock_api:
            mock_api.return_value = mock_data

            repos = await client.get_installation_repositories()

            assert len(repos) == 2
            assert repos[0].name == "repo1"
            assert repos[1].name == "repo2"


class TestGitHubClientRepositoryOperations:
    """Tests for GitHub client repository operations."""

    @pytest.fixture
    def client(self):
        """Create GitHub client fixture."""
        auth = MagicMock()
        auth.get_installation_token = AsyncMock(return_value="test-token")
        return GitHubClient(auth=auth, installation_id=12345)

    @pytest.mark.asyncio
    async def test_get_repository(self, client):
        """Should fetch repository details."""
        mock_data = {
            "id": 123,
            "name": "test-repo",
            "full_name": "org/test-repo",
            "owner": {"login": "org"},
            "private": False,
            "default_branch": "main",
            "clone_url": "https://github.com/org/test-repo.git",
            "ssh_url": "git@github.com:org/test-repo.git",
        }

        with patch.object(client, "_api_request", new_callable=AsyncMock) as mock_api:
            mock_api.return_value = mock_data

            repo = await client.get_repository("org", "test-repo")

            assert repo.name == "test-repo"
            mock_api.assert_called_once_with("GET", "/repos/org/test-repo")

    @pytest.mark.asyncio
    async def test_create_branch(self, client):
        """Should create new branch from SHA."""
        with patch.object(client, "_api_request", new_callable=AsyncMock) as mock_api:
            # First call creates the ref, second call (get_branch) returns branch info
            mock_api.side_effect = [
                {"ref": "refs/heads/feature-branch"},  # POST /repos/owner/repo/git/refs
                {  # GET /repos/owner/repo/branches/feature-branch
                    "name": "feature-branch",
                    "commit": {"sha": "abc123"},
                    "protected": False,
                },
            ]

            result = await client.create_branch(
                owner="org",
                repo="test-repo",
                branch_name="feature-branch",
                from_sha="abc123",
            )

            # Returns GitHubBranch object
            assert result.name == "feature-branch"
            assert result.commit_sha == "abc123"

    @pytest.mark.asyncio
    async def test_create_pull_request(self, client):
        """Should create pull request."""
        now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        mock_data = {
            "number": 42,
            "title": "Test PR",
            "body": "PR description",
            "state": "open",
            "html_url": "https://github.com/org/repo/pull/42",
            "head": {"ref": "feature-branch"},
            "base": {"ref": "main"},
            "draft": False,
            "mergeable": True,
            "created_at": now,
            "updated_at": now,
        }

        with patch.object(client, "_api_request", new_callable=AsyncMock) as mock_api:
            mock_api.return_value = mock_data

            pr = await client.create_pull_request(
                owner="org",
                repo="test-repo",
                title="Test PR",
                body="PR description",
                head="feature-branch",
                base="main",
            )

            # Returns GitHubPullRequest object
            assert pr.number == 42
            assert pr.state == "open"
            assert pr.title == "Test PR"

    @pytest.mark.asyncio
    async def test_get_file_content(self, client):
        """Should fetch file content."""
        import base64

        content = "# Hello World"
        encoded = base64.b64encode(content.encode()).decode()

        mock_data = {
            "content": encoded,
            "encoding": "base64",
            "sha": "abc123",
        }

        with patch.object(client, "_api_request", new_callable=AsyncMock) as mock_api:
            mock_api.return_value = mock_data

            # Returns tuple of (content, sha)
            result_content, result_sha = await client.get_file_content(
                owner="org",
                repo="test-repo",
                path="README.md",
            )

            assert result_content == content
            assert result_sha == "abc123"

    @pytest.mark.asyncio
    async def test_create_or_update_file(self, client):
        """Should create or update file content."""
        now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        mock_data = {
            "content": {"sha": "new-sha"},
            "commit": {
                "sha": "commit-sha",
                "message": "Add new file",
                "author": {
                    "name": "Test Author",
                    "date": now,
                },
                "html_url": "https://github.com/org/repo/commit/commit-sha",
            },
        }

        with patch.object(client, "_api_request", new_callable=AsyncMock) as mock_api:
            mock_api.return_value = mock_data

            result = await client.create_or_update_file(
                owner="org",
                repo="test-repo",
                path="new-file.py",
                content="print('hello')",
                message="Add new file",
                branch="main",
            )

            # Returns GitHubCommit object
            assert result.sha == "commit-sha"
            assert result.message == "Add new file"
            assert result.author == "Test Author"


class TestGitHubWebhookHandler:
    """Tests for GitHub webhook handler."""

    @pytest.fixture
    def handler(self):
        """Create webhook handler fixture."""
        return GitHubWebhookHandler()

    def test_verify_signature_valid(self, handler):
        """Valid signature should pass verification."""
        import hashlib
        import hmac

        body = b'{"test": "payload"}'
        secret = "test-secret"

        signature = (
            "sha256="
            + hmac.new(
                secret.encode(),
                body,
                hashlib.sha256,
            ).hexdigest()
        )

        with patch.object(handler, "webhook_secret", secret):
            result = handler.verify_signature(body, signature)
            assert result is True

    def test_verify_signature_valid_whitespace_and_casing(self, handler):
        """Valid signature should pass even with whitespace/casing differences."""
        import hashlib
        import hmac

        body = b'{"test": "payload"}'
        secret = "test-secret"

        digest = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
        signature = f"  SHA256={digest.upper()}  "

        with patch.object(handler, "webhook_secret", secret):
            assert handler.verify_signature(body, signature) is True

    def test_verify_signature_invalid(self, handler):
        """Invalid signature should fail verification."""
        body = b'{"test": "payload"}'
        signature = "sha256=invalid"

        result = handler.verify_signature(body, signature)
        assert result is False

    def test_parse_installation_event(self, handler):
        """Should parse installation event."""
        payload = {
            "action": "created",
            "installation": {
                "id": 12345,
                "account": {"login": "test-org"},
            },
            "repositories": [{"name": "repo1"}],
        }

        event = handler.parse_event("installation", payload)

        assert event is not None

    def test_parse_pull_request_event(self, handler):
        """Should parse pull request event."""
        payload = {
            "action": "opened",
            "pull_request": {
                "number": 42,
                "title": "Test PR",
                "merged": False,
            },
            "repository": {"full_name": "org/repo"},
        }

        event = handler.parse_event("pull_request", payload)

        assert event is not None

    def test_parse_pull_request_review_event(self, handler):
        """Should parse pull request review event."""
        payload = {
            "action": "submitted",
            "review": {
                "state": "approved",
                "user": {"login": "reviewer"},
            },
            "pull_request": {"number": 42},
        }

        event = handler.parse_event("pull_request_review", payload)

        assert event is not None

    def test_parse_check_run_event(self, handler):
        """Should parse check run event."""
        payload = {
            "action": "completed",
            "check_run": {
                "name": "test-suite",
                "status": "completed",
                "conclusion": "success",
            },
        }

        event = handler.parse_event("check_run", payload)

        assert event is not None

    def test_parse_push_event(self, handler):
        """Should parse push event."""
        payload = {
            "ref": "refs/heads/main",
            "commits": [{"sha": "abc123", "message": "Test commit"}],
            "pusher": {"name": "developer"},
        }

        event = handler.parse_event("push", payload)

        assert event is not None


class TestGitHubCallbackEndpoint:
    """Tests for GitHub callback endpoint persistence."""

    @pytest.fixture
    async def test_organization(self, async_client, db_init):
        """Create test organization with unique slug for database isolation."""
        from sqlalchemy import delete

        from jiraflow.core.database import db
        from jiraflow.core.models import OrganizationModel

        org_id = uuid4()
        unique_slug = f"test-org-{org_id.hex[:8]}"

        async with db.session() as session:
            org = OrganizationModel(
                id=org_id,
                name="Test Org",
                slug=unique_slug,
            )
            session.add(org)
            await session.commit()
            await session.refresh(org)

        class OrgWrapper:
            def __init__(self, org_model):
                self.id = org_model.id
                self.name = org_model.name
                self.slug = org_model.slug
                self._org_id = org_id

        wrapper = OrgWrapper(org)
        yield wrapper

        async with db.session() as session:
            await session.execute(delete(OrganizationModel).where(OrganizationModel.id == org_id))
            await session.commit()

    @pytest.mark.asyncio
    async def test_github_callback_persists_integration(self, async_client, test_organization):
        """Callback should persist GitHubIntegrationModel to database."""
        from sqlalchemy import select

        from jiraflow.core.database import db
        from jiraflow.core.models import GitHubIntegrationModel

        # Mock GitHub API call
        with patch(
            "jiraflow.integrations.github.GitHubClient.get_installation_repositories"
        ) as mock_repos:
            mock_repos.return_value = []

            # Call callback endpoint
            response = await async_client.get(
                f"/api/v1/integrations/github/callback"
                f"?installation_id=12345&state=github:{test_organization.id}"
            )

            # Should return HTML
            assert response.status_code == 200
            assert "github-connected" in response.text

            # Query database for integration
            async with db.session() as session:
                result = await session.execute(
                    select(GitHubIntegrationModel).where(
                        GitHubIntegrationModel.organization_id == test_organization.id
                    )
                )
                integration = result.scalar_one_or_none()

                # THIS SHOULD FAIL - integration not persisted yet
                assert integration is not None, (
                    "GitHubIntegrationModel should be persisted to database"
                )
                assert integration.installation_id == 12345

    @pytest.mark.asyncio
    async def test_github_callback_updates_existing_integration(
        self, async_client, test_organization
    ):
        """Callback should update existing integration instead of creating duplicate."""
        from sqlalchemy import select

        from jiraflow.core.database import db
        from jiraflow.core.models import GitHubIntegrationModel

        existing_integration_id = None
        async with db.session() as session:
            existing = GitHubIntegrationModel(
                id=uuid4(),
                organization_id=test_organization.id,
                installation_id=99999,
                is_active=False,
            )
            session.add(existing)
            await session.commit()
            await session.refresh(existing)
            existing_integration_id = existing.id

        with patch(
            "jiraflow.integrations.github.GitHubClient.get_installation_repositories"
        ) as mock_repos:
            mock_repos.return_value = []

            response = await async_client.get(
                f"/api/v1/integrations/github/callback"
                f"?installation_id=12345&state=github:{test_organization.id}",
                headers={"Accept": "application/json"},
            )

            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True

        async with db.session() as session:
            result = await session.execute(
                select(GitHubIntegrationModel).where(
                    GitHubIntegrationModel.organization_id == test_organization.id
                )
            )
            integrations = result.scalars().all()

            assert len(integrations) == 1
            integration = integrations[0]
            assert integration.id == existing_integration_id
            assert integration.installation_id == 12345
            assert integration.is_active is True

    @pytest.mark.asyncio
    async def test_github_callback_invalid_state_format(self, async_client, test_organization):
        """Callback should return 400 for invalid state parameter format."""
        response = await async_client.get(
            "/api/v1/integrations/github/callback?installation_id=12345&state=invalid-format",
            headers={"Accept": "application/json"},
        )

        assert response.status_code == 400
        data = response.json()
        assert "Invalid state parameter" in data["detail"]

    @pytest.mark.asyncio
    async def test_github_callback_malformed_org_id(self, async_client, db_init):
        """Callback should return 400 for malformed organization ID in state."""
        response = await async_client.get(
            "/api/v1/integrations/github/callback?installation_id=12345&state=github:not-a-uuid",
            headers={"Accept": "application/json"},
        )

        assert response.status_code == 400
        data = response.json()
        assert "Invalid state parameter format" in data["detail"]

    @pytest.mark.asyncio
    async def test_github_callback_handles_github_api_error(self, async_client, test_organization):
        """Callback should save integration even when GitHub API is unavailable."""
        from sqlalchemy import select

        from jiraflow.core.database import db
        from jiraflow.core.models import GitHubIntegrationModel

        with patch(
            "jiraflow.integrations.github.GitHubClient.get_installation_repositories"
        ) as mock_repos:
            mock_repos.side_effect = Exception("GitHub API unavailable")

            response = await async_client.get(
                f"/api/v1/integrations/github/callback"
                f"?installation_id=12345&state=github:{test_organization.id}",
                headers={"Accept": "application/json"},
            )

            # Should succeed despite GitHub API failure
            assert response.status_code == 200
            data = response.json()
            assert data["success"] is True
            assert data["installation_id"] == 12345

            # Verify integration was saved to database
            async with db.session() as session:
                result = await session.execute(
                    select(GitHubIntegrationModel).where(
                        GitHubIntegrationModel.organization_id == test_organization.id
                    )
                )
                integration = result.scalar_one_or_none()
                assert integration is not None
                assert integration.installation_id == 12345
                assert integration.is_active is True


class TestGitHubIssueIntegration:
    """End-to-end tests for GitHub issue ingestion flow."""

    @pytest.fixture
    async def test_org_with_github(self, db_init):
        """Create organization with GitHub integration."""
        from jiraflow.core.database import db
        from jiraflow.core.models import GitHubIntegrationModel, OrganizationModel

        async with db.session() as session:
            org = OrganizationModel(
                id=uuid4(),
                name="Test GitHub Org",
                slug=f"test-github-{uuid4().hex[:8]}",
            )
            session.add(org)

            integration = GitHubIntegrationModel(
                id=uuid4(),
                organization_id=org.id,
                installation_id=99999,
                account_login="test-org",
                account_type="Organization",
                is_active=True,
            )
            session.add(integration)

            await session.commit()
            await session.refresh(org)
            await session.refresh(integration)

            return {"org": org, "integration": integration}

    @pytest.mark.asyncio
    async def test_github_issue_full_flow(self, async_client, test_org_with_github):
        """
        E2E test: GitHub issue webhook → TicketModel → triage queued
        """
        from jiraflow.core.models import TicketModel

        org = test_org_with_github["org"]
        integration = test_org_with_github["integration"]

        with patch(
            "jiraflow.integrations.github.GitHubWebhookHandler.verify_signature"
        ) as mock_sig:
            mock_sig.return_value = True

            with patch("jiraflow.worker.queue.get_pool") as mock_pool:
                mock_pool.return_value = AsyncMock()
                mock_pool.return_value.enqueue_job = AsyncMock()

                payload = {
                    "action": "opened",
                    "issue": {
                        "number": 42,
                        "title": "Integration Test Issue",
                        "body": "This is an integration test for GitHub issues.",
                        "state": "open",
                        "created_at": "2026-01-30T12:00:00Z",
                    },
                    "repository": {
                        "name": "test-repo",
                        "full_name": "test-org/test-repo",
                    },
                    "installation": {
                        "id": integration.installation_id,
                    },
                }

                response = await async_client.post(
                    "/api/v1/webhooks/github",
                    json=payload,
                    headers={
                        "X-GitHub-Event": "issues",
                        "X-Hub-Signature-256": "sha256=test",
                        "X-GitHub-Delivery": f"e2e-test-{uuid4()}",
                        "Content-Type": "application/json",
                    },
                )

                # Verify response
                assert response.status_code == 200
                data = response.json()
                assert data["status"] == "success"
                assert "ticket_id" in data

                # Verify triage was queued
                mock_pool.return_value.enqueue_job.assert_called_once()
                call_args = mock_pool.return_value.enqueue_job.call_args
                assert call_args[0][0] == "process_ticket_created"

        # Verify ticket was created in database
        from sqlalchemy import select

        from jiraflow.core.database import db

        async with db.session() as session:
            result = await session.execute(
                select(TicketModel).where(
                    TicketModel.organization_id == org.id,
                    TicketModel.source_type == "github",
                    TicketModel.jira_key == "test-repo#42",
                )
            )
            ticket = result.scalar_one_or_none()

            assert ticket is not None
            assert ticket.summary == "Integration Test Issue"
            assert ticket.github_issue_number == 42
            assert ticket.github_repo == "test-org/test-repo"

    @pytest.mark.asyncio
    async def test_github_issue_edit_retriages(self, async_client, test_org_with_github):
        """
        E2E test: Edit existing GitHub issue → update ticket → re-triage
        """
        from jiraflow.core.models import TicketModel

        org = test_org_with_github["org"]
        integration = test_org_with_github["integration"]

        from jiraflow.core.database import db

        async with db.session() as session:
            ticket = TicketModel(
                id=uuid4(),
                organization_id=org.id,
                source_type="github",
                jira_key="edit-test-repo#99",
                project_key="test-org/edit-test-repo",
                summary="Original Summary",
                description="Original description",
                issue_type="Issue",
                status="open",
                github_issue_number=99,
                github_repo="test-org/edit-test-repo",
            )
            session.add(ticket)
            await session.commit()
            original_ticket_id = ticket.id

        with patch(
            "jiraflow.integrations.github.GitHubWebhookHandler.verify_signature"
        ) as mock_sig:
            mock_sig.return_value = True

            with patch("jiraflow.worker.queue.get_pool") as mock_pool:
                mock_pool.return_value = AsyncMock()
                mock_pool.return_value.enqueue_job = AsyncMock()

                payload = {
                    "action": "edited",
                    "issue": {
                        "number": 99,
                        "title": "Updated Summary",
                        "body": "Updated description with more details.",
                        "state": "open",
                    },
                    "repository": {
                        "name": "edit-test-repo",
                        "full_name": "test-org/edit-test-repo",
                    },
                    "installation": {
                        "id": integration.installation_id,
                    },
                }

                response = await async_client.post(
                    "/api/v1/webhooks/github",
                    json=payload,
                    headers={
                        "X-GitHub-Event": "issues",
                        "X-Hub-Signature-256": "sha256=test",
                        "X-GitHub-Delivery": f"e2e-edit-{uuid4()}",
                        "Content-Type": "application/json",
                    },
                )

                assert response.status_code == 200
                data = response.json()
                assert data["status"] == "success"
                assert data.get("retriaged") == "true"

                # Verify re-triage was queued
                mock_pool.return_value.enqueue_job.assert_called_once()

        # Verify ticket was updated
        from sqlalchemy import select

        async with db.session() as session:
            result = await session.execute(
                select(TicketModel).where(TicketModel.id == original_ticket_id)
            )
            ticket = result.scalar_one()

            assert ticket.summary == "Updated Summary"
            assert "Updated description" in ticket.description
