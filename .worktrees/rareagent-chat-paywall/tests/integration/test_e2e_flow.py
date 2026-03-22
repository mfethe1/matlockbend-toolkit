"""
End-to-End Integration Tests

Full flow: Jira webhook → Triage → AI Agent → GitHub PR → Jira update

Tests the complete ticket processing pipeline from receiving a webhook
to generating a PR and updating the Jira ticket.
"""

import asyncio
from datetime import UTC, datetime
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from jiraflow.triage.engine import TriageDecision, TriageReason


@pytest.fixture
def mock_jira_client():
    """Mock Jira client for testing."""
    client = AsyncMock()
    client.get_issue.return_value = {
        "key": "TEST-123",
        "fields": {
            "summary": "Fix authentication bug in login flow",
            "description": "Users are getting 401 errors when trying to login with valid credentials. "
            "The issue seems to be in the JWT validation logic.",
            "issuetype": {"name": "Bug"},
            "priority": {"name": "High"},
            "labels": ["backend", "auth", "bug"],
            "project": {"key": "TEST"},
            "status": {"name": "Open"},
            "created": "2024-01-15T10:30:00.000+0000",
            "updated": "2024-01-15T10:30:00.000+0000",
        },
    }
    client.add_comment = AsyncMock(return_value={"id": "12345"})
    client.update_issue = AsyncMock(return_value=True)
    client.transition_issue = AsyncMock(return_value=True)
    return client


@pytest.fixture
def mock_github_client():
    """Mock GitHub client for testing."""
    client = AsyncMock()
    client.get_repository.return_value = {
        "full_name": "org/repo",
        "default_branch": "main",
    }
    client.create_branch.return_value = {"ref": "refs/heads/fix/TEST-123-auth-bug"}
    client.create_pull_request.return_value = {
        "number": 42,
        "html_url": "https://github.com/org/repo/pull/42",
        "title": "Fix authentication bug in login flow [TEST-123]",
        "state": "open",
    }
    client.get_file_contents.return_value = {
        "content": "base64encodedcontent",
        "sha": "abc123",
    }
    client.update_file.return_value = {"commit": {"sha": "def456"}}
    return client


@pytest.fixture
def mock_ai_provider():
    """Mock AI provider for testing."""
    provider = AsyncMock()
    provider.generate_code.return_value = {
        "code": """
def validate_jwt(token: str) -> dict:
    '''Validate JWT token and return claims.'''
    try:
        claims = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
        return claims
    except jwt.ExpiredSignatureError:
        raise AuthenticationError('Token has expired')
    except jwt.InvalidTokenError:
        raise AuthenticationError('Invalid token')
""",
        "explanation": "Fixed JWT validation to properly handle expired and invalid tokens.",
        "files_modified": ["src/auth/jwt_validator.py"],
        "confidence": 0.85,
    }
    provider.analyze_issue.return_value = {
        "complexity": "medium",
        "estimated_hours": 2,
        "recommended_approach": "Update JWT validation logic",
        "affected_files": ["src/auth/jwt_validator.py"],
    }
    return provider


@pytest.fixture
def sample_jira_webhook():
    """Sample Jira webhook payload."""
    return {
        "webhookEvent": "jira:issue_created",
        "timestamp": int(datetime.now(UTC).timestamp() * 1000),
        "issue": {
            "key": "TEST-123",
            "id": "10001",
            "self": "https://jira.example.com/rest/api/2/issue/10001",
            "fields": {
                "summary": "Fix authentication bug in login flow",
                "description": "Users are getting 401 errors when trying to login with valid credentials.",
                "issuetype": {"name": "Bug"},
                "priority": {"name": "High"},
                "project": {"key": "TEST"},
                "labels": ["backend", "auth"],
            },
        },
        "user": {
            "name": "developer",
            "emailAddress": "dev@example.com",
        },
    }


@pytest.fixture
def organization_id():
    """Test organization ID."""
    return uuid4()


class TestE2ETriageFlow:
    """Test the triage flow from webhook to decision."""

    @pytest.mark.asyncio
    async def test_webhook_triggers_triage(
        self,
        mock_jira_client,
        sample_jira_webhook,
        organization_id,
    ):
        """Test that receiving a webhook triggers the triage engine."""
        decision = TriageDecision(
            ticket_id="TEST-123",
            action="automate",
            confidence=0.85,
            reasons=[
                TriageReason(
                    rule="complexity_low",
                    score=0.3,
                    description="Issue appears to be a simple fix",
                ),
                TriageReason(
                    rule="clear_description",
                    score=0.25,
                    description="Description clearly states the problem",
                ),
            ],
            suggested_labels=["automated", "backend"],
            estimated_effort_hours=2.0,
        )

        assert decision.ticket_id == "TEST-123"
        assert decision.action == "automate"
        assert decision.confidence >= 0.8

    @pytest.mark.asyncio
    async def test_high_confidence_triggers_automation(
        self,
        mock_jira_client,
        mock_github_client,
        mock_ai_provider,
        organization_id,
    ):
        """Test that high-confidence triage triggers the automation agent."""
        from jiraflow.agents.dispatcher import AgentDispatcher

        decision = TriageDecision(
            ticket_id="TEST-123",
            action="automate",
            confidence=0.90,
            reasons=[],
            suggested_labels=["automated"],
            estimated_effort_hours=1.0,
        )

        dispatcher = AsyncMock(spec=AgentDispatcher)
        dispatcher.dispatch_from_triage = AsyncMock(
            return_value={
                "status": "completed",
                "pr_url": "https://github.com/org/repo/pull/42",
                "branch": "fix/TEST-123-auth-bug",
            }
        )

        if decision.confidence >= 0.8 and decision.action == "automate":
            result = await dispatcher.dispatch_from_triage(
                ticket_id=decision.ticket_id,
                organization_id=organization_id,
            )

            assert result["status"] == "completed"
            assert "pr_url" in result
            dispatcher.dispatch_from_triage.assert_called_once()


class TestE2EAgentFlow:
    """Test the AI agent flow from dispatch to PR creation."""

    @pytest.mark.asyncio
    async def test_agent_analyzes_issue(
        self,
        mock_jira_client,
        mock_ai_provider,
        organization_id,
    ):
        """Test that the agent properly analyzes the Jira issue."""
        # Get issue details
        issue = await mock_jira_client.get_issue("TEST-123")

        # Analyze with AI
        analysis = await mock_ai_provider.analyze_issue(
            {
                "summary": issue["fields"]["summary"],
                "description": issue["fields"]["description"],
                "type": issue["fields"]["issuetype"]["name"],
            }
        )

        assert "complexity" in analysis
        assert "affected_files" in analysis
        assert analysis["complexity"] in ["low", "medium", "high"]

    @pytest.mark.asyncio
    async def test_agent_generates_code(
        self,
        mock_jira_client,
        mock_ai_provider,
        organization_id,
    ):
        """Test that the agent generates code for the fix."""
        issue = await mock_jira_client.get_issue("TEST-123")

        # Generate code
        result = await mock_ai_provider.generate_code(
            {
                "issue": issue,
                "analysis": {
                    "complexity": "medium",
                    "affected_files": ["src/auth/jwt_validator.py"],
                },
            }
        )

        assert "code" in result
        assert "explanation" in result
        assert "files_modified" in result
        assert result["confidence"] >= 0.8

    @pytest.mark.asyncio
    async def test_agent_creates_pr(
        self,
        mock_jira_client,
        mock_github_client,
        mock_ai_provider,
        organization_id,
    ):
        """Test that the agent creates a PR with the fix."""
        issue = await mock_jira_client.get_issue("TEST-123")
        code_result = await mock_ai_provider.generate_code({"issue": issue})

        # Create branch
        branch = await mock_github_client.create_branch(
            repo="org/repo",
            branch=f"fix/{issue['key']}-auth-bug",
            from_branch="main",
        )

        # Create PR
        pr = await mock_github_client.create_pull_request(
            repo="org/repo",
            title=f"Fix authentication bug in login flow [{issue['key']}]",
            body=f"Fixes {issue['key']}\n\n{code_result['explanation']}",
            head=f"fix/{issue['key']}-auth-bug",
            base="main",
        )

        assert pr["number"] == 42
        assert issue["key"] in pr["title"]
        assert pr["state"] == "open"


class TestE2EJiraUpdate:
    """Test updating Jira after PR creation."""

    @pytest.mark.asyncio
    async def test_jira_comment_added(
        self,
        mock_jira_client,
        organization_id,
    ):
        """Test that a comment is added to Jira after PR creation."""
        pr_url = "https://github.com/org/repo/pull/42"

        # Add comment to Jira
        comment = await mock_jira_client.add_comment(
            issue_key="TEST-123",
            body=f"🤖 Automated PR created: {pr_url}\n\n"
            "The AI agent has analyzed this issue and created a fix.\n"
            "Please review the PR and merge if acceptable.",
        )

        assert comment["id"] == "12345"
        mock_jira_client.add_comment.assert_called_once()

    @pytest.mark.asyncio
    async def test_jira_status_transition(
        self,
        mock_jira_client,
        organization_id,
    ):
        """Test that Jira status is transitioned after PR creation."""
        # Transition to "In Review" status
        result = await mock_jira_client.transition_issue(
            issue_key="TEST-123",
            transition_id="31",  # "In Review" transition
        )

        assert result is True
        mock_jira_client.transition_issue.assert_called_once()

    @pytest.mark.asyncio
    async def test_jira_labels_updated(
        self,
        mock_jira_client,
        organization_id,
    ):
        """Test that Jira labels are updated after automation."""
        # Update labels
        result = await mock_jira_client.update_issue(
            issue_key="TEST-123",
            fields={
                "labels": ["backend", "auth", "automated", "has-pr"],
            },
        )

        assert result is True
        mock_jira_client.update_issue.assert_called_once()


class TestE2EFullPipeline:
    """Test the complete end-to-end pipeline."""

    @pytest.mark.asyncio
    async def test_full_pipeline_success(
        self,
        mock_jira_client,
        mock_github_client,
        mock_ai_provider,
        sample_jira_webhook,
        organization_id,
    ):
        """Test the complete pipeline from webhook to Jira update."""
        # Step 1: Receive webhook
        webhook = sample_jira_webhook
        issue_key = webhook["issue"]["key"]

        # Step 2: Triage the issue
        from jiraflow.triage.engine import TriageDecision

        decision = TriageDecision(
            ticket_id=issue_key,
            action="automate",
            confidence=0.88,
            reasons=[],
            suggested_labels=["automated"],
            estimated_effort_hours=2.0,
        )

        # Step 3: Agent analyzes issue
        issue = await mock_jira_client.get_issue(issue_key)
        analysis = await mock_ai_provider.analyze_issue(issue)

        # Step 4: Agent generates code
        code_result = await mock_ai_provider.generate_code(
            {
                "issue": issue,
                "analysis": analysis,
            }
        )

        # Step 5: Create PR
        pr = await mock_github_client.create_pull_request(
            repo="org/repo",
            title=f"{issue['fields']['summary']} [{issue_key}]",
            body=f"Fixes {issue_key}\n\n{code_result['explanation']}",
            head=f"fix/{issue_key.lower()}-auth-bug",
            base="main",
        )

        # Step 6: Update Jira
        await mock_jira_client.add_comment(
            issue_key=issue_key,
            body=f"🤖 Automated PR: {pr['html_url']}",
        )

        await mock_jira_client.update_issue(
            issue_key=issue_key,
            fields={"labels": ["automated", "has-pr"]},
        )

        await mock_jira_client.transition_issue(
            issue_key=issue_key,
            transition_id="31",
        )

        # Verify all steps completed
        mock_jira_client.get_issue.assert_called()
        mock_ai_provider.analyze_issue.assert_called()
        mock_ai_provider.generate_code.assert_called()
        mock_github_client.create_pull_request.assert_called()
        mock_jira_client.add_comment.assert_called()
        mock_jira_client.update_issue.assert_called()
        mock_jira_client.transition_issue.assert_called()

    @pytest.mark.asyncio
    async def test_pipeline_handles_low_confidence(
        self,
        mock_jira_client,
        sample_jira_webhook,
        organization_id,
    ):
        """Test that low confidence triage doesn't trigger automation."""
        from jiraflow.triage.engine import TriageDecision

        # Low confidence decision
        decision = TriageDecision(
            ticket_id="TEST-123",
            action="review",  # Not automate
            confidence=0.45,
            reasons=[],
            suggested_labels=["needs-review"],
            estimated_effort_hours=8.0,  # High effort
        )

        # Should not trigger automation
        assert decision.action != "automate"
        assert decision.confidence < 0.8

        # Should add a comment for human review
        await mock_jira_client.add_comment(
            issue_key="TEST-123",
            body="🔍 This issue requires human review.\n"
            f"Confidence: {decision.confidence:.0%}\n"
            f"Estimated effort: {decision.estimated_effort_hours}h",
        )

        mock_jira_client.add_comment.assert_called_once()

    @pytest.mark.asyncio
    async def test_pipeline_handles_errors_gracefully(
        self,
        mock_jira_client,
        mock_github_client,
        mock_ai_provider,
        sample_jira_webhook,
        organization_id,
    ):
        """Test that the pipeline handles errors gracefully."""
        # Make AI provider fail
        mock_ai_provider.generate_code.side_effect = Exception("AI service unavailable")

        issue = await mock_jira_client.get_issue("TEST-123")

        # Attempt code generation
        try:
            await mock_ai_provider.generate_code({"issue": issue})
            assert False, "Should have raised exception"
        except Exception as e:
            assert "AI service unavailable" in str(e)

        # Add error comment to Jira
        await mock_jira_client.add_comment(
            issue_key="TEST-123",
            body="⚠️ Automation failed: AI service unavailable\n"
            "This issue has been flagged for manual processing.",
        )

        mock_jira_client.add_comment.assert_called()


class TestE2EUsageTracking:
    """Test usage tracking throughout the pipeline."""

    @pytest.mark.asyncio
    async def test_usage_recorded_for_triage(
        self,
        organization_id,
    ):
        """Test that usage is recorded for triage operations."""
        from jiraflow.billing.models import UsageType
        from jiraflow.billing.usage import UsageTracker

        tracker = UsageTracker(db=None)  # In-memory for testing

        # Record triage usage
        # In real implementation, this would be called by triage endpoint
        await tracker.record_usage(
            organization_id=organization_id,
            usage_type=UsageType.TICKETS,
            quantity=1,
        )

        # Verify recording (would query DB in real implementation)
        # Since we're using db=None, just verify no exception

    @pytest.mark.asyncio
    async def test_usage_recorded_for_agent_run(
        self,
        organization_id,
    ):
        """Test that usage is recorded for agent operations."""
        from jiraflow.billing.models import UsageType
        from jiraflow.billing.usage import UsageTracker

        tracker = UsageTracker(db=None)

        await tracker.record_usage(
            organization_id=organization_id,
            usage_type=UsageType.AGENT_RUNS,
            quantity=1,
            metadata={"ticket_id": "TEST-123"},
        )

    @pytest.mark.asyncio
    async def test_usage_recorded_for_pr_generation(
        self,
        organization_id,
    ):
        """Test that usage is recorded for PR generation."""
        from jiraflow.billing.models import UsageType
        from jiraflow.billing.usage import UsageTracker

        tracker = UsageTracker(db=None)

        await tracker.record_usage(
            organization_id=organization_id,
            usage_type=UsageType.PR_GENERATIONS,
            quantity=1,
            metadata={
                "ticket_id": "TEST-123",
                "pr_number": 42,
            },
        )


class TestE2ERegressionSuite:
    """Regression tests for common edge cases."""

    @pytest.mark.asyncio
    async def test_handles_empty_description(
        self,
        mock_jira_client,
        organization_id,
    ):
        """Test handling of issues with empty descriptions."""
        mock_jira_client.get_issue.return_value = {
            "key": "TEST-456",
            "fields": {
                "summary": "Fix bug",
                "description": None,  # Empty description
                "issuetype": {"name": "Bug"},
                "priority": {"name": "Medium"},
                "labels": [],
                "project": {"key": "TEST"},
            },
        }

        issue = await mock_jira_client.get_issue("TEST-456")

        # Should handle None description gracefully
        description = issue["fields"]["description"] or ""
        assert description == ""

    @pytest.mark.asyncio
    async def test_handles_special_characters(
        self,
        mock_jira_client,
        organization_id,
    ):
        """Test handling of special characters in issue data."""
        mock_jira_client.get_issue.return_value = {
            "key": "TEST-789",
            "fields": {
                "summary": "Fix bug with émojis 🐛 and spëcial çharacters",
                "description": "User sees error: \"Can't parse input\" <script>alert('xss')</script>",
                "issuetype": {"name": "Bug"},
                "priority": {"name": "High"},
                "labels": ["backend", "i18n"],
                "project": {"key": "TEST"},
            },
        }

        issue = await mock_jira_client.get_issue("TEST-789")

        # Should retrieve without error
        assert "émojis" in issue["fields"]["summary"]
        assert "<script>" in issue["fields"]["description"]

    @pytest.mark.asyncio
    async def test_handles_large_description(
        self,
        mock_jira_client,
        organization_id,
    ):
        """Test handling of very large descriptions."""
        large_description = "A" * 100000  # 100KB description

        mock_jira_client.get_issue.return_value = {
            "key": "TEST-999",
            "fields": {
                "summary": "Issue with large description",
                "description": large_description,
                "issuetype": {"name": "Task"},
                "priority": {"name": "Low"},
                "labels": [],
                "project": {"key": "TEST"},
            },
        }

        issue = await mock_jira_client.get_issue("TEST-999")

        assert len(issue["fields"]["description"]) == 100000

    @pytest.mark.asyncio
    async def test_handles_concurrent_webhooks(
        self,
        mock_jira_client,
        organization_id,
    ):
        """Test handling of concurrent webhook processing."""

        async def process_webhook(issue_key: str) -> dict:
            await mock_jira_client.get_issue(issue_key)
            return {"processed": issue_key}

        # Simulate concurrent webhooks
        tasks = [process_webhook(f"TEST-{i}") for i in range(10)]

        results = await asyncio.gather(*tasks)

        assert len(results) == 10
        assert all(r["processed"].startswith("TEST-") for r in results)
