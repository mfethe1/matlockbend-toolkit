"""Tests for SQLAlchemy ORM models."""

from datetime import UTC, datetime
from uuid import uuid4

from jiraflow.core.models import (
    AgentTaskModel,
    GitHubIntegrationModel,
    JiraIntegrationModel,
    OrganizationModel,
    TicketModel,
)


class TestOrganizationModel:
    """Tests for OrganizationModel."""

    def test_organization_model_creation(self):
        """Organization model should be creatable with required fields."""
        org_id = uuid4()
        org = OrganizationModel(
            id=org_id,
            name="Test Organization",
            slug="test-org",
            plan="free",
            ai_enabled=True,
        )

        assert org.id == org_id
        assert org.name == "Test Organization"
        assert org.slug == "test-org"
        assert org.plan == "free"
        assert org.ai_enabled is True

    def test_organization_model_with_explicit_values(self):
        """Organization model should accept explicit values."""
        org = OrganizationModel(
            id=uuid4(),
            name="Test Org",
            slug="test",
            plan="free",
            plan_seats=10,
            ai_enabled=True,
            ai_require_approval=True,
            settings={},
        )

        assert org.plan == "free"
        assert org.plan_seats == 10
        assert org.ai_enabled is True
        assert org.ai_require_approval is True
        assert org.settings == {}

    def test_organization_model_custom_values(self):
        """Organization model should accept custom values."""
        org = OrganizationModel(
            id=uuid4(),
            name="Enterprise Org",
            slug="enterprise",
            plan="enterprise",
            plan_seats=100,
            ai_enabled=False,
            ai_require_approval=False,
            settings={"custom": "setting"},
        )

        assert org.plan == "enterprise"
        assert org.plan_seats == 100
        assert org.ai_enabled is False
        assert org.settings == {"custom": "setting"}


class TestJiraIntegrationModel:
    """Tests for JiraIntegrationModel."""

    def test_jira_integration_creation(self):
        """Jira integration should be creatable with required fields."""
        org_id = uuid4()
        integration = JiraIntegrationModel(
            id=uuid4(),
            organization_id=org_id,
            cloud_id="abc123-cloud-id",
            access_token="access_token_value",
            refresh_token="refresh_token_value",
            token_expires_at=datetime.now(UTC),
            is_active=True,
        )

        assert integration.organization_id == org_id
        assert integration.cloud_id == "abc123-cloud-id"
        assert integration.access_token == "access_token_value"
        assert integration.is_active is True

    def test_jira_integration_with_explicit_values(self):
        """Jira integration should accept explicit values."""
        integration = JiraIntegrationModel(
            id=uuid4(),
            organization_id=uuid4(),
            cloud_id="cloud-123",
            access_token="token",
            refresh_token="refresh",
            token_expires_at=datetime.now(UTC),
            is_active=True,
            scopes="read:jira-work",
            last_sync_at=None,
            sync_error=None,
        )

        assert integration.is_active is True
        assert integration.scopes == "read:jira-work"
        assert integration.last_sync_at is None
        assert integration.sync_error is None

    def test_jira_integration_with_site_url(self):
        """Jira integration should accept site URL."""
        integration = JiraIntegrationModel(
            id=uuid4(),
            organization_id=uuid4(),
            cloud_id="cloud-123",
            site_url="https://mycompany.atlassian.net",
            access_token="token",
            refresh_token="refresh",
            token_expires_at=datetime.now(UTC),
            scopes="read:jira-work write:jira-work",
        )

        assert integration.site_url == "https://mycompany.atlassian.net"
        assert integration.scopes == "read:jira-work write:jira-work"


class TestGitHubIntegrationModel:
    """Tests for GitHubIntegrationModel."""

    def test_github_integration_creation(self):
        """GitHub integration should be creatable with required fields."""
        org_id = uuid4()
        integration = GitHubIntegrationModel(
            id=uuid4(),
            organization_id=org_id,
            installation_id=12345678,
            is_active=True,
        )

        assert integration.organization_id == org_id
        assert integration.installation_id == 12345678
        assert integration.is_active is True

    def test_github_integration_with_explicit_values(self):
        """GitHub integration should accept explicit values."""
        integration = GitHubIntegrationModel(
            id=uuid4(),
            organization_id=uuid4(),
            installation_id=123,
            account_type="Organization",
            repositories=[],
            is_active=True,
            suspended_at=None,
        )

        assert integration.account_type == "Organization"
        assert integration.repositories == []
        assert integration.is_active is True
        assert integration.suspended_at is None

    def test_github_integration_with_repositories(self):
        """GitHub integration should accept repository list."""
        repos = [
            "https://github.com/org/repo1",
            "https://github.com/org/repo2",
        ]
        integration = GitHubIntegrationModel(
            id=uuid4(),
            organization_id=uuid4(),
            installation_id=123,
            account_login="myorg",
            repositories=repos,
        )

        assert integration.account_login == "myorg"
        assert len(integration.repositories) == 2
        assert "https://github.com/org/repo1" in integration.repositories


class TestTicketModel:
    """Tests for TicketModel."""

    def test_ticket_model_creation(self):
        """Ticket model should be creatable with required fields."""
        org_id = uuid4()
        ticket = TicketModel(
            id=uuid4(),
            organization_id=org_id,
            jira_key="TEST-123",
            project_key="TEST",
            summary="Fix login bug",
            issue_type="Bug",
        )

        assert ticket.organization_id == org_id
        assert ticket.jira_key == "TEST-123"
        assert ticket.project_key == "TEST"
        assert ticket.summary == "Fix login bug"
        assert ticket.issue_type == "Bug"

    def test_ticket_model_with_triage_results(self):
        """Ticket model should store triage results."""
        ticket = TicketModel(
            id=uuid4(),
            organization_id=uuid4(),
            jira_key="TEST-456",
            project_key="TEST",
            summary="Add feature",
            issue_type="Story",
            triage_score=85,
            triage_recommendation="auto",
            triage_category="feature",
            triage_complexity="simple",
            triage_risk_level="low",
            automation_ready=True,
            automation_blockers=[],
        )

        assert ticket.triage_score == 85
        assert ticket.triage_recommendation == "auto"
        assert ticket.automation_ready is True
        assert ticket.automation_blockers == []

    def test_ticket_model_with_full_triage_result(self):
        """Ticket model should store full triage result JSON."""
        full_result = {
            "overall_score": 85,
            "recommendation": "auto",
            "analysis": {
                "category": "bug_fix",
                "complexity": "simple",
            },
        }
        ticket = TicketModel(
            id=uuid4(),
            organization_id=uuid4(),
            jira_key="TEST-789",
            project_key="TEST",
            summary="Bug fix",
            issue_type="Bug",
            triage_result=full_result,
        )

        assert ticket.triage_result == full_result
        assert ticket.triage_result["overall_score"] == 85


class TestAgentTaskModel:
    """Tests for AgentTaskModel."""

    def test_agent_task_model_creation(self):
        """Agent task model should be creatable with required fields."""
        org_id = uuid4()
        task = AgentTaskModel(
            id=uuid4(),
            organization_id=org_id,
            jira_key="TEST-123",
            task_type="fix_bug",
            title="Fix NPE in UserService",
            repository_url="https://github.com/org/repo",
            status="pending",
        )

        assert task.organization_id == org_id
        assert task.jira_key == "TEST-123"
        assert task.task_type == "fix_bug"
        assert task.title == "Fix NPE in UserService"
        assert task.status == "pending"

    def test_agent_task_model_with_explicit_values(self):
        """Agent task model should accept explicit values."""
        task = AgentTaskModel(
            id=uuid4(),
            organization_id=uuid4(),
            jira_key="TEST-123",
            task_type="fix_bug",
            title="Fix bug",
            repository_url="https://github.com/org/repo",
            priority="medium",
            status="pending",
            branch="main",
            base_branch="main",
            target_files=[],
            max_file_changes=10,
            max_lines_changed=500,
            require_tests=True,
            require_review=True,
            progress=0.0,
            retry_count=0,
            max_retries=3,
        )

        assert task.priority == "medium"
        assert task.status == "pending"
        assert task.branch == "main"
        assert task.base_branch == "main"
        assert task.target_files == []
        assert task.max_file_changes == 10
        assert task.max_lines_changed == 500
        assert task.require_tests is True
        assert task.require_review is True
        assert task.progress == 0.0
        assert task.retry_count == 0
        assert task.max_retries == 3

    def test_agent_task_model_with_execution_details(self):
        """Agent task model should store execution details."""
        now = datetime.now(UTC)
        task = AgentTaskModel(
            id=uuid4(),
            organization_id=uuid4(),
            jira_key="TEST-123",
            task_type="fix_bug",
            title="Fix bug",
            repository_url="https://github.com/org/repo",
            status="completed",
            agent_id="agent_abc123",
            started_at=now,
            completed_at=now,
            progress=100.0,
            pr_url="https://github.com/org/repo/pull/1",
            pr_number=1,
            files_modified=["src/file.py"],
        )

        assert task.status == "completed"
        assert task.agent_id == "agent_abc123"
        assert task.progress == 100.0
        assert task.pr_url == "https://github.com/org/repo/pull/1"
        assert task.pr_number == 1

    def test_agent_task_model_with_context(self):
        """Agent task model should store context JSON."""
        context = {
            "github_installation_id": 12345,
            "suggested_approach": "Add null check",
            "acceptance_criteria": ["Return empty for null"],
        }
        task = AgentTaskModel(
            id=uuid4(),
            organization_id=uuid4(),
            jira_key="TEST-123",
            task_type="fix_bug",
            title="Fix bug",
            repository_url="https://github.com/org/repo",
            context=context,
        )

        assert task.context == context
        assert task.context["github_installation_id"] == 12345

    def test_agent_task_model_with_logs(self):
        """Agent task model should store execution logs."""
        logs = [
            {"timestamp": "2024-01-01T00:00:00Z", "level": "info", "message": "Started"},
            {"timestamp": "2024-01-01T00:01:00Z", "level": "info", "message": "Completed"},
        ]
        task = AgentTaskModel(
            id=uuid4(),
            organization_id=uuid4(),
            jira_key="TEST-123",
            task_type="fix_bug",
            title="Fix bug",
            repository_url="https://github.com/org/repo",
            logs=logs,
            steps_completed=["Step 1", "Step 2"],
        )

        assert len(task.logs) == 2
        assert task.logs[0]["message"] == "Started"
        assert task.steps_completed == ["Step 1", "Step 2"]

    def test_agent_task_model_with_error(self):
        """Agent task model should store error information."""
        task = AgentTaskModel(
            id=uuid4(),
            organization_id=uuid4(),
            jira_key="TEST-123",
            task_type="fix_bug",
            title="Fix bug",
            repository_url="https://github.com/org/repo",
            status="failed",
            error="GitHub API rate limit exceeded",
            retry_count=3,
        )

        assert task.status == "failed"
        assert task.error == "GitHub API rate limit exceeded"
        assert task.retry_count == 3
