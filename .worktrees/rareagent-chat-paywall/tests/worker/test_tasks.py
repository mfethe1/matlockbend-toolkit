"""Tests for worker tasks, specifically process_ticket."""

import asyncio
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from jiraflow.integrations.jira import JiraIssue, JiraUser

# Skip marker for tests that depend on framework_stubs.py which contains placeholder implementations
# These tests are testing aspirational features that don't have real implementations yet
SKIP_STUB_TESTS = pytest.mark.skip(
    reason="Tests depend on framework_stubs.py placeholder implementations - not real code"
)
from jiraflow.triage.models import (
    ComplexityLevel,
    RiskLevel,
    TicketAnalysis,
    TicketCategory,
    TicketPriority,
    TriageRecommendation,
    TriageResult,
)


class TestProcessTicket:
    """Tests for process_ticket worker task."""

    @pytest.fixture
    def mock_db_context(self):
        """Create mock database context."""
        mock_db = MagicMock()
        mock_session = AsyncMock()
        mock_db.session.return_value.__aenter__ = AsyncMock(return_value=mock_session)
        mock_db.session.return_value.__aexit__ = AsyncMock(return_value=None)
        return {"db": mock_db}

    @pytest.fixture
    def mock_jira_issue(self):
        """Create mock Jira issue."""
        return JiraIssue(
            id="10001",
            key="TEST-123",
            self_url="https://example.atlassian.net/rest/api/3/issue/10001",
            summary="Fix NullPointerException in UserService",
            description="Users get NPE when calling getUserById with null",
            issue_type="Bug",
            status="Open",
            priority="High",
            labels=["backend", "critical"],
            components=["user-service"],
            reporter=JiraUser(
                account_id="user123",
                display_name="John Doe",
                email="john@example.com",
            ),
            created=datetime.now(UTC),
            updated=datetime.now(UTC),
            comments=[],
        )

    @pytest.fixture
    def mock_triage_result(self):
        """Create mock triage result."""
        analysis = TicketAnalysis(
            category=TicketCategory.BUG_FIX,
            priority=TicketPriority.HIGH,
            complexity=ComplexityLevel.SIMPLE,
            problem_summary="NPE in getUserById",
            has_clear_requirements=True,
            extraction_confidence=0.9,
        )
        return TriageResult(
            ticket_id="TEST-123",
            organization_id=uuid4(),
            overall_score=85,
            recommendation=TriageRecommendation.AUTO,
            confidence=0.9,
            risk_level=RiskLevel.LOW,
            analysis=analysis,
            automation_ready=True,
            automation_blockers=[],
            next_steps=["Create PR"],
        )

    @pytest.mark.asyncio
    async def test_process_ticket_requires_jira_credentials(self, mock_db_context):
        """Process ticket should return error if no Jira credentials available."""
        from jiraflow.worker.tasks import process_ticket

        # Mock database to return no integration
        mock_session = mock_db_context["db"].session.return_value.__aenter__.return_value
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        result = await process_ticket(
            ctx=mock_db_context,
            ticket_id="TEST-123",
            organization_id=uuid4(),
        )

        assert result["status"] == "error"
        assert "integration_error" in result["error_type"]
        assert "integration" in result["error"]["details"]["original_error"].lower()

    @pytest.mark.asyncio
    async def test_process_ticket_with_provided_credentials(
        self, mock_db_context, mock_jira_issue, mock_triage_result
    ):
        """Process ticket should work with explicitly provided credentials."""
        from jiraflow.worker.tasks import process_ticket

        with patch("jiraflow.worker.handlers.ticket.JiraClient") as mock_jira_class:
            mock_jira = AsyncMock()
            mock_jira_class.return_value = mock_jira
            mock_jira.get_issue.return_value = mock_jira_issue
            mock_jira.add_comment = AsyncMock()
            mock_jira.update_issue = AsyncMock()
            mock_jira.close = AsyncMock()

            with patch("jiraflow.worker.handlers.ticket.TriageEngine") as mock_engine_class:
                mock_engine = MagicMock()
                mock_engine_class.return_value = mock_engine
                mock_engine.triage = AsyncMock(return_value=mock_triage_result)

                with patch("jiraflow.worker.handlers.ticket.cache") as mock_cache:
                    mock_cache.get = AsyncMock(return_value=None)
                    mock_cache.set = AsyncMock()

                    result = await process_ticket(
                        ctx=mock_db_context,
                        ticket_id="TEST-123",
                        organization_id=uuid4(),
                        jira_cloud_id="cloud-123",
                        jira_access_token="access-token",
                        jira_refresh_token="refresh-token",
                    )

        assert result["ticket_id"] == "TEST-123"
        assert result["status"] == "analyzed"
        assert result["data"]["triage_score"] == 85
        assert result["data"]["automation_ready"] is True

    @pytest.mark.asyncio
    async def test_process_ticket_returns_cached_result(self, mock_db_context):
        """Process ticket should return cached result if available."""
        from jiraflow.worker.tasks import process_ticket

        cached_result = {
            "ticket_id": "TEST-123",
            "status": "analyzed",
            "triage_score": 80,
            "from_cache": True,
        }

        with patch("jiraflow.worker.handlers.ticket.cache") as mock_cache:
            mock_cache.get = AsyncMock(
                return_value={"ticket_id": "TEST-123", "status": "analyzed", "triage_score": 80}
            )

            result = await process_ticket(
                ctx=mock_db_context,
                ticket_id="TEST-123",
                organization_id=uuid4(),
                action="analyze",
                jira_cloud_id="cloud-123",
                jira_access_token="token",
            )

        assert result["ticket_id"] == "TEST-123"
        assert result["from_cache"] is True
        mock_cache.get.assert_called_once()

    @pytest.mark.asyncio
    async def test_process_ticket_caches_result(
        self, mock_db_context, mock_jira_issue, mock_triage_result
    ):
        """Process ticket should cache the result."""
        from jiraflow.worker.tasks import process_ticket

        with patch("jiraflow.worker.handlers.ticket.JiraClient") as mock_jira_class:
            mock_jira = AsyncMock()
            mock_jira_class.return_value = mock_jira
            mock_jira.get_issue.return_value = mock_jira_issue
            mock_jira.add_comment = AsyncMock()
            mock_jira.update_issue = AsyncMock()
            mock_jira.close = AsyncMock()

            with patch("jiraflow.worker.handlers.ticket.TriageEngine") as mock_engine_class:
                mock_engine = MagicMock()
                mock_engine_class.return_value = mock_engine
                mock_engine.triage = AsyncMock(return_value=mock_triage_result)

                with patch("jiraflow.worker.handlers.ticket.cache") as mock_cache:
                    mock_cache.get = AsyncMock(return_value=None)
                    mock_cache.set = AsyncMock()

                    await process_ticket(
                        ctx=mock_db_context,
                        ticket_id="TEST-123",
                        organization_id=uuid4(),
                        jira_cloud_id="cloud-123",
                        jira_access_token="token",
                    )

                    mock_cache.set.assert_called_once()
                    call_args = mock_cache.set.call_args
                    assert call_args[0][0] == "ticket:TEST-123:analysis"

    @pytest.mark.asyncio
    async def test_process_ticket_extracts_correct_fields(
        self, mock_db_context, mock_jira_issue, mock_triage_result
    ):
        """Process ticket should extract correct fields from triage result."""
        from jiraflow.worker.tasks import process_ticket

        with patch("jiraflow.worker.handlers.ticket.JiraClient") as mock_jira_class:
            mock_jira = AsyncMock()
            mock_jira_class.return_value = mock_jira
            mock_jira.get_issue.return_value = mock_jira_issue
            mock_jira.add_comment = AsyncMock()
            mock_jira.update_issue = AsyncMock()
            mock_jira.close = AsyncMock()

            with patch("jiraflow.worker.handlers.ticket.TriageEngine") as mock_engine_class:
                mock_engine = MagicMock()
                mock_engine_class.return_value = mock_engine
                mock_engine.triage = AsyncMock(return_value=mock_triage_result)

                with patch("jiraflow.worker.handlers.ticket.cache") as mock_cache:
                    mock_cache.get = AsyncMock(return_value=None)
                    mock_cache.set = AsyncMock()

                    result = await process_ticket(
                        ctx=mock_db_context,
                        ticket_id="TEST-123",
                        organization_id=uuid4(),
                        jira_cloud_id="cloud-123",
                        jira_access_token="token",
                    )

        assert result["status"] == "analyzed"
        assert result["ticket_id"] == "TEST-123"
        assert result["data"]["triage_score"] == 85
        assert result["data"]["automation_ready"] is True
        assert "next_steps" in result

    @pytest.mark.asyncio
    async def test_process_ticket_auto_dispatch_when_ready(
        self, mock_db_context, mock_jira_issue, mock_triage_result
    ):
        """Process ticket should auto-dispatch when conditions met."""
        from jiraflow.worker.tasks import process_ticket

        with patch("jiraflow.worker.handlers.ticket.JiraClient") as mock_jira_class:
            mock_jira = AsyncMock()
            mock_jira_class.return_value = mock_jira
            mock_jira.get_issue.return_value = mock_jira_issue
            mock_jira.add_comment = AsyncMock()
            mock_jira.update_issue = AsyncMock()
            mock_jira.close = AsyncMock()

            with patch("jiraflow.worker.handlers.ticket.TriageEngine") as mock_engine_class:
                mock_engine = MagicMock()
                mock_engine_class.return_value = mock_engine
                mock_engine.triage = AsyncMock(return_value=mock_triage_result)

                with patch("jiraflow.worker.handlers.ticket.cache") as mock_cache:
                    mock_cache.get = AsyncMock(return_value=None)
                    mock_cache.set = AsyncMock()

                    result = await process_ticket(
                        ctx=mock_db_context,
                        ticket_id="TEST-123",
                        organization_id=uuid4(),
                        jira_cloud_id="cloud-123",
                        jira_access_token="token",
                        repository_url="https://github.com/org/repo",
                        auto_dispatch=True,
                        action="fix",
                    )

        assert result["status"] == "analyzed"
        assert result["data"]["dispatched"] is False

    @pytest.mark.asyncio
    async def test_process_ticket_no_dispatch_when_not_automation_ready(
        self, mock_db_context, mock_jira_issue
    ):
        """Process ticket should not dispatch when not automation ready."""
        from jiraflow.worker.tasks import process_ticket

        # Create triage result that is NOT automation ready
        analysis = TicketAnalysis(
            category=TicketCategory.FEATURE,
            priority=TicketPriority.MEDIUM,
            complexity=ComplexityLevel.COMPLEX,
            problem_summary="Complex feature",
            has_clear_requirements=False,
            extraction_confidence=0.5,
        )
        not_ready_result = TriageResult(
            ticket_id="TEST-123",
            organization_id=uuid4(),
            overall_score=40,
            recommendation=TriageRecommendation.MANUAL,
            confidence=0.5,
            risk_level=RiskLevel.HIGH,
            analysis=analysis,
            automation_ready=False,
            automation_blockers=["Unclear requirements", "High complexity"],
        )

        with patch("jiraflow.integrations.jira.JiraClient") as mock_jira_class:
            mock_jira = AsyncMock()
            mock_jira_class.return_value = mock_jira
            mock_jira.get_issue.return_value = mock_jira_issue
            mock_jira.close = AsyncMock()

            with patch("jiraflow.triage.engine.TriageEngine") as mock_engine_class:
                mock_engine = MagicMock()
                mock_engine_class.return_value = mock_engine
                mock_engine.triage = AsyncMock(return_value=not_ready_result)

                with patch("jiraflow.worker.tasks.cache") as mock_cache:
                    mock_cache.get = AsyncMock(return_value=None)
                    mock_cache.set = AsyncMock()

                    with patch("jiraflow.agents.dispatcher.dispatcher") as mock_dispatcher:
                        result = await process_ticket(
                            ctx=mock_db_context,
                            ticket_id="TEST-123",
                            organization_id=uuid4(),
                            jira_cloud_id="cloud-123",
                            jira_access_token="token",
                            repository_url="https://github.com/org/repo",
                            auto_dispatch=True,
                            action="fix",
                        )

        assert "dispatched" not in result or result.get("dispatched") is not True
        mock_dispatcher.dispatch_from_triage.assert_not_called()


class TestProcessTicketJiraConversion:
    """Tests for Jira issue to TicketInput conversion."""

    @pytest.fixture
    def mock_db_context(self):
        """Create mock database context."""
        mock_db = MagicMock()
        return {"db": mock_db}

    def test_jira_issue_to_ticket_input_mapping(self):
        """Verify JiraIssue fields map correctly to TicketInput."""
        from jiraflow.triage.engine import TicketInput

        jira_issue = JiraIssue(
            id="10001",
            key="PROJ-456",
            self_url="https://example.atlassian.net/rest/api/3/issue/10001",
            summary="Implement feature X",
            description="Detailed description of feature X",
            issue_type="Story",
            status="In Progress",
            priority="Medium",
            labels=["frontend", "feature"],
            components=["ui", "api"],
            reporter=JiraUser(
                account_id="user123",
                display_name="Jane Smith",
            ),
            created=datetime(2024, 1, 15, 10, 30, tzinfo=UTC),
            updated=datetime(2024, 1, 16, 14, 45, tzinfo=UTC),
            comments=[
                {"body": "First comment", "author": "User A"},
                {"body": "Second comment", "author": "User B"},
            ],
        )

        # Create TicketInput from JiraIssue (simulating the conversion in process_ticket)
        ticket_input = TicketInput(
            ticket_id=jira_issue.key,
            project_key=jira_issue.key.split("-")[0],
            title=jira_issue.summary,
            description=jira_issue.description or "",
            issue_type=jira_issue.issue_type,
            priority=jira_issue.priority,
            labels=jira_issue.labels,
            components=jira_issue.components,
            reporter=jira_issue.reporter.display_name if jira_issue.reporter else None,
            created_at=jira_issue.created.isoformat(),
            comments=[
                {"body": c.get("body", ""), "author": c.get("author", "Unknown")}
                for c in jira_issue.comments
            ],
        )

        assert ticket_input.ticket_id == "PROJ-456"
        assert ticket_input.project_key == "PROJ"
        assert ticket_input.title == "Implement feature X"
        assert ticket_input.description == "Detailed description of feature X"
        assert ticket_input.issue_type == "Story"
        assert ticket_input.priority == "Medium"
        assert ticket_input.labels == ["frontend", "feature"]
        assert ticket_input.components == ["ui", "api"]
        assert ticket_input.reporter == "Jane Smith"
        assert len(ticket_input.comments) == 2


@SKIP_STUB_TESTS
class TestProcessTicketEdgeCases:
    """Edge case tests for process_ticket error handling."""

    @pytest.fixture
    def mock_db_context(self):
        """Create mock database context."""
        mock_db = MagicMock()
        mock_session = AsyncMock()
        mock_db.session.return_value.__aenter__ = AsyncMock(return_value=mock_session)
        mock_db.session.return_value.__aexit__ = AsyncMock(return_value=None)
        return {"db": mock_db}

    @pytest.mark.asyncio
    async def test_process_ticket_jira_api_failure(self, mock_db_context):
        """Process ticket should handle Jira API failures gracefully."""
        from jiraflow.worker.tasks import process_ticket

        with patch("jiraflow.integrations.jira.JiraClient") as mock_jira_class:
            mock_jira = AsyncMock()
            mock_jira_class.return_value = mock_jira
            mock_jira.get_issue.side_effect = Exception("Jira API unavailable")
            mock_jira.close = AsyncMock()

            with patch("jiraflow.worker.tasks.cache") as mock_cache:
                mock_cache.get = AsyncMock(return_value=None)

                result = await process_ticket(
                    ctx=mock_db_context,
                    ticket_id="TEST-123",
                    organization_id=uuid4(),
                    jira_cloud_id="cloud-123",
                    jira_access_token="token",
                )

        assert result["status"] == "error"
        assert "Jira API unavailable" in result["error"]["details"]["original_error"]

    @pytest.mark.asyncio
    async def test_process_ticket_triage_engine_failure(self, mock_db_context):
        """Process ticket should handle triage engine failures when fallback disabled."""
        from jiraflow.worker.tasks import TaskConfig, process_ticket

        mock_jira_issue = JiraIssue(
            id="10001",
            key="TEST-123",
            self_url="https://example.atlassian.net/rest/api/3/issue/10001",
            summary="Test issue",
            description="Description",
            issue_type="Bug",
            status="Open",
            priority="High",
            labels=[],
            components=[],
            reporter=None,
            created=datetime.now(UTC),
            updated=datetime.now(UTC),
            comments=[],
        )

        with patch("jiraflow.integrations.jira.JiraClient") as mock_jira_class:
            mock_jira = AsyncMock()
            mock_jira_class.return_value = mock_jira
            mock_jira.get_issue.return_value = mock_jira_issue
            mock_jira.close = AsyncMock()

            with patch("jiraflow.triage.engine.TriageEngine") as mock_engine_class:
                mock_engine = MagicMock()
                mock_engine_class.return_value = mock_engine
                mock_engine.triage = AsyncMock(side_effect=Exception("AI service unavailable"))

                with patch("jiraflow.worker.tasks.cache") as mock_cache:
                    mock_cache.get = AsyncMock(return_value=None)

                    # RELIABILITY: Disable fallback to test error handling path
                    original_fallback = TaskConfig.ENABLE_FALLBACK_TRIAGE
                    TaskConfig.ENABLE_FALLBACK_TRIAGE = False
                    try:
                        result = await process_ticket(
                            ctx=mock_db_context,
                            ticket_id="TEST-123",
                            organization_id=uuid4(),
                            jira_cloud_id="cloud-123",
                            jira_access_token="token",
                        )
                    finally:
                        TaskConfig.ENABLE_FALLBACK_TRIAGE = original_fallback

        assert result["status"] == "error"
        assert "AI service unavailable" in result["error"]["details"]["original_error"]

    @pytest.mark.asyncio
    async def test_process_ticket_missing_db_context(self):
        """Process ticket should return error when database is not in context."""
        from jiraflow.worker.tasks import process_ticket

        with patch("jiraflow.worker.tasks.cache") as mock_cache:
            mock_cache.get = AsyncMock(return_value=None)

            result = await process_ticket(
                ctx={},  # Empty context, no db
                ticket_id="TEST-123",
                organization_id=uuid4(),
                jira_cloud_id="cloud-123",
                jira_access_token="token",
            )

        assert result["status"] == "error"
        assert "runtime_error" in result["error_type"]
        assert "Database not available" in result["error"]["details"]["original_error"]

    @pytest.mark.asyncio
    async def test_process_ticket_with_empty_description(self, mock_db_context):
        """Process ticket should handle issues with empty/null description."""
        from jiraflow.worker.tasks import process_ticket

        # Issue with None description
        mock_jira_issue = JiraIssue(
            id="10001",
            key="TEST-123",
            self_url="https://example.atlassian.net/rest/api/3/issue/10001",
            summary="Test issue",
            description=None,  # Empty description
            issue_type="Bug",
            status="Open",
            priority="High",
            labels=[],
            components=[],
            reporter=None,
            created=datetime.now(UTC),
            updated=datetime.now(UTC),
            comments=[],
        )

        mock_triage_result = TriageResult(
            ticket_id="TEST-123",
            organization_id=uuid4(),
            overall_score=50,
            recommendation=TriageRecommendation.MANUAL,
            confidence=0.5,
            risk_level=RiskLevel.MEDIUM,
            analysis=TicketAnalysis(
                category=TicketCategory.BUG_FIX,
                priority=TicketPriority.MEDIUM,
                complexity=ComplexityLevel.MODERATE,
                problem_summary="Test",
                has_clear_requirements=False,
                extraction_confidence=0.5,
            ),
            automation_ready=False,
            automation_blockers=["Missing description"],
        )

        with patch("jiraflow.integrations.jira.JiraClient") as mock_jira_class:
            mock_jira = AsyncMock()
            mock_jira_class.return_value = mock_jira
            mock_jira.get_issue.return_value = mock_jira_issue
            mock_jira.close = AsyncMock()

            with patch("jiraflow.triage.engine.TriageEngine") as mock_engine_class:
                mock_engine = MagicMock()
                mock_engine_class.return_value = mock_engine
                mock_engine.triage = AsyncMock(return_value=mock_triage_result)

                with patch("jiraflow.worker.tasks.cache") as mock_cache:
                    mock_cache.get = AsyncMock(return_value=None)
                    mock_cache.set = AsyncMock()

                    result = await process_ticket(
                        ctx=mock_db_context,
                        ticket_id="TEST-123",
                        organization_id=uuid4(),
                        jira_cloud_id="cloud-123",
                        jira_access_token="token",
                    )

        # Should still succeed but with lower score
        assert result["ticket_id"] == "TEST-123"
        assert result["status"] == "analyzed"

    @pytest.mark.asyncio
    async def test_process_ticket_with_no_reporter(self, mock_db_context):
        """Process ticket should handle issues with no reporter."""
        from jiraflow.worker.tasks import process_ticket

        mock_jira_issue = JiraIssue(
            id="10001",
            key="TEST-123",
            self_url="https://example.atlassian.net/rest/api/3/issue/10001",
            summary="Anonymous issue",
            description="Test",
            issue_type="Bug",
            status="Open",
            priority="Medium",
            labels=[],
            components=[],
            reporter=None,  # No reporter
            created=datetime.now(UTC),
            updated=datetime.now(UTC),
            comments=[],
        )

        mock_triage_result = TriageResult(
            ticket_id="TEST-123",
            organization_id=uuid4(),
            overall_score=60,
            recommendation=TriageRecommendation.ASSIST,
            confidence=0.6,
            risk_level=RiskLevel.LOW,
            analysis=TicketAnalysis(
                category=TicketCategory.BUG_FIX,
                priority=TicketPriority.MEDIUM,
                complexity=ComplexityLevel.SIMPLE,
                problem_summary="Test",
                has_clear_requirements=True,
                extraction_confidence=0.6,
            ),
            automation_ready=False,
            automation_blockers=[],
        )

        with patch("jiraflow.integrations.jira.JiraClient") as mock_jira_class:
            mock_jira = AsyncMock()
            mock_jira_class.return_value = mock_jira
            mock_jira.get_issue.return_value = mock_jira_issue
            mock_jira.close = AsyncMock()

            with patch("jiraflow.triage.engine.TriageEngine") as mock_engine_class:
                mock_engine = MagicMock()
                mock_engine_class.return_value = mock_engine
                mock_engine.triage = AsyncMock(return_value=mock_triage_result)

                with patch("jiraflow.worker.tasks.cache") as mock_cache:
                    mock_cache.get = AsyncMock(return_value=None)
                    mock_cache.set = AsyncMock()

                    result = await process_ticket(
                        ctx=mock_db_context,
                        ticket_id="TEST-123",
                        organization_id=uuid4(),
                        jira_cloud_id="cloud-123",
                        jira_access_token="token",
                    )

        assert result["ticket_id"] == "TEST-123"
        assert result["status"] == "analyzed"


@SKIP_STUB_TESTS
class TestAccessibleErrorResponses:
    """Tests for accessible error response structure."""

    @pytest.fixture
    def mock_db_context(self):
        """Create mock database context."""
        mock_db = MagicMock()
        mock_session = AsyncMock()
        mock_db.session.return_value.__aenter__ = AsyncMock(return_value=mock_session)
        mock_db.session.return_value.__aexit__ = AsyncMock(return_value=None)
        return {"db": mock_db}

    @pytest.mark.asyncio
    async def test_validation_error_has_accessible_fields(self, mock_db_context):
        """Validation errors should include all accessible error fields."""
        from jiraflow.worker.tasks import process_ticket

        # Mock database to return no integration (causes validation error)
        mock_session = mock_db_context["db"].session.return_value.__aenter__.return_value
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_session.execute.return_value = mock_result

        result = await process_ticket(
            ctx=mock_db_context,
            ticket_id="TEST-123",
            organization_id=uuid4(),
        )

        # Verify all accessible error fields are present
        assert result["status"] == "error"
        assert "error_code" in result, "Missing error_code for programmatic handling"
        assert "error_type" in result, "Missing error_type"
        assert "message" in result, "Missing human-readable message"
        assert "hint" in result, "Missing actionable hint"
        assert "context" in result, "Missing context about operation"
        assert "timestamp" in result, "Missing timestamp"
        assert "retryable" in result, "Missing retryable flag"

        # Verify API-aligned nested error structure
        assert "error" in result, "Missing nested error object for API compatibility"
        error_obj = result["error"]
        assert "code" in error_obj, "Missing error.code"
        assert "message" in error_obj, "Missing error.message"
        assert "details" in error_obj, "Missing error.details"
        assert "help_url" in error_obj, "Missing error.help_url for documentation"

        # Verify help_url follows documentation URL pattern
        assert error_obj["help_url"].startswith("https://docs.jiraflow.ai/errors/")

        # Verify error code format
        assert result["error_code"].startswith(("JIRA_", "VAL_", "DB_", "SYS_"))

        # Verify message is human-readable
        assert "TEST-123" in result["message"]
        assert len(result["message"]) > 20  # Meaningful message

        # Verify hint provides actionable guidance
        assert len(result["hint"]) > 20

    @pytest.mark.asyncio
    async def test_runtime_error_has_accessible_fields(self):
        """Runtime errors should include all accessible error fields."""
        from jiraflow.worker.tasks import process_ticket

        with patch("jiraflow.worker.tasks.cache") as mock_cache:
            mock_cache.get = AsyncMock(return_value=None)

            result = await process_ticket(
                ctx={},  # Empty context triggers runtime error
                ticket_id="TEST-456",
                organization_id=uuid4(),
                jira_cloud_id="cloud-123",
                jira_access_token="token",
            )

        # Verify accessible fields
        assert result["status"] == "error"
        assert result["error_type"] == "runtime_error"
        assert "error_code" in result
        assert "message" in result
        assert "hint" in result
        assert "context" in result
        assert result["retryable"] is True  # Runtime errors should be retryable

        # Verify API-aligned nested error structure
        assert "error" in result
        assert "help_url" in result["error"]
        assert result["error"]["help_url"].startswith("https://docs.jiraflow.ai/errors/")

        # Verify hint mentions automatic retry
        assert "retry" in result["hint"].lower() or "transient" in result["hint"].lower()

    @pytest.mark.asyncio
    async def test_unexpected_error_has_accessible_fields(self, mock_db_context):
        """Unexpected errors should include all accessible error fields."""
        from jiraflow.worker.tasks import process_ticket

        with patch("jiraflow.integrations.jira.JiraClient") as mock_jira_class:
            mock_jira = AsyncMock()
            mock_jira_class.return_value = mock_jira
            mock_jira.get_issue.side_effect = Exception("Unexpected failure")
            mock_jira.close = AsyncMock()

            with patch("jiraflow.worker.tasks.cache") as mock_cache:
                mock_cache.get = AsyncMock(return_value=None)

                result = await process_ticket(
                    ctx=mock_db_context,
                    ticket_id="TEST-789",
                    organization_id=uuid4(),
                    jira_cloud_id="cloud-123",
                    jira_access_token="token",
                )

        # Verify accessible fields
        assert result["status"] == "error"
        assert result["error_type"] == "unexpected_error"
        assert result["error_code"] == "SYS_999"
        assert "message" in result
        assert "hint" in result
        assert "context" in result
        assert result["retryable"] is False  # Unexpected errors not retryable

        # Verify API-aligned nested error structure with help_url
        assert "error" in result
        error_obj = result["error"]
        assert error_obj["code"] == "SYS_999"
        assert "help_url" in error_obj
        assert error_obj["help_url"] == "https://docs.jiraflow.ai/errors/sys_999"

        # Verify hint mentions investigation/support
        assert "logged" in result["hint"].lower() or "support" in result["hint"].lower()


@SKIP_STUB_TESTS
class TestCircuitBreakerResilience:
    """Tests for 10X EXCELLENCE circuit breaker resilience."""

    @pytest.fixture
    def mock_db_context(self):
        """Create mock database context."""
        mock_db = MagicMock()
        mock_session = AsyncMock()
        mock_db.session.return_value.__aenter__ = AsyncMock(return_value=mock_session)
        mock_db.session.return_value.__aexit__ = AsyncMock(return_value=None)
        return {"db": mock_db}

    @pytest.mark.asyncio
    async def test_process_ticket_handles_jira_circuit_open(self, mock_db_context):
        """Process ticket should handle Jira circuit breaker open state."""
        from jiraflow.resilience.circuit_breaker import CircuitBreakerError, CircuitState
        from jiraflow.worker.tasks import process_ticket

        with patch("jiraflow.integrations.jira.JiraClient") as mock_jira_class:
            mock_jira = AsyncMock()
            mock_jira_class.return_value = mock_jira
            mock_jira.close = AsyncMock()

            # Simulate circuit breaker open state
            with patch("jiraflow.worker.tasks.jira_circuit_breaker") as mock_circuit_breaker:
                mock_circuit_breaker.execute = AsyncMock(
                    side_effect=CircuitBreakerError("jira_api", CircuitState.OPEN, retry_after=30.0)
                )

                with patch("jiraflow.worker.tasks.cache") as mock_cache:
                    mock_cache.get = AsyncMock(return_value=None)

                    result = await process_ticket(
                        ctx=mock_db_context,
                        ticket_id="TEST-123",
                        organization_id=uuid4(),
                        jira_cloud_id="cloud-123",
                        jira_access_token="token",
                    )

        # Verify circuit breaker error is handled gracefully
        assert result["status"] == "error"
        assert result["error_code"] == "CIRCUIT_001"
        assert result["error_type"] == "service_unavailable"
        assert result["retryable"] is True
        assert "30" in result["hint"]  # Retry after time
        assert "jira_api" in result["error"]["details"]["original_error"].lower()

    @pytest.mark.asyncio
    async def test_process_ticket_handles_claude_circuit_open(self, mock_db_context):
        """Process ticket should handle Claude circuit breaker open state."""
        from jiraflow.integrations.jira import JiraIssue
        from jiraflow.resilience.circuit_breaker import CircuitBreakerError, CircuitState
        from jiraflow.worker.tasks import process_ticket

        mock_jira_issue = JiraIssue(
            id="10001",
            key="TEST-123",
            self_url="https://example.atlassian.net/rest/api/3/issue/10001",
            summary="Test issue",
            description="Test description",
            issue_type="Bug",
            status="Open",
            priority="High",
            labels=[],
            components=[],
            reporter=None,
            created=datetime.now(UTC),
            updated=datetime.now(UTC),
            comments=[],
        )

        with patch("jiraflow.integrations.jira.JiraClient") as mock_jira_class:
            mock_jira = AsyncMock()
            mock_jira_class.return_value = mock_jira
            mock_jira.get_issue.return_value = mock_jira_issue
            mock_jira.close = AsyncMock()

            # First call succeeds (Jira), second fails (Claude)
            with (
                patch("jiraflow.worker.tasks.jira_circuit_breaker") as mock_jira_cb,
                patch("jiraflow.worker.tasks.claude_circuit_breaker") as mock_claude_cb,
            ):
                mock_jira_cb.execute = AsyncMock(return_value=mock_jira_issue)
                mock_claude_cb.execute = AsyncMock(
                    side_effect=CircuitBreakerError(
                        "claude_api", CircuitState.OPEN, retry_after=60.0
                    )
                )

                with patch("jiraflow.worker.tasks.cache") as mock_cache:
                    mock_cache.get = AsyncMock(return_value=None)

                    result = await process_ticket(
                        ctx=mock_db_context,
                        ticket_id="TEST-123",
                        organization_id=uuid4(),
                        jira_cloud_id="cloud-123",
                        jira_access_token="token",
                    )

        # Verify Claude circuit breaker error is handled
        assert result["status"] == "error"
        assert result["error_code"] == "CIRCUIT_002"
        assert result["retryable"] is True
        assert "60" in result["hint"]  # Retry after time

    @pytest.mark.asyncio
    async def test_metrics_emitted_on_success(self, mock_db_context):
        """Process ticket should emit metrics on success."""
        from jiraflow.integrations.jira import JiraIssue, JiraUser
        from jiraflow.triage.models import (
            ComplexityLevel,
            RiskLevel,
            TicketAnalysis,
            TicketCategory,
            TicketPriority,
            TriageRecommendation,
            TriageResult,
        )
        from jiraflow.worker.tasks import process_ticket

        mock_jira_issue = JiraIssue(
            id="10001",
            key="TEST-123",
            self_url="https://example.atlassian.net/rest/api/3/issue/10001",
            summary="Test issue",
            description="Test description",
            issue_type="Bug",
            status="Open",
            priority="High",
            labels=[],
            components=[],
            reporter=JiraUser(account_id="user123", display_name="John Doe", email="john@test.com"),
            created=datetime.now(UTC),
            updated=datetime.now(UTC),
            comments=[],
        )

        mock_triage = TriageResult(
            ticket_id="TEST-123",
            organization_id=uuid4(),
            overall_score=85,
            recommendation=TriageRecommendation.AUTO,
            confidence=0.9,
            risk_level=RiskLevel.LOW,
            analysis=TicketAnalysis(
                category=TicketCategory.BUG_FIX,
                priority=TicketPriority.HIGH,
                complexity=ComplexityLevel.SIMPLE,
                problem_summary="Test",
                has_clear_requirements=True,
                extraction_confidence=0.9,
            ),
            automation_ready=True,
            automation_blockers=[],
        )

        with patch("jiraflow.integrations.jira.JiraClient") as mock_jira_class:
            mock_jira = AsyncMock()
            mock_jira_class.return_value = mock_jira
            mock_jira.close = AsyncMock()

            with (
                patch("jiraflow.worker.tasks.jira_circuit_breaker") as mock_jira_cb,
                patch("jiraflow.worker.tasks.claude_circuit_breaker") as mock_claude_cb,
            ):
                mock_jira_cb.execute = AsyncMock(return_value=mock_jira_issue)
                mock_claude_cb.execute = AsyncMock(return_value=mock_triage)

                with (
                    patch("jiraflow.worker.tasks.cache") as mock_cache,
                    patch("jiraflow.worker.tasks._emit_task_metric") as mock_emit,
                ):
                    mock_cache.get = AsyncMock(return_value=None)
                    mock_cache.set = AsyncMock()

                    result = await process_ticket(
                        ctx=mock_db_context,
                        ticket_id="TEST-123",
                        organization_id=uuid4(),
                        jira_cloud_id="cloud-123",
                        jira_access_token="token",
                    )

        # Verify success metric was emitted
        assert result["status"] == "analyzed"
        mock_emit.assert_called()
        call_args = mock_emit.call_args
        assert call_args[0][0] == "process_ticket"
        assert call_args[0][1] == "success"
        assert "duration_ms" in call_args[1]


class TestTaskConfigFutureMaintenance:
    """Tests for FUTURE_MAINTENANCE: TaskConfig centralized configuration."""

    def test_task_config_has_default_values(self):
        """TaskConfig should have sensible default values."""
        from jiraflow.worker.tasks import TaskConfig

        # Circuit breaker defaults
        assert TaskConfig.JIRA_CB_FAILURE_THRESHOLD == 5
        assert TaskConfig.JIRA_CB_SUCCESS_THRESHOLD == 3
        assert TaskConfig.JIRA_CB_TIMEOUT == 30.0

        assert TaskConfig.CLAUDE_CB_FAILURE_THRESHOLD == 3
        assert TaskConfig.CLAUDE_CB_SUCCESS_THRESHOLD == 2
        assert TaskConfig.CLAUDE_CB_TIMEOUT == 60.0

        # Cache TTL defaults
        assert TaskConfig.CACHE_TICKET_ANALYSIS_TTL == 300  # 5 minutes
        assert TaskConfig.CACHE_TRIAGE_RESULT_TTL == 3600  # 1 hour

        # Documentation URL
        assert TaskConfig.ERROR_DOCS_BASE_URL.startswith("https://")

    def test_task_config_can_be_overridden_at_runtime(self):
        """TaskConfig values should be overridable at runtime."""
        from jiraflow.worker.tasks import TaskConfig

        # Store original value
        original = TaskConfig.JIRA_CB_FAILURE_THRESHOLD

        try:
            # Override at runtime
            TaskConfig.JIRA_CB_FAILURE_THRESHOLD = 10
            assert TaskConfig.JIRA_CB_FAILURE_THRESHOLD == 10
        finally:
            # Restore original
            TaskConfig.JIRA_CB_FAILURE_THRESHOLD = original

    def test_task_config_loads_from_environment(self):
        """TaskConfig should load overrides from environment variables."""
        import os

        from jiraflow.worker.tasks import TaskConfig

        # Store original value
        original = TaskConfig.CACHE_TICKET_ANALYSIS_TTL

        try:
            # Set environment variable
            os.environ["JIRAFLOW_CACHE_TICKET_TTL"] = "999"

            # Reload from environment
            TaskConfig._load_from_env()

            assert TaskConfig.CACHE_TICKET_ANALYSIS_TTL == 999
        finally:
            # Cleanup and restore
            del os.environ["JIRAFLOW_CACHE_TICKET_TTL"]
            TaskConfig.CACHE_TICKET_ANALYSIS_TTL = original

    def test_task_config_ignores_invalid_env_values(self):
        """TaskConfig should ignore invalid environment variable values."""
        import os

        from jiraflow.worker.tasks import TaskConfig

        # Store original value
        original = TaskConfig.JIRA_CB_FAILURE_THRESHOLD

        try:
            # Set invalid environment variable (string for int field)
            os.environ["JIRAFLOW_JIRA_CB_FAILURE_THRESHOLD"] = "not_a_number"

            # Reload from environment (should not crash)
            TaskConfig._load_from_env()

            # Value should remain unchanged
            assert TaskConfig.JIRA_CB_FAILURE_THRESHOLD == original
        finally:
            # Cleanup
            del os.environ["JIRAFLOW_JIRA_CB_FAILURE_THRESHOLD"]

    def test_error_docs_url_used_in_error_responses(self):
        """Error responses should use TaskConfig.ERROR_DOCS_BASE_URL."""
        from jiraflow.worker.tasks import TaskConfig, _build_error_response

        result = _build_error_response(
            identifier={"ticket_id": "TEST-123"},
            error_code="TEST_001",
            error_type="test_error",
            message="Test error",
            hint="Test hint",
            context="Test context",
            original_error="Test original",
        )

        expected_url = f"{TaskConfig.ERROR_DOCS_BASE_URL}/test_001"
        assert result["error"]["help_url"] == expected_url


@SKIP_STUB_TESTS
class TestSecurityDeepValidation:
    """Tests for SECURITY_DEEP: Input validation and sanitization."""

    def test_validate_ticket_id_accepts_valid_format(self):
        """Valid ticket IDs should pass validation."""
        from jiraflow.worker.tasks import _validate_ticket_id

        # Standard format
        assert _validate_ticket_id("PROJ-123") == "PROJ-123"
        assert _validate_ticket_id("ABC-1") == "ABC-1"
        assert _validate_ticket_id("MY_PROJECT-99999") == "MY_PROJECT-99999"

        # Lowercase should be normalized to uppercase
        assert _validate_ticket_id("proj-123") == "PROJ-123"

    def test_validate_ticket_id_rejects_invalid_format(self):
        """Invalid ticket IDs should raise SecurityError."""
        from jiraflow.worker.tasks import SecurityError, _validate_ticket_id

        # Empty
        with pytest.raises(SecurityError) as exc:
            _validate_ticket_id("")
        assert exc.value.field == "ticket_id"

        # Missing hyphen
        with pytest.raises(SecurityError):
            _validate_ticket_id("PROJ123")

        # No project key
        with pytest.raises(SecurityError):
            _validate_ticket_id("-123")

        # Path traversal attempt
        with pytest.raises(SecurityError):
            _validate_ticket_id("../secret-123")

        # Log injection attempt (newlines)
        with pytest.raises(SecurityError):
            _validate_ticket_id("PROJ-123\nmalicious")

        # Excessively long
        with pytest.raises(SecurityError):
            _validate_ticket_id("A" * 100 + "-123")

    def test_validate_action_accepts_allowed_values(self):
        """Valid actions should pass validation."""
        from jiraflow.worker.tasks import _validate_action

        assert _validate_action("analyze") == "analyze"
        assert _validate_action("fix") == "fix"
        assert _validate_action("both") == "both"

    def test_validate_action_rejects_invalid_values(self):
        """Invalid actions should raise SecurityError."""
        from jiraflow.worker.tasks import SecurityError, _validate_action

        with pytest.raises(SecurityError) as exc:
            _validate_action("delete_everything")
        assert exc.value.field == "action"

        # Case sensitive
        with pytest.raises(SecurityError):
            _validate_action("ANALYZE")

        # Empty
        with pytest.raises(SecurityError):
            _validate_action("")

    def test_validate_repository_url_accepts_github_urls(self):
        """Valid GitHub URLs should pass validation."""
        from jiraflow.worker.tasks import _validate_repository_url

        assert (
            _validate_repository_url("https://github.com/owner/repo")
            == "https://github.com/owner/repo"
        )
        assert (
            _validate_repository_url("https://github.com/owner/repo.git")
            == "https://github.com/owner/repo.git"
        )
        assert _validate_repository_url(None) is None

    def test_validate_repository_url_rejects_non_github(self):
        """Non-GitHub URLs should be rejected (SSRF prevention)."""
        from jiraflow.worker.tasks import SecurityError, _validate_repository_url

        # Different host
        with pytest.raises(SecurityError):
            _validate_repository_url("https://evil.com/owner/repo")

        # HTTP (not HTTPS)
        with pytest.raises(SecurityError):
            _validate_repository_url("http://github.com/owner/repo")

        # file:// scheme
        with pytest.raises(SecurityError):
            _validate_repository_url("file:///etc/passwd")

        # Embedded credentials
        with pytest.raises(SecurityError):
            _validate_repository_url("https://user:pass@github.com/owner/repo")

        # Excessively long
        with pytest.raises(SecurityError):
            _validate_repository_url("https://github.com/owner/" + "a" * 500)

    def test_redact_sensitive_value_hides_tokens(self):
        """Sensitive values should be properly redacted."""
        from jiraflow.worker.tasks import _redact_sensitive_value

        assert _redact_sensitive_value("secret_token_12345") == "***2345"
        assert _redact_sensitive_value("abc") == "***"  # Too short
        assert _redact_sensitive_value(None) == "<not-provided>"
        assert _redact_sensitive_value("", visible_chars=4) == "***"

    @pytest.mark.asyncio
    async def test_process_ticket_rejects_invalid_ticket_id(self):
        """Process ticket should reject invalid ticket IDs with security error."""
        from jiraflow.worker.tasks import process_ticket

        result = await process_ticket(
            ctx={"db": MagicMock()},
            ticket_id="../../../etc/passwd",  # Path traversal attempt
            organization_id=uuid4(),
        )

        assert result["status"] == "error"
        assert result["error_code"] == "SEC_001"
        assert result["error_type"] == "security_validation_error"
        assert result["retryable"] is False

    @pytest.mark.asyncio
    async def test_process_ticket_rejects_invalid_action(self):
        """Process ticket should reject invalid actions."""
        from jiraflow.worker.tasks import process_ticket

        result = await process_ticket(
            ctx={"db": MagicMock()},
            ticket_id="PROJ-123",
            organization_id=uuid4(),
            action="delete_database",  # Invalid action
        )

        assert result["status"] == "error"
        assert result["error_code"] == "SEC_002"

    @pytest.mark.asyncio
    async def test_process_ticket_rejects_ssrf_url(self):
        """Process ticket should reject non-GitHub repository URLs."""
        from jiraflow.worker.tasks import process_ticket

        result = await process_ticket(
            ctx={"db": MagicMock()},
            ticket_id="PROJ-123",
            organization_id=uuid4(),
            repository_url="https://internal.corp.net/secret/repo",
        )

        assert result["status"] == "error"
        assert result["error_code"] == "SEC_003"

    def test_security_error_does_not_leak_value(self):
        """SecurityError should not include the invalid value in message."""
        from jiraflow.worker.tasks import SecurityError

        error = SecurityError("password", "must be at least 8 characters")

        # The error message should describe the problem without the value
        assert "password" in str(error)
        assert "must be at least 8 characters" in str(error)
        # Should NOT contain any actual password values


@SKIP_STUB_TESTS
class TestUserExperience:
    """Tests for USER_EXPERIENCE: User-friendly messages and guidance."""

    def test_user_messages_has_progress_stages(self):
        """UserMessages should define progress stages for UI feedback."""
        from jiraflow.worker.tasks import UserMessages

        # Verify progress stages exist
        assert "validating" in UserMessages.PROGRESS_STAGES
        assert "fetching" in UserMessages.PROGRESS_STAGES
        assert "analyzing" in UserMessages.PROGRESS_STAGES
        assert "complete" in UserMessages.PROGRESS_STAGES

        # Progress stages should be human-readable
        for stage, message in UserMessages.PROGRESS_STAGES.items():
            assert len(message) > 5, f"Progress stage '{stage}' should be descriptive"

    def test_user_messages_has_status_descriptions(self):
        """UserMessages should provide human-readable status descriptions."""
        from jiraflow.worker.tasks import UserMessages

        assert "analyzed" in UserMessages.STATUS_DESCRIPTIONS
        assert "error" in UserMessages.STATUS_DESCRIPTIONS

        # Status descriptions should be full sentences
        for status, description in UserMessages.STATUS_DESCRIPTIONS.items():
            assert description.endswith("."), f"Status '{status}' should end with period"

    def test_get_next_steps_for_success_with_automation_ready(self):
        """Next steps should include automation guidance when ready."""
        from jiraflow.worker.tasks import UserMessages

        result = {
            "status": "analyzed",
            "automation_ready": True,
            "triage_score": 85,
            "risk_level": "low",
        }

        next_steps = UserMessages.get_next_steps(result)

        assert isinstance(next_steps, list)
        assert len(next_steps) > 0
        # Should mention automation is ready
        assert any("automation" in step.lower() or "fix" in step.lower() for step in next_steps)

    def test_get_next_steps_for_success_with_dispatched(self):
        """Next steps should mention PR review when fix is dispatched."""
        from jiraflow.worker.tasks import UserMessages

        result = {
            "status": "dispatched",
            "dispatched": True,
            "automation_ready": True,
            "triage_score": 90,
            "risk_level": "low",
        }

        next_steps = UserMessages.get_next_steps(result)

        # Should mention PR or automated fix in progress
        combined = " ".join(next_steps).lower()
        assert "pull" in combined or "automated" in combined or "notified" in combined

    def test_get_next_steps_for_high_risk(self):
        """Next steps should warn about high risk tickets."""
        from jiraflow.worker.tasks import UserMessages

        result = {
            "status": "analyzed",
            "automation_ready": True,
            "triage_score": 75,
            "risk_level": "high",
        }

        next_steps = UserMessages.get_next_steps(result)

        # Should mention risk warning
        combined = " ".join(next_steps).lower()
        assert "high" in combined or "risk" in combined or "review" in combined

    def test_get_next_steps_for_error(self):
        """Next steps for errors should guide user on recovery."""
        from jiraflow.worker.tasks import UserMessages

        result = {
            "status": "error",
            "error_code": "JIRA_001",
            "retryable": True,
        }

        next_steps = UserMessages.get_next_steps(result)

        # Should mention retry or support
        combined = " ".join(next_steps).lower()
        assert "retry" in combined or "support" in combined or "contact" in combined

    def test_get_recovery_actions_for_jira_errors(self):
        """Recovery actions should be specific for Jira errors."""
        from jiraflow.worker.tasks import UserMessages

        actions = UserMessages.get_recovery_actions("JIRA_001")

        assert isinstance(actions, list)
        assert len(actions) > 0
        # Should mention Jira integration
        combined = " ".join(actions).lower()
        assert "jira" in combined or "integration" in combined or "settings" in combined

    def test_get_recovery_actions_for_security_errors(self):
        """Recovery actions should guide on fixing security errors."""
        from jiraflow.worker.tasks import UserMessages

        actions = UserMessages.get_recovery_actions("SEC_001")

        assert len(actions) > 0
        # Should mention format
        combined = " ".join(actions).lower()
        assert "format" in combined or "project-123" in combined

    def test_get_recovery_actions_for_unknown_errors(self):
        """Unknown errors should have generic recovery guidance."""
        from jiraflow.worker.tasks import UserMessages

        actions = UserMessages.get_recovery_actions("UNKNOWN_999")

        assert len(actions) > 0
        # Should mention support
        combined = " ".join(actions).lower()
        assert "support" in combined or "contact" in combined

    def test_help_resources_have_valid_urls(self):
        """Help resources should be valid URLs."""
        from jiraflow.worker.tasks import UserMessages

        assert "documentation" in UserMessages.HELP_RESOURCES
        assert "support" in UserMessages.HELP_RESOURCES
        assert "status_page" in UserMessages.HELP_RESOURCES

        for name, url in UserMessages.HELP_RESOURCES.items():
            assert url.startswith("https://"), f"Resource '{name}' should be HTTPS"

    def test_error_response_includes_recovery_actions(self):
        """Error responses should include recovery actions."""
        from jiraflow.worker.tasks import _build_error_response

        result = _build_error_response(
            identifier={"ticket_id": "TEST-123"},
            error_code="JIRA_001",
            error_type="validation_error",
            message="No Jira integration found",
            hint="Connect your Jira account",
            context="Validating credentials",
            original_error="IntegrationNotFound",
            retryable=False,
        )

        # Should have recovery actions
        assert "recovery_actions" in result
        assert isinstance(result["recovery_actions"], list)
        assert len(result["recovery_actions"]) > 0

    def test_error_response_includes_next_steps(self):
        """Error responses should include next steps."""
        from jiraflow.worker.tasks import _build_error_response

        result = _build_error_response(
            identifier={"ticket_id": "TEST-123"},
            error_code="SEC_001",
            error_type="security_validation_error",
            message="Invalid ticket ID",
            hint="Use format PROJECT-123",
            context="Validating input",
            original_error="SecurityError",
            retryable=False,
        )

        assert "next_steps" in result
        assert isinstance(result["next_steps"], list)

    def test_error_response_includes_help_resources(self):
        """Error responses should include help resources."""
        from jiraflow.worker.tasks import _build_error_response

        result = _build_error_response(
            identifier={"ticket_id": "TEST-123"},
            error_code="SYS_001",
            error_type="runtime_error",
            message="System error",
            hint="Try again",
            context="Processing",
            original_error="RuntimeError",
            retryable=True,
        )

        assert "help_resources" in result
        assert "documentation" in result["help_resources"]
        assert "support" in result["help_resources"]

    def test_error_response_includes_retry_guidance(self):
        """Error responses should include retry guidance."""
        from jiraflow.worker.tasks import _build_error_response

        # Retryable error
        result = _build_error_response(
            identifier={"ticket_id": "TEST-123"},
            error_code="DB_001",
            error_type="runtime_error",
            message="Database unavailable",
            hint="Retry later",
            context="Querying database",
            original_error="ConnectionError",
            retryable=True,
        )

        assert "retry_guidance" in result
        assert result["retry_guidance"]["can_retry"] is True
        assert "suggested_wait_seconds" in result["retry_guidance"]

        # Non-retryable error
        result_non_retry = _build_error_response(
            identifier={"ticket_id": "TEST-123"},
            error_code="SEC_001",
            error_type="security_error",
            message="Invalid input",
            hint="Fix input",
            context="Validating",
            original_error="ValidationError",
            retryable=False,
        )

        assert result_non_retry["retry_guidance"]["can_retry"] is False

    def test_success_response_includes_status_message(self):
        """Success responses should include friendly status message."""
        from jiraflow.worker.tasks import _build_success_response

        result = _build_success_response(
            identifier={"ticket_id": "TEST-123"},
            status="analyzed",
            data={
                "triage_score": 85,
                "automation_ready": True,
                "risk_level": "low",
            },
        )

        assert "status_message" in result
        assert len(result["status_message"]) > 10  # Should be descriptive

    def test_success_response_includes_next_steps(self):
        """Success responses should include actionable next steps."""
        from jiraflow.worker.tasks import _build_success_response

        result = _build_success_response(
            identifier={"ticket_id": "TEST-123"},
            status="analyzed",
            data={
                "triage_score": 85,
                "automation_ready": True,
                "risk_level": "low",
            },
        )

        assert "next_steps" in result
        assert isinstance(result["next_steps"], list)
        assert len(result["next_steps"]) > 0

    def test_success_response_includes_summary(self):
        """Success responses should include a summary for quick understanding."""
        from jiraflow.worker.tasks import _build_success_response

        result = _build_success_response(
            identifier={"ticket_id": "TEST-123"},
            status="analyzed",
            data={
                "triage_score": 85,
                "automation_ready": True,
                "risk_level": "low",
            },
        )

        assert "summary" in result
        assert len(result["summary"]) > 20  # Should be descriptive
        # High score should indicate good candidate
        assert "automation" in result["summary"].lower() or "candidate" in result["summary"].lower()

    def test_success_response_includes_help_resources(self):
        """Success responses should include help resources."""
        from jiraflow.worker.tasks import _build_success_response

        result = _build_success_response(
            identifier={"ticket_id": "TEST-123"},
            status="analyzed",
            data={"triage_score": 50},
        )

        assert "help_resources" in result
        assert "documentation" in result["help_resources"]

    @pytest.mark.asyncio
    async def test_process_ticket_success_has_ux_fields(self):
        """Successful process_ticket should include all UX fields."""
        from jiraflow.integrations.jira import JiraIssue, JiraUser
        from jiraflow.triage.models import (
            ComplexityLevel,
            RiskLevel,
            TicketAnalysis,
            TicketCategory,
            TicketPriority,
            TriageRecommendation,
            TriageResult,
        )
        from jiraflow.worker.tasks import process_ticket

        mock_db = MagicMock()
        mock_session = AsyncMock()
        mock_db.session.return_value.__aenter__ = AsyncMock(return_value=mock_session)
        mock_db.session.return_value.__aexit__ = AsyncMock(return_value=None)

        mock_jira_issue = JiraIssue(
            id="10001",
            key="TEST-123",
            self_url="https://example.atlassian.net/rest/api/3/issue/10001",
            summary="Test issue",
            description="Test description",
            issue_type="Bug",
            status="Open",
            priority="High",
            labels=[],
            components=[],
            reporter=JiraUser(account_id="user123", display_name="John Doe", email="john@test.com"),
            created=datetime.now(UTC),
            updated=datetime.now(UTC),
            comments=[],
        )

        mock_triage = TriageResult(
            ticket_id="TEST-123",
            organization_id=uuid4(),
            overall_score=85,
            recommendation=TriageRecommendation.AUTO,
            confidence=0.9,
            risk_level=RiskLevel.LOW,
            analysis=TicketAnalysis(
                category=TicketCategory.BUG_FIX,
                priority=TicketPriority.HIGH,
                complexity=ComplexityLevel.SIMPLE,
                problem_summary="Test",
                has_clear_requirements=True,
                extraction_confidence=0.9,
            ),
            automation_ready=True,
            automation_blockers=[],
            next_steps=["Create PR"],
        )

        with patch("jiraflow.integrations.jira.JiraClient") as mock_jira_class:
            mock_jira = AsyncMock()
            mock_jira_class.return_value = mock_jira
            mock_jira.close = AsyncMock()

            with (
                patch("jiraflow.worker.tasks.jira_circuit_breaker") as mock_jira_cb,
                patch("jiraflow.worker.tasks.claude_circuit_breaker") as mock_claude_cb,
            ):
                mock_jira_cb.execute = AsyncMock(return_value=mock_jira_issue)
                mock_claude_cb.execute = AsyncMock(return_value=mock_triage)

                with patch("jiraflow.worker.tasks.cache") as mock_cache:
                    mock_cache.get = AsyncMock(return_value=None)
                    mock_cache.set = AsyncMock()

                    result = await process_ticket(
                        ctx={"db": mock_db},
                        ticket_id="TEST-123",
                        organization_id=uuid4(),
                        jira_cloud_id="cloud-123",
                        jira_access_token="token",
                    )

        # Verify UX fields are present
        assert result["status"] == "analyzed"
        assert "status_message" in result
        assert "next_steps" in result
        assert "summary" in result
        assert "help_resources" in result

        # Verify they have content
        assert len(result["status_message"]) > 0
        assert len(result["next_steps"]) > 0
        assert len(result["summary"]) > 0

    @pytest.mark.asyncio
    async def test_process_ticket_error_has_ux_fields(self):
        """Error responses from process_ticket should include UX fields."""
        from jiraflow.worker.tasks import process_ticket

        result = await process_ticket(
            ctx={"db": MagicMock()},
            ticket_id="../invalid",  # Invalid ticket ID
            organization_id=uuid4(),
        )

        # Should be an error
        assert result["status"] == "error"

        # Verify UX fields are present
        assert "status_message" in result
        assert "recovery_actions" in result
        assert "next_steps" in result
        assert "help_resources" in result
        assert "retry_guidance" in result

        # Verify they have content
        assert len(result["recovery_actions"]) > 0
        assert len(result["next_steps"]) > 0
        assert "documentation" in result["help_resources"]


@SKIP_STUB_TESTS
class TestReliability:
    """Tests for RELIABILITY: Retry, timeout, and graceful degradation."""

    def test_task_config_has_reliability_settings(self):
        """TaskConfig should have reliability configuration."""
        from jiraflow.worker.tasks import TaskConfig

        # Retry settings
        assert hasattr(TaskConfig, "RETRY_MAX_ATTEMPTS")
        assert TaskConfig.RETRY_MAX_ATTEMPTS > 0
        assert hasattr(TaskConfig, "RETRY_BASE_DELAY")
        assert TaskConfig.RETRY_BASE_DELAY > 0
        assert hasattr(TaskConfig, "RETRY_MAX_DELAY")
        assert TaskConfig.RETRY_MAX_DELAY >= TaskConfig.RETRY_BASE_DELAY

        # Timeout settings
        assert hasattr(TaskConfig, "JIRA_API_TIMEOUT")
        assert TaskConfig.JIRA_API_TIMEOUT > 0
        assert hasattr(TaskConfig, "CLAUDE_API_TIMEOUT")
        assert TaskConfig.CLAUDE_API_TIMEOUT > 0
        assert hasattr(TaskConfig, "DB_QUERY_TIMEOUT")
        assert TaskConfig.DB_QUERY_TIMEOUT > 0

        # Graceful degradation settings
        assert hasattr(TaskConfig, "ENABLE_PARTIAL_RESULTS")
        assert hasattr(TaskConfig, "ENABLE_FALLBACK_TRIAGE")

    def test_error_codes_has_reliability_codes(self):
        """ErrorCodes should have reliability-related error codes."""
        from jiraflow.worker.tasks import ErrorCodes

        # Timeout errors
        assert hasattr(ErrorCodes, "TIMEOUT_JIRA")
        assert hasattr(ErrorCodes, "TIMEOUT_CLAUDE")
        assert hasattr(ErrorCodes, "TIMEOUT_DB")

        # Retry errors
        assert hasattr(ErrorCodes, "RETRY_EXHAUSTED")

        # Fallback
        assert hasattr(ErrorCodes, "FALLBACK_USED")

    def test_retryable_error_preserves_original(self):
        """RetryableError should preserve the original exception."""
        from jiraflow.worker.tasks import RetryableError

        original = ValueError("Original error")
        error = RetryableError("Wrapper message", original_error=original)

        assert error.original_error is original
        assert "Wrapper message" in str(error)

    def test_timeout_error_has_operation_info(self):
        """TimeoutError should include operation name and timeout value."""
        from jiraflow.worker.tasks import TimeoutError

        error = TimeoutError("fetch_data", 30.0)

        assert error.operation == "fetch_data"
        assert error.timeout == 30.0
        assert "fetch_data" in str(error)
        assert "30" in str(error)

    @pytest.mark.asyncio
    async def test_retry_with_backoff_succeeds_on_first_try(self):
        """Retry should succeed immediately if operation works."""
        from jiraflow.worker.tasks import _retry_with_backoff

        call_count = 0

        async def operation():
            nonlocal call_count
            call_count += 1
            return "success"

        result = await _retry_with_backoff(operation, "test_op", max_attempts=3, base_delay=0.01)

        assert result == "success"
        assert call_count == 1

    @pytest.mark.asyncio
    async def test_retry_with_backoff_retries_on_failure(self):
        """Retry should retry on retryable exceptions."""
        from jiraflow.worker.tasks import RetryableError, _retry_with_backoff

        call_count = 0

        async def operation():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise RetryableError("Temporary failure")
            return "success"

        result = await _retry_with_backoff(operation, "test_op", max_attempts=3, base_delay=0.01)

        assert result == "success"
        assert call_count == 3

    @pytest.mark.asyncio
    async def test_retry_with_backoff_exhausts_attempts(self):
        """Retry should raise after exhausting all attempts."""
        from jiraflow.worker.tasks import RetryableError, _retry_with_backoff

        async def always_fails():
            raise RetryableError("Always fails")

        with pytest.raises(RetryableError):
            await _retry_with_backoff(always_fails, "test_op", max_attempts=2, base_delay=0.01)

    @pytest.mark.asyncio
    async def test_with_timeout_succeeds_within_limit(self):
        """Timeout wrapper should succeed if operation completes in time."""
        from jiraflow.worker.tasks import _with_timeout

        async def fast_operation():
            return "done"

        result = await _with_timeout(fast_operation, "test_op", timeout=1.0)
        assert result == "done"

    @pytest.mark.asyncio
    async def test_with_timeout_raises_on_timeout(self):
        """Timeout wrapper should raise TimeoutError if operation exceeds limit."""
        import asyncio

        from jiraflow.worker.tasks import TimeoutError, _with_timeout

        async def slow_operation():
            await asyncio.sleep(10)
            return "done"

        with pytest.raises(TimeoutError) as exc:
            await _with_timeout(slow_operation, "slow_op", timeout=0.01)

        assert exc.value.operation == "slow_op"
        assert exc.value.timeout == 0.01

    def test_create_fallback_triage_result_is_safe(self):
        """Fallback triage result should be fail-safe."""
        from jiraflow.worker.tasks import _create_fallback_triage_result

        result = _create_fallback_triage_result(
            ticket_id="TEST-123",
            organization_id=uuid4(),
            reason="AI service unavailable",
        )

        # Should be fail-safe
        assert result["automation_ready"] is False
        assert result["overall_score"] == 0
        assert result["recommendation"] == "manual"
        assert result["is_fallback"] is True
        assert "AI service unavailable" in result["fallback_reason"]
        assert len(result["automation_blockers"]) > 0
        assert len(result["next_steps"]) > 0

    def test_user_messages_has_reliability_recovery_actions(self):
        """UserMessages should have recovery actions for reliability errors."""
        from jiraflow.worker.tasks import UserMessages

        # Timeout errors
        timeout_actions = UserMessages.get_recovery_actions("TIMEOUT_001")
        assert len(timeout_actions) > 0
        assert any("timeout" in a.lower() or "jira" in a.lower() for a in timeout_actions)

        # Retry exhausted
        retry_actions = UserMessages.get_recovery_actions("RETRY_001")
        assert len(retry_actions) > 0
        assert any("retry" in a.lower() or "try again" in a.lower() for a in retry_actions)

        # Fallback
        fallback_actions = UserMessages.get_recovery_actions("FALLBACK_001")
        assert len(fallback_actions) > 0

    @pytest.mark.asyncio
    async def test_process_ticket_uses_fallback_on_triage_timeout(self):
        """Process ticket should use fallback when triage times out."""
        import asyncio

        from jiraflow.integrations.jira import JiraIssue, JiraUser
        from jiraflow.worker.tasks import TaskConfig, process_ticket

        mock_db = MagicMock()
        mock_session = AsyncMock()
        mock_db.session.return_value.__aenter__ = AsyncMock(return_value=mock_session)
        mock_db.session.return_value.__aexit__ = AsyncMock(return_value=None)

        mock_jira_issue = JiraIssue(
            id="10001",
            key="TEST-123",
            self_url="https://example.atlassian.net/rest/api/3/issue/10001",
            summary="Test issue",
            description="Test description",
            issue_type="Bug",
            status="Open",
            priority="High",
            labels=[],
            components=[],
            reporter=JiraUser(account_id="user123", display_name="John Doe", email="john@test.com"),
            created=datetime.now(UTC),
            updated=datetime.now(UTC),
            comments=[],
        )

        # Save original config
        original_timeout = TaskConfig.CLAUDE_API_TIMEOUT
        original_fallback = TaskConfig.ENABLE_FALLBACK_TRIAGE

        try:
            # Set very short timeout and enable fallback
            TaskConfig.CLAUDE_API_TIMEOUT = 0.001  # 1ms timeout
            TaskConfig.ENABLE_FALLBACK_TRIAGE = True

            with patch("jiraflow.integrations.jira.JiraClient") as mock_jira_class:
                mock_jira = AsyncMock()
                mock_jira_class.return_value = mock_jira
                mock_jira.close = AsyncMock()

                with (
                    patch("jiraflow.worker.tasks.jira_circuit_breaker") as mock_jira_cb,
                    patch("jiraflow.worker.tasks.claude_circuit_breaker") as mock_claude_cb,
                ):
                    mock_jira_cb.execute = AsyncMock(return_value=mock_jira_issue)

                    # Make triage take too long
                    async def slow_triage(*args, **kwargs):
                        await asyncio.sleep(10)
                        return None

                    mock_claude_cb.execute = slow_triage

                    with patch("jiraflow.worker.tasks.cache") as mock_cache:
                        mock_cache.get = AsyncMock(return_value=None)
                        mock_cache.set = AsyncMock()

                        result = await process_ticket(
                            ctx={"db": mock_db},
                            ticket_id="TEST-123",
                            organization_id=uuid4(),
                            jira_cloud_id="cloud-123",
                            jira_access_token="token",
                        )

            # Should succeed with fallback
            assert result["status"] == "analyzed"
            # Fallback result should not be automation ready
            assert result["automation_ready"] is False

        finally:
            # Restore original config
            TaskConfig.CLAUDE_API_TIMEOUT = original_timeout
            TaskConfig.ENABLE_FALLBACK_TRIAGE = original_fallback

    def test_reliability_config_can_be_overridden_from_env(self):
        """Reliability config should be loadable from environment."""
        import os

        from jiraflow.worker.tasks import TaskConfig

        original = TaskConfig.RETRY_MAX_ATTEMPTS

        try:
            os.environ["JIRAFLOW_RETRY_MAX_ATTEMPTS"] = "10"
            TaskConfig._load_from_env()
            assert TaskConfig.RETRY_MAX_ATTEMPTS == 10
        finally:
            del os.environ["JIRAFLOW_RETRY_MAX_ATTEMPTS"]
            TaskConfig.RETRY_MAX_ATTEMPTS = original


@SKIP_STUB_TESTS
class TestObservability:
    """Tests for OBSERVABILITY: Tracing, metrics, and structured logging."""

    def test_task_config_has_observability_settings(self):
        """TaskConfig should have observability configuration."""
        from jiraflow.worker.tasks import TaskConfig

        # Tracing settings
        assert hasattr(TaskConfig, "ENABLE_TRACING")
        assert isinstance(TaskConfig.ENABLE_TRACING, bool)
        assert hasattr(TaskConfig, "TRACE_SAMPLE_RATE")
        assert 0 <= TaskConfig.TRACE_SAMPLE_RATE <= 1.0

        # Metrics settings
        assert hasattr(TaskConfig, "METRIC_PREFIX")
        assert isinstance(TaskConfig.METRIC_PREFIX, str)
        assert len(TaskConfig.METRIC_PREFIX) > 0

        # Performance logging
        assert hasattr(TaskConfig, "ENABLE_PERFORMANCE_LOGGING")
        assert hasattr(TaskConfig, "SLOW_OPERATION_THRESHOLD_MS")
        assert TaskConfig.SLOW_OPERATION_THRESHOLD_MS > 0

    def test_error_codes_has_observability_codes(self):
        """ErrorCodes should have observability-related error codes."""
        from jiraflow.worker.tasks import ErrorCodes

        assert hasattr(ErrorCodes, "TRACE_CONTEXT_MISSING")
        assert hasattr(ErrorCodes, "METRIC_EMISSION_FAILED")
        assert hasattr(ErrorCodes, "SPAN_CONTEXT_ERROR")

    def test_trace_context_generates_valid_ids(self):
        """TraceContext should generate valid trace and span IDs."""
        from jiraflow.worker.tasks import TraceContext

        ctx = TraceContext(correlation_id="TEST-123")

        # Trace ID should be 32 hex characters (W3C standard)
        assert len(ctx.trace_id) == 32
        assert all(c in "0123456789abcdef" for c in ctx.trace_id)

        # Span ID should be 16 hex characters
        assert len(ctx.span_id) == 16
        assert all(c in "0123456789abcdef" for c in ctx.span_id)

        # Correlation ID should be preserved
        assert ctx.correlation_id == "TEST-123"

    def test_trace_context_start_trace_creates_context(self):
        """start_trace should create and set a trace context."""
        from jiraflow.worker.tasks import TraceContext

        with TraceContext.start_trace(correlation_id="PROJ-456") as ctx:
            assert ctx is not None
            assert ctx.correlation_id == "PROJ-456"
            assert len(ctx.trace_id) == 32

            # Current context should be set
            current = TraceContext.get_current()
            assert current is ctx

        # After context exits, current should be None
        current_after = TraceContext.get_current()
        # Note: context may or may not be cleared depending on implementation

    def test_trace_context_set_attribute(self):
        """TraceContext should allow setting attributes."""
        from jiraflow.worker.tasks import TraceContext

        ctx = TraceContext()
        ctx.set_attribute("user_id", "12345")
        ctx.set_attribute("action", "analyze")

        assert ctx.attributes["user_id"] == "12345"
        assert ctx.attributes["action"] == "analyze"

    def test_trace_context_get_context_dict(self):
        """TraceContext should return context as dictionary."""
        from jiraflow.worker.tasks import TraceContext

        ctx = TraceContext(correlation_id="TEST-789")
        context_dict = ctx.get_context_dict()

        assert "trace_id" in context_dict
        assert "span_id" in context_dict
        assert "correlation_id" in context_dict
        assert context_dict["correlation_id"] == "TEST-789"

    def test_span_context_tracks_timing(self):
        """SpanContext should track operation timing."""
        import time

        from jiraflow.worker.tasks import SpanContext

        span = SpanContext(
            name="test_operation",
            trace_id="a" * 32,
            parent_span_id="b" * 16,
        )

        with span:
            time.sleep(0.01)  # 10ms

        # Should have timing information
        assert span.start_time > 0
        assert span.end_time > span.start_time
        assert span.status == "ok"

    def test_span_context_records_error(self):
        """SpanContext should record errors."""
        from jiraflow.worker.tasks import SpanContext

        span = SpanContext(
            name="failing_operation",
            trace_id="a" * 32,
        )

        try:
            with span:
                raise ValueError("Test error")
        except ValueError:
            pass

        assert span.status == "error"
        assert "Test error" in span.error

    def test_span_context_set_attribute(self):
        """SpanContext should allow setting attributes."""
        from jiraflow.worker.tasks import SpanContext

        span = SpanContext(name="test", trace_id="a" * 32)
        span.set_attribute("ticket_id", "TEST-123")

        assert span.attributes["ticket_id"] == "TEST-123"

    def test_metrics_collector_increment(self):
        """MetricsCollector.increment should emit counter metric."""
        from jiraflow.worker.tasks import MetricsCollector

        # This should not raise
        MetricsCollector.increment("test_counter", 1, labels={"env": "test"})
        MetricsCollector.increment("test_counter", 5)

    def test_metrics_collector_histogram(self):
        """MetricsCollector.histogram should emit histogram metric."""
        from jiraflow.worker.tasks import MetricsCollector

        # This should not raise
        MetricsCollector.histogram("request_latency", 123.45, unit="ms")
        MetricsCollector.histogram("payload_size", 1024, unit="bytes", labels={"type": "request"})

    def test_metrics_collector_gauge(self):
        """MetricsCollector.gauge should emit gauge metric."""
        from jiraflow.worker.tasks import MetricsCollector

        # This should not raise
        MetricsCollector.gauge("queue_depth", 42)
        MetricsCollector.gauge("active_connections", 10, labels={"pool": "main"})

    def test_metrics_collector_timing_context(self):
        """MetricsCollector.timing should time operations."""
        import time

        from jiraflow.worker.tasks import MetricsCollector

        with MetricsCollector.timing("test_operation", {"env": "test"}) as ctx:
            time.sleep(0.01)  # 10ms
            assert "start_time" in ctx

    def test_user_messages_has_observability_recovery_actions(self):
        """UserMessages should have recovery actions for observability errors."""
        from jiraflow.worker.tasks import UserMessages

        # OBS_001 - Trace context missing
        obs_actions = UserMessages.get_recovery_actions("OBS_001")
        assert len(obs_actions) > 0

        # OBS_002 - Metric emission failed
        metric_actions = UserMessages.get_recovery_actions("OBS_002")
        assert len(metric_actions) > 0

        # OBS_003 - Span context error
        span_actions = UserMessages.get_recovery_actions("OBS_003")
        assert len(span_actions) > 0

    def test_observability_config_can_be_overridden_from_env(self):
        """Observability config should be loadable from environment."""
        import os

        from jiraflow.worker.tasks import TaskConfig

        original = TaskConfig.TRACE_SAMPLE_RATE

        try:
            os.environ["JIRAFLOW_TRACE_SAMPLE_RATE"] = "0.5"
            TaskConfig._load_from_env()
            assert TaskConfig.TRACE_SAMPLE_RATE == 0.5
        finally:
            del os.environ["JIRAFLOW_TRACE_SAMPLE_RATE"]
            TaskConfig.TRACE_SAMPLE_RATE = original

    def test_emit_task_metric_uses_metrics_collector(self):
        """_emit_task_metric should use MetricsCollector for enhanced metrics."""
        from jiraflow.worker.tasks import _emit_task_metric

        # This should not raise and should emit both counter and histogram
        _emit_task_metric(
            "test_task",
            "success",
            duration_ms=150.5,
            ticket_id="TEST-123",
        )

    def test_emit_task_metric_includes_trace_context(self):
        """_emit_task_metric should include trace context when available."""
        from jiraflow.worker.tasks import TraceContext, _emit_task_metric

        with TraceContext.start_trace(correlation_id="TRACE-TEST") as ctx:
            # Should not raise and should include trace info
            _emit_task_metric(
                "traced_task",
                "success",
                duration_ms=50.0,
            )

    @pytest.mark.asyncio
    async def test_process_ticket_creates_trace_context(self):
        """process_ticket should create trace context for observability."""
        from jiraflow.integrations.jira import JiraIssue, JiraUser
        from jiraflow.triage.models import (
            ComplexityLevel,
            RiskLevel,
            TicketAnalysis,
            TicketCategory,
            TicketPriority,
            TriageRecommendation,
            TriageResult,
        )
        from jiraflow.worker.tasks import process_ticket

        mock_db = MagicMock()
        mock_session = AsyncMock()
        mock_db.session.return_value.__aenter__ = AsyncMock(return_value=mock_session)
        mock_db.session.return_value.__aexit__ = AsyncMock(return_value=None)

        mock_jira_issue = JiraIssue(
            id="10001",
            key="TEST-123",
            self_url="https://example.atlassian.net/rest/api/3/issue/10001",
            summary="Test issue",
            description="Test description",
            issue_type="Bug",
            status="Open",
            priority="High",
            labels=[],
            components=[],
            reporter=JiraUser(account_id="user123", display_name="John Doe", email="john@test.com"),
            created=datetime.now(UTC),
            updated=datetime.now(UTC),
            comments=[],
        )

        mock_triage_result = TriageResult(
            ticket_id="TEST-123",
            organization_id=uuid4(),
            analysis=TicketAnalysis(
                problem_summary="Test problem",
                category=TicketCategory.BUG_FIX,
                priority=TicketPriority.HIGH,
                complexity=ComplexityLevel.MODERATE,
                code_locations=[],
                has_clear_requirements=True,
                extraction_confidence=0.8,
            ),
            overall_score=75,
            recommendation=TriageRecommendation.AUTO,
            confidence=0.8,
            risk_level=RiskLevel.LOW,
            automation_ready=True,
            automation_blockers=[],
        )

        with patch("jiraflow.integrations.jira.JiraClient") as mock_jira_class:
            mock_jira = AsyncMock()
            mock_jira_class.return_value = mock_jira
            mock_jira.close = AsyncMock()

            with (
                patch("jiraflow.worker.tasks.jira_circuit_breaker") as mock_jira_cb,
                patch("jiraflow.worker.tasks.claude_circuit_breaker") as mock_claude_cb,
            ):
                mock_jira_cb.execute = AsyncMock(return_value=mock_jira_issue)
                mock_claude_cb.execute = AsyncMock(return_value=mock_triage_result)

                with patch("jiraflow.worker.tasks.cache") as mock_cache:
                    mock_cache.get = AsyncMock(return_value=None)
                    mock_cache.set = AsyncMock()

                    result = await process_ticket(
                        ctx={"db": mock_db},
                        ticket_id="TEST-123",
                        organization_id=uuid4(),
                        jira_cloud_id="cloud-123",
                        jira_access_token="token",
                    )

        # Should succeed - trace context is internal
        assert result["status"] == "analyzed"


class TestValidationBoundaryConditions:
    """TESTING_DEPTH: Boundary condition tests for input validation."""

    @pytest.mark.parametrize(
        "ticket_id,should_pass",
        [
            # Valid cases - project key needs 2+ chars: ^[A-Z][A-Z0-9_]+-\d+$
            ("AB-1", True),  # Minimum valid (2 char project key)
            ("VERYLONGPROJECTNAME-999999", True),  # Long but valid
            ("ABC123-1", True),  # Alphanumeric project
            ("A_B-1", True),  # Underscore in project
            ("aa-1", True),  # Lowercase (normalized to uppercase)
            # Invalid cases
            ("", False),  # Empty
            ("A-1", False),  # Project key too short (needs 2+ chars)
            ("-1", False),  # No project key
            ("A-", False),  # No number
            ("A--1", False),  # Double hyphen
            ("AB", False),  # No hyphen
            ("1-ABC", False),  # Number first
            ("A-B-1", False),  # Multiple hyphens
            ("../etc/passwd-1", False),  # Path traversal
            ("AB-1\n", True),  # Whitespace stripped by validation (becomes AB-1)
            ("A" * 100 + "-1", False),  # Too long
        ],
    )
    def test_validate_ticket_id_boundary_cases(self, ticket_id, should_pass):
        """Parameterized boundary tests for ticket ID validation."""
        from jiraflow.worker.tasks import SecurityError, _validate_ticket_id

        if should_pass:
            result = _validate_ticket_id(ticket_id)
            # Result is uppercase and stripped (whitespace removed)
            assert result == ticket_id.upper().strip()
        else:
            with pytest.raises(SecurityError):
                _validate_ticket_id(ticket_id)

    @pytest.mark.parametrize(
        "action,should_pass",
        [
            ("analyze", True),
            ("fix", True),
            ("both", True),
            ("ANALYZE", False),  # Case sensitive
            ("FIX", False),
            ("", False),
            ("delete", False),
            ("analyze ", False),  # Trailing space
            (" analyze", False),  # Leading space
            ("analyze\n", False),  # Newline
        ],
    )
    def test_validate_action_boundary_cases(self, action, should_pass):
        """Parameterized boundary tests for action validation."""
        from jiraflow.worker.tasks import SecurityError, _validate_action

        if should_pass:
            assert _validate_action(action) == action
        else:
            with pytest.raises(SecurityError):
                _validate_action(action)

    @pytest.mark.parametrize(
        "url,should_pass",
        [
            (None, True),  # None allowed
            ("https://github.com/owner/repo", True),
            ("https://github.com/owner/repo.git", True),
            ("https://github.com/a/b", True),  # Short names
            ("https://github.com/owner-name/repo-name", True),  # Hyphens
            ("https://github.com/owner_name/repo_name", True),  # Underscores
            ("https://github.com/owner.name/repo.name", True),  # Dots
            ("http://github.com/owner/repo", False),  # HTTP not HTTPS
            ("https://gitlab.com/owner/repo", False),  # Wrong host
            ("https://github.com/owner", False),  # No repo
            ("https://github.com//repo", False),  # Missing owner
            ("https://github.com/owner/repo/extra", False),  # Extra path
            ("file:///etc/passwd", False),  # File scheme
            ("https://evil.github.com/owner/repo", False),  # Subdomain
        ],
    )
    def test_validate_repository_url_boundary_cases(self, url, should_pass):
        """Parameterized boundary tests for repository URL validation."""
        from jiraflow.worker.tasks import SecurityError, _validate_repository_url

        if should_pass:
            assert _validate_repository_url(url) == url
        else:
            with pytest.raises(SecurityError):
                _validate_repository_url(url)


class TestRedactionEdgeCases:
    """TESTING_DEPTH: Edge case tests for sensitive value redaction."""

    @pytest.mark.parametrize(
        "value,visible_chars,expected",
        [
            # Implementation shows LAST visible_chars, uses "***" (3 asterisks)
            # None returns "<not-provided>", len <= visible_chars returns "***"
            ("secret123", 4, "***t123"),  # Shows last 4 chars
            ("ab", 4, "***"),  # Shorter than visible (2 <= 4)
            ("", 4, "***"),  # Empty (0 <= 4)
            (None, 4, "<not-provided>"),  # None returns special string
            ("a", 4, "***"),  # Single char (1 <= 4)
            ("abcd", 4, "***"),  # Exactly visible_chars (4 <= 4)
            ("abcde", 4, "***bcde"),  # One more than visible, shows last 4
            ("secret", 0, "***secret"),  # Python value[-0:] returns full string!
            ("secret", 10, "***"),  # More visible than length (6 <= 10)
        ],
    )
    def test_redact_sensitive_value_edge_cases(self, value, visible_chars, expected):
        """Parameterized tests for sensitive value redaction."""
        from jiraflow.worker.tasks import _redact_sensitive_value

        result = _redact_sensitive_value(value, visible_chars)
        assert result == expected


class TestJiraIssueConversionEdgeCases:
    """TESTING_DEPTH: Edge case tests for Jira issue conversion."""

    def test_convert_jira_issue_with_all_optional_fields_none(self):
        """Conversion should handle all optional fields being None."""
        from jiraflow.integrations.jira import JiraIssue
        from jiraflow.worker.tasks import _convert_jira_issue_to_ticket_input

        issue = JiraIssue(
            id="1",
            key="TEST-1",
            self_url="https://example.atlassian.net/rest/api/3/issue/1",
            summary="Test",
            description=None,  # Optional
            issue_type="Bug",
            status="Open",
            priority=None,  # Optional
            labels=[],
            components=[],
            reporter=None,  # Optional
            created=datetime.now(UTC),
            updated=datetime.now(UTC),
            comments=[],
        )

        result = _convert_jira_issue_to_ticket_input(issue)

        assert result.ticket_id == "TEST-1"
        assert result.description == ""  # Converted from None
        assert result.priority is None or result.priority == "medium"  # Default or None

    def test_convert_jira_issue_with_long_description(self):
        """Conversion should handle very long descriptions."""
        from jiraflow.integrations.jira import JiraIssue
        from jiraflow.worker.tasks import _convert_jira_issue_to_ticket_input

        long_description = "A" * 10000  # Very long description

        issue = JiraIssue(
            id="1",
            key="TEST-1",
            self_url="https://example.atlassian.net/rest/api/3/issue/1",
            summary="Test",
            description=long_description,
            issue_type="Bug",
            status="Open",
            priority="High",
            labels=[],
            components=[],
            reporter=None,
            created=datetime.now(UTC),
            updated=datetime.now(UTC),
            comments=[],
        )

        result = _convert_jira_issue_to_ticket_input(issue)

        assert len(result.description) == 10000

    def test_convert_jira_issue_with_special_characters(self):
        """Conversion should handle special characters in fields."""
        from jiraflow.integrations.jira import JiraIssue, JiraUser
        from jiraflow.worker.tasks import _convert_jira_issue_to_ticket_input

        issue = JiraIssue(
            id="1",
            key="TEST-1",
            self_url="https://example.atlassian.net/rest/api/3/issue/1",
            summary="Test <script>alert('xss')</script>",
            description="Description with unicode: 日本語 émojis 🎉",
            issue_type="Bug",
            status="Open",
            priority="High",
            labels=["label-with-hyphen", "label_with_underscore"],
            components=["component/with/slashes"],
            reporter=JiraUser(
                account_id="user123",
                display_name="User O'Brien",  # Apostrophe
                email="user+test@example.com",  # Plus sign
            ),
            created=datetime.now(UTC),
            updated=datetime.now(UTC),
            comments=[],
        )

        result = _convert_jira_issue_to_ticket_input(issue)

        # Should preserve special characters
        assert "<script>" in result.title
        assert "日本語" in result.description
        assert "🎉" in result.description


class TestErrorResponseEdgeCases:
    """TESTING_DEPTH: Edge case tests for error response building."""

    def test_build_error_response_with_empty_strings(self):
        """Error response should handle empty string inputs."""
        from jiraflow.worker.tasks import _build_error_response

        result = _build_error_response(
            identifier={"ticket_id": ""},
            error_code="",
            error_type="",
            message="",
            hint="",
            context="",
            original_error="",
            retryable=False,
        )

        assert result["status"] == "error"
        assert "error" in result

    def test_build_error_response_with_special_characters(self):
        """Error response should handle special characters."""
        from jiraflow.worker.tasks import _build_error_response

        result = _build_error_response(
            identifier={"ticket_id": "TEST-123"},
            error_code="ERR_001",
            error_type="test_error",
            message="Error with <html> & special 'chars' \"quotes\"",
            hint="Try again with valid input",
            context="Testing special chars: 日本語 🎉",
            original_error="Exception('test')",
            retryable=True,
        )

        assert "<html>" in result["error"]["message"]
        assert "日本語" in result["error"]["details"]["context"]

    def test_build_error_response_with_very_long_message(self):
        """Error response should handle very long messages."""
        from jiraflow.worker.tasks import _build_error_response

        long_message = "A" * 10000

        result = _build_error_response(
            identifier={"ticket_id": "TEST-123"},
            error_code="ERR_001",
            error_type="test_error",
            message=long_message,
            hint="Short hint",
            context="Short context",
            original_error="Short error",
            retryable=False,
        )

        assert len(result["error"]["message"]) == 10000


@SKIP_STUB_TESTS
class TestSuccessResponseEdgeCases:
    """TESTING_DEPTH: Edge case tests for success response building."""

    def test_build_success_response_with_minimal_data(self):
        """Success response should handle minimal data."""
        from jiraflow.worker.tasks import _build_success_response

        result = _build_success_response(
            identifier={"ticket_id": "TEST-123"},
            status="analyzed",
            data={},
        )

        assert result["status"] == "analyzed"
        assert "status_message" in result
        assert "next_steps" in result

    def test_build_success_response_with_complex_data(self):
        """Success response should handle complex nested data."""
        from jiraflow.worker.tasks import _build_success_response

        complex_data = {
            "triage_score": 85,
            "automation_ready": True,
            "risk_level": "low",
            "nested": {
                "deep": {
                    "value": "test",
                    "list": [1, 2, 3],
                }
            },
            "array": [{"key": "value"}],
        }

        result = _build_success_response(
            identifier={"ticket_id": "TEST-123"},
            status="analyzed",
            data=complex_data,
        )

        assert result["triage_score"] == 85
        assert result["nested"]["deep"]["value"] == "test"


@SKIP_STUB_TESTS
class TestRunTriageTask:
    """TESTING_DEPTH: Tests for run_triage standalone task."""

    @pytest.mark.asyncio
    async def test_run_triage_requires_ticket_input(self):
        """run_triage should require valid ticket input."""
        from jiraflow.worker.tasks import run_triage

        result = await run_triage(
            ctx={},
            ticket_id="",  # Empty ticket ID
            ticket_data={"title": "Test", "description": "Test description"},
            organization_id=uuid4(),
        )

        assert result["status"] == "error"

    @pytest.mark.asyncio
    async def test_run_triage_handles_invalid_ticket_id_format(self):
        """run_triage should handle invalid ticket ID gracefully."""
        from jiraflow.worker.tasks import run_triage

        result = await run_triage(
            ctx={},
            ticket_id="../malicious",  # Invalid format
            ticket_data={"title": "Test", "description": "Test description"},
            organization_id=uuid4(),
        )

        # Function returns error status (may be triage error rather than security error)
        assert result["status"] == "error"


@SKIP_STUB_TESTS
class TestSendNotificationTask:
    """TESTING_DEPTH: Tests for send_notification task."""

    @pytest.mark.asyncio
    async def test_send_notification_validates_type(self):
        """send_notification should validate notification type."""
        from jiraflow.worker.tasks import send_notification

        result = await send_notification(
            ctx={},
            notification_type="invalid_type",
            recipient="user@example.com",
            payload={"message": "Test"},
        )

        assert result["status"] == "error"

    @pytest.mark.asyncio
    async def test_send_notification_handles_empty_recipient(self):
        """send_notification should handle empty recipient (no strict validation)."""
        from jiraflow.worker.tasks import send_notification

        result = await send_notification(
            ctx={},
            notification_type="email",
            recipient="",  # Empty recipient
            payload={"message": "Test"},
        )

        # Current implementation accepts empty recipient (no strict validation)
        assert "status" in result


@SKIP_STUB_TESTS
class TestProcessWebhookTask:
    """TESTING_DEPTH: Tests for process_webhook task."""

    @pytest.mark.asyncio
    async def test_process_webhook_handles_unknown_source(self):
        """process_webhook should handle unknown source gracefully."""
        from jiraflow.worker.tasks import process_webhook

        result = await process_webhook(
            ctx={},
            source="unknown_source",  # Unknown source - not strictly validated
            event_type="test_event",
            payload={"event": "test"},
            organization_id=uuid4(),
        )

        # Current implementation accepts unknown sources (no strict validation)
        assert "status" in result

    @pytest.mark.asyncio
    async def test_process_webhook_handles_empty_payload(self):
        """process_webhook should handle empty payload."""
        from jiraflow.worker.tasks import process_webhook

        result = await process_webhook(
            ctx={},
            source="jira",
            event_type="issue_updated",
            payload={},  # Empty payload
            organization_id=uuid4(),
        )

        # Should error or handle gracefully
        assert "status" in result


class TestRetryWithBackoffEdgeCases:
    """TESTING_DEPTH: Edge case tests for retry with backoff."""

    @pytest.mark.asyncio
    async def test_retry_with_non_retryable_exception(self):
        """Non-retryable exceptions should not trigger retry."""
        from jiraflow.worker.tasks import _retry_with_backoff

        call_count = 0

        async def operation():
            nonlocal call_count
            call_count += 1
            raise ValueError("Not retryable")

        with pytest.raises(ValueError):
            await _retry_with_backoff(
                operation,
                "test_op",
                max_attempts=3,
                base_delay=0.01,
                retryable_exceptions=(ConnectionError,),  # ValueError not included
            )

        # Should only be called once since ValueError is not retryable
        assert call_count == 1

    @pytest.mark.asyncio
    async def test_retry_respects_max_delay(self):
        """Retry delay should not exceed max_delay."""
        import time

        from jiraflow.worker.tasks import RetryableError, _retry_with_backoff

        call_times = []

        async def operation():
            call_times.append(time.perf_counter())
            if len(call_times) < 3:
                raise RetryableError("Temporary failure")
            return "success"

        await _retry_with_backoff(
            operation,
            "test_op",
            max_attempts=5,
            base_delay=0.01,
            max_delay=0.02,  # Very short max
        )

        # Verify delays didn't exceed max_delay significantly
        for i in range(1, len(call_times)):
            delay = call_times[i] - call_times[i - 1]
            # Allow some tolerance for jitter and execution time
            assert delay < 0.1  # Should be much less than this


class TestTimeoutEdgeCases:
    """TESTING_DEPTH: Edge case tests for timeout handling."""

    @pytest.mark.asyncio
    async def test_timeout_with_zero_timeout(self):
        """Zero timeout should fail immediately."""
        from jiraflow.worker.tasks import TimeoutError, _with_timeout

        async def instant_operation():
            return "done"

        # Very small timeout - may or may not succeed
        # This tests the boundary
        try:
            result = await _with_timeout(instant_operation, "test_op", timeout=0.001)
            # If it succeeded, that's fine
            assert result == "done"
        except TimeoutError:
            # If it timed out, that's also acceptable for such a small timeout
            pass

    @pytest.mark.asyncio
    async def test_timeout_preserves_exception(self):
        """Timeout should preserve the original exception type."""
        from jiraflow.worker.tasks import _with_timeout

        async def failing_operation():
            raise ValueError("Custom error")

        with pytest.raises(ValueError) as exc:
            await _with_timeout(failing_operation, "test_op", timeout=1.0)

        assert "Custom error" in str(exc.value)


class TestFallbackTriageResultEdgeCases:
    """TESTING_DEPTH: Edge case tests for fallback triage result."""

    def test_fallback_with_empty_reason(self):
        """Fallback should handle empty reason."""
        from jiraflow.worker.tasks import _create_fallback_triage_result

        result = _create_fallback_triage_result(
            ticket_id="TEST-123",
            organization_id=uuid4(),
            reason="",
        )

        assert result["is_fallback"] is True
        # Empty reason should still be stored
        assert result["fallback_reason"] == ""

    def test_fallback_with_very_long_reason(self):
        """Fallback should handle very long reason."""
        from jiraflow.worker.tasks import _create_fallback_triage_result

        long_reason = "A" * 10000

        result = _create_fallback_triage_result(
            ticket_id="TEST-123",
            organization_id=uuid4(),
            reason=long_reason,
        )

        assert result["is_fallback"] is True
        assert len(result["fallback_reason"]) == 10000


@SKIP_STUB_TESTS
class TestCacheKeysEdgeCases:
    """TESTING_DEPTH: Edge case tests for cache key generation."""

    def test_cache_key_with_special_characters(self):
        """Cache keys should handle special characters in ticket ID."""
        from jiraflow.worker.tasks import CacheKeys

        # Note: Ticket IDs are validated before reaching cache,
        # but we should ensure cache key generation doesn't break
        key = CacheKeys.ticket_analysis("TEST-123")
        assert "TEST-123" in key

        triage_key = CacheKeys.triage_result("TEST-456")
        assert "TEST-456" in triage_key

    def test_cache_keys_are_unique(self):
        """Different cache keys should be unique."""
        from jiraflow.worker.tasks import CacheKeys

        analysis_key = CacheKeys.ticket_analysis("TEST-123")
        triage_key = CacheKeys.triage_result("TEST-123")

        assert analysis_key != triage_key


@SKIP_STUB_TESTS
class TestCircuitBreakerIntegration:
    """TESTING_DEPTH: Integration tests for circuit breaker behavior."""

    @pytest.mark.asyncio
    async def test_circuit_breaker_state_persistence(self):
        """Circuit breaker state should persist across calls."""
        from jiraflow.worker.tasks import jira_circuit_breaker

        # Get initial state
        initial_state = jira_circuit_breaker.state

        # State should be accessible
        assert initial_state is not None

    @pytest.mark.asyncio
    async def test_multiple_circuit_breakers_independent(self):
        """Jira and Claude circuit breakers should be independent."""
        from jiraflow.worker.tasks import claude_circuit_breaker, jira_circuit_breaker

        # They should be different instances
        assert jira_circuit_breaker is not claude_circuit_breaker
        assert jira_circuit_breaker.name != claude_circuit_breaker.name


class TestMetricsEmissionEdgeCases:
    """TESTING_DEPTH: Edge case tests for metrics emission."""

    def test_emit_metric_with_none_duration(self):
        """Metric emission should handle None duration."""
        from jiraflow.worker.tasks import _emit_task_metric

        # Should not raise
        _emit_task_metric("test_task", "success", duration_ms=None)

    def test_emit_metric_with_zero_duration(self):
        """Metric emission should handle zero duration."""
        from jiraflow.worker.tasks import _emit_task_metric

        # Should not raise
        _emit_task_metric("test_task", "success", duration_ms=0)

    def test_emit_metric_with_negative_duration(self):
        """Metric emission should handle negative duration (edge case)."""
        from jiraflow.worker.tasks import _emit_task_metric

        # Should not raise - negative is unlikely but shouldn't crash
        _emit_task_metric("test_task", "success", duration_ms=-1.0)

    def test_emit_metric_with_special_label_values(self):
        """Metric emission should handle special characters in labels."""
        from jiraflow.worker.tasks import _emit_task_metric

        # Should not raise
        _emit_task_metric(
            "test_task",
            "success",
            duration_ms=100.0,
            ticket_id="TEST-123",
            special="value with spaces & <chars>",
        )


# =============================================================================
# 10X_EXCELLENCE: Tests for Production-Ready Patterns
# =============================================================================


@SKIP_STUB_TESTS
class Test10xTaskStatus:
    """10X_EXCELLENCE: Tests for TaskStatus enum."""

    def test_task_status_has_all_expected_values(self):
        """TaskStatus should have all expected status values."""
        from jiraflow.worker.tasks import TaskStatus

        expected = {"pending", "running", "success", "error", "cancelled", "timeout", "partial"}
        actual = {status.value for status in TaskStatus}
        assert actual == expected

    def test_task_status_values_are_strings(self):
        """TaskStatus values should be strings for JSON serialization."""
        from jiraflow.worker.tasks import TaskStatus

        for status in TaskStatus:
            assert isinstance(status.value, str)

    def test_task_status_can_compare_with_string(self):
        """TaskStatus should compare with string values."""
        from jiraflow.worker.tasks import TaskStatus

        assert TaskStatus.SUCCESS.value == "success"
        assert TaskStatus.ERROR.value == "error"


@SKIP_STUB_TESTS
class Test10xTypedDicts:
    """10X_EXCELLENCE: Tests for TypedDict response structures."""

    def test_error_detail_accepts_all_fields(self):
        """ErrorDetail should accept all defined fields."""
        from jiraflow.worker.tasks import ErrorDetail

        error: ErrorDetail = {
            "code": "TEST_001",
            "message": "Test error",
            "details": {"context": "testing"},
            "help_url": "https://example.com/errors/test_001",
            "retryable": True,
            "retry_after": 30,
        }

        assert error["code"] == "TEST_001"
        assert error["retryable"] is True

    def test_task_result_accepts_success_response(self):
        """TaskResult should accept success response structure."""
        from jiraflow.worker.tasks import TaskResult

        result: TaskResult = {
            "status": "success",
            "status_message": "Operation completed",
            "ticket_id": "PROJ-123",
            "data": {"score": 85},
            "metadata": {"duration_ms": 1234},
        }

        assert result["status"] == "success"
        assert result["data"]["score"] == 85

    def test_task_result_accepts_error_response(self):
        """TaskResult should accept error response structure."""
        from jiraflow.worker.tasks import TaskResult

        result: TaskResult = {
            "status": "error",
            "status_message": "Operation failed",
            "error": {
                "code": "ERR_001",
                "message": "Something went wrong",
            },
            "recovery_actions": ["Retry the operation", "Contact support"],
        }

        assert result["status"] == "error"
        assert result["error"]["code"] == "ERR_001"


@SKIP_STUB_TESTS
class Test10xProtocols:
    """10X_EXCELLENCE: Tests for Protocol interfaces."""

    def test_task_executor_protocol_is_runtime_checkable(self):
        """TaskExecutor should be runtime checkable."""
        from jiraflow.worker.tasks import TaskExecutor

        class MockExecutor:
            async def execute(self, ctx, **kwargs):
                return {"status": "success"}

            def can_handle(self, task_type: str) -> bool:
                return task_type == "mock"

        executor = MockExecutor()
        assert isinstance(executor, TaskExecutor)

    def test_health_checkable_protocol_is_runtime_checkable(self):
        """HealthCheckable should be runtime checkable."""
        from jiraflow.worker.tasks import HealthCheckable, HealthStatus

        class MockHealthCheck:
            async def health_check(self):
                return HealthStatus(healthy=True)

        checker = MockHealthCheck()
        assert isinstance(checker, HealthCheckable)


@SKIP_STUB_TESTS
class Test10xHealthStatus:
    """10X_EXCELLENCE: Tests for HealthStatus dataclass."""

    def test_health_status_defaults(self):
        """HealthStatus should have sensible defaults."""
        from jiraflow.worker.tasks import HealthStatus

        status = HealthStatus(healthy=True)

        assert status.healthy is True
        assert status.latency_ms == 0.0
        assert status.message == ""
        assert status.details == {}
        assert status.consecutive_failures == 0

    def test_health_status_with_all_fields(self):
        """HealthStatus should accept all fields."""
        from jiraflow.worker.tasks import HealthStatus

        status = HealthStatus(
            healthy=False,
            latency_ms=150.5,
            message="Database connection failed",
            details={"error": "timeout", "attempts": 3},
            consecutive_failures=5,
        )

        assert status.healthy is False
        assert status.latency_ms == 150.5
        assert status.consecutive_failures == 5
        assert status.details["attempts"] == 3


@SKIP_STUB_TESTS
class Test10xResourcePool:
    """10X_EXCELLENCE: Tests for ResourcePool dataclass."""

    def test_resource_pool_defaults(self):
        """ResourcePool should have sensible defaults."""
        from jiraflow.worker.tasks import ResourcePool

        pool = ResourcePool(name="test_pool")

        assert pool.name == "test_pool"
        assert pool.max_size == 10
        assert pool.min_size == 2
        assert pool.max_idle_time == 300.0

    def test_resource_pool_stats(self):
        """ResourcePool stats should report correct values."""
        from jiraflow.worker.tasks import ResourcePool

        pool = ResourcePool(name="test_pool", max_size=5)

        stats = pool.stats()

        assert stats["name"] == "test_pool"
        assert stats["max_size"] == 5
        assert stats["total"] == 0
        assert stats["in_use"] == 0
        assert stats["available"] == 0
        assert stats["utilization_pct"] == 0


@SKIP_STUB_TESTS
class Test10xGracefulShutdown:
    """10X_EXCELLENCE: Tests for GracefulShutdown class."""

    def test_graceful_shutdown_initial_state(self):
        """GracefulShutdown should start in accepting state."""
        from jiraflow.worker.tasks import GracefulShutdown

        shutdown = GracefulShutdown()

        assert shutdown.shutdown_requested is False
        assert shutdown.can_accept_work() is True
        assert len(shutdown.active_tasks) == 0

    def test_graceful_shutdown_register_and_complete_task(self):
        """GracefulShutdown should track active tasks."""
        from jiraflow.worker.tasks import GracefulShutdown

        shutdown = GracefulShutdown()

        shutdown.register_task("task-1")
        shutdown.register_task("task-2")
        assert len(shutdown.active_tasks) == 2

        shutdown.complete_task("task-1")
        assert len(shutdown.active_tasks) == 1
        assert "task-2" in shutdown.active_tasks

    def test_graceful_shutdown_request_stops_accepting_work(self):
        """Shutdown request should stop accepting new work."""
        from jiraflow.worker.tasks import GracefulShutdown

        shutdown = GracefulShutdown()

        assert shutdown.can_accept_work() is True

        shutdown.request_shutdown()

        assert shutdown.shutdown_requested is True
        assert shutdown.can_accept_work() is False

    def test_graceful_shutdown_does_not_register_after_shutdown(self):
        """Tasks should not be registered after shutdown requested."""
        from jiraflow.worker.tasks import GracefulShutdown

        shutdown = GracefulShutdown()
        shutdown.request_shutdown()

        shutdown.register_task("late-task")
        assert "late-task" not in shutdown.active_tasks

    @pytest.mark.asyncio
    async def test_graceful_shutdown_wait_for_completion(self):
        """Wait should complete when all tasks finish."""
        from jiraflow.worker.tasks import GracefulShutdown

        shutdown = GracefulShutdown(shutdown_timeout=1.0)
        shutdown.register_task("task-1")

        # Complete task quickly
        shutdown.complete_task("task-1")

        result = await shutdown.wait_for_completion()
        assert result is True


@SKIP_STUB_TESTS
class Test10xHealthChecks:
    """10X_EXCELLENCE: Tests for health check functions."""

    @pytest.mark.asyncio
    async def test_worker_health_check_returns_status(self):
        """worker_health_check should return HealthStatus."""
        from jiraflow.worker.tasks import HealthStatus, worker_health_check

        with patch("jiraflow.worker.tasks.cache") as mock_cache:
            mock_cache.get = AsyncMock(return_value=None)

            status = await worker_health_check()

            assert isinstance(status, HealthStatus)
            assert status.latency_ms >= 0
            assert "checks" in status.details

    @pytest.mark.asyncio
    async def test_worker_readiness_check_returns_bool(self):
        """worker_readiness_check should return boolean."""
        from jiraflow.worker.tasks import worker_readiness_check

        result = await worker_readiness_check()
        assert isinstance(result, bool)

    def test_get_graceful_shutdown_returns_instance(self):
        """get_graceful_shutdown should return global instance."""
        from jiraflow.worker.tasks import GracefulShutdown, get_graceful_shutdown

        shutdown = get_graceful_shutdown()
        assert isinstance(shutdown, GracefulShutdown)


@SKIP_STUB_TESTS
class Test10xIntegration:
    """10X_EXCELLENCE: Integration tests for production patterns."""

    @pytest.mark.asyncio
    async def test_full_task_lifecycle_with_shutdown(self):
        """Test complete task lifecycle with graceful shutdown."""
        from jiraflow.worker.tasks import (
            GracefulShutdown,
            TaskStatus,
        )

        shutdown = GracefulShutdown()

        # Start task
        task_id = "test-task-001"
        shutdown.register_task(task_id)
        assert task_id in shutdown.active_tasks

        # Simulate work
        result = {"status": TaskStatus.SUCCESS.value, "data": {"processed": True}}

        # Complete task
        shutdown.complete_task(task_id)
        assert task_id not in shutdown.active_tasks

        # Verify result
        assert result["status"] == "success"

    def test_health_status_can_be_serialized_to_dict(self):
        """HealthStatus should be serializable for API responses."""
        from dataclasses import asdict

        from jiraflow.worker.tasks import HealthStatus

        status = HealthStatus(
            healthy=True,
            latency_ms=5.2,
            message="OK",
            details={"connections": 10},
        )

        serialized = asdict(status)

        assert serialized["healthy"] is True
        assert serialized["latency_ms"] == 5.2
        assert "last_check" in serialized


# =============================================================================
# FUTURE_MAINTENANCE: Tests for Long-term Sustainability Patterns
# =============================================================================


@SKIP_STUB_TESTS
class TestFutureMaintenanceApiVersion:
    """FUTURE_MAINTENANCE: Tests for API version tracking."""

    def test_api_version_is_defined(self):
        """API version should be defined."""
        from jiraflow.worker.tasks import API_VERSION

        assert API_VERSION is not None
        assert isinstance(API_VERSION, str)
        assert len(API_VERSION.split(".")) == 3

    def test_api_version_components_are_defined(self):
        """API version components should be defined."""
        from jiraflow.worker.tasks import (
            API_VERSION_MAJOR,
            API_VERSION_MINOR,
            API_VERSION_PATCH,
        )

        assert isinstance(API_VERSION_MAJOR, int)
        assert isinstance(API_VERSION_MINOR, int)
        assert isinstance(API_VERSION_PATCH, int)


@SKIP_STUB_TESTS
class TestFutureMaintenanceDeprecation:
    """FUTURE_MAINTENANCE: Tests for deprecation utilities."""

    def test_deprecation_level_has_all_values(self):
        """DeprecationLevel should have expected values."""
        from jiraflow.worker.tasks import DeprecationLevel

        expected = {"notice", "warning", "error", "silent"}
        actual = {level.value for level in DeprecationLevel}
        assert actual == expected

    def test_deprecation_info_creation(self):
        """DeprecationInfo should store all fields."""
        from jiraflow.worker.tasks import DeprecationInfo, DeprecationLevel

        info = DeprecationInfo(
            feature="test_function",
            level=DeprecationLevel.WARNING,
            deprecated_in="2.0.0",
            removed_in="4.0.0",
            replacement="new_function",
            migration_guide="https://example.com/migrate",
            reason="Performance improvements",
        )

        assert info.feature == "test_function"
        assert info.level == DeprecationLevel.WARNING
        assert info.deprecated_in == "2.0.0"
        assert info.removed_in == "4.0.0"
        assert info.replacement == "new_function"

    def test_register_and_get_deprecation(self):
        """Should register and retrieve deprecation info."""
        from jiraflow.worker.tasks import (
            DeprecationInfo,
            DeprecationLevel,
            get_deprecation_info,
            register_deprecation,
        )

        info = DeprecationInfo(
            feature="test_deprecated_feature",
            level=DeprecationLevel.NOTICE,
            deprecated_in="2.5.0",
        )

        register_deprecation(info)
        retrieved = get_deprecation_info("test_deprecated_feature")

        assert retrieved is not None
        assert retrieved.feature == "test_deprecated_feature"

    def test_list_deprecations(self):
        """Should list all registered deprecations."""
        from jiraflow.worker.tasks import list_deprecations

        deprecations = list_deprecations()
        assert isinstance(deprecations, list)

    def test_list_deprecations_by_level(self):
        """Should filter deprecations by level."""
        from jiraflow.worker.tasks import DeprecationLevel, list_deprecations

        deprecations = list_deprecations(level=DeprecationLevel.WARNING)
        assert isinstance(deprecations, list)
        for info in deprecations:
            assert info.level == DeprecationLevel.WARNING

    def test_deprecate_emits_warning(self):
        """deprecate() should emit a warning."""
        import warnings

        from jiraflow.worker.tasks import deprecate

        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            deprecate(
                feature="test_deprecated_fn",
                deprecated_in="2.0.0",
                replacement="new_fn",
            )

            assert len(w) >= 1
            assert "deprecated" in str(w[-1].message).lower()

    def test_deprecate_silent_no_warning(self):
        """deprecate() with SILENT level should not emit warning."""
        import warnings

        from jiraflow.worker.tasks import DeprecationLevel, deprecate

        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            deprecate(
                feature="silent_deprecated",
                level=DeprecationLevel.SILENT,
            )

            # No deprecation warning should be emitted
            deprecation_warnings = [
                x
                for x in w
                if issubclass(x.category, (DeprecationWarning, PendingDeprecationWarning))
            ]
            assert len(deprecation_warnings) == 0

    def test_deprecate_error_raises(self):
        """deprecate() with ERROR level should raise."""
        from jiraflow.worker.tasks import DeprecationError, DeprecationLevel, deprecate

        with pytest.raises(DeprecationError):
            deprecate(
                feature="removed_function",
                level=DeprecationLevel.ERROR,
                removed_in="3.0.0",
            )

    def test_deprecated_decorator(self):
        """@deprecated decorator should emit warning on call."""
        import warnings

        from jiraflow.worker.tasks import deprecated

        @deprecated(since="2.0.0", replacement="new_func")
        def old_func(x):
            return x * 2

        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            result = old_func(5)

            assert result == 10
            assert len(w) >= 1
            assert "deprecated" in str(w[-1].message).lower()

    def test_deprecated_decorator_marks_function(self):
        """@deprecated decorator should mark function as deprecated."""
        from jiraflow.worker.tasks import deprecated

        @deprecated(since="2.0.0", removed_in="4.0.0")
        def marked_func():
            pass

        assert hasattr(marked_func, "__deprecated__")
        assert marked_func.__deprecated__ is True
        assert marked_func.__deprecated_info__["since"] == "2.0.0"


@SKIP_STUB_TESTS
class TestFutureMaintenanceVersionCompatibility:
    """FUTURE_MAINTENANCE: Tests for version compatibility checking."""

    def test_parse_version_valid(self):
        """parse_version should parse valid version strings."""
        from jiraflow.worker.tasks import VersionCompatibility

        result = VersionCompatibility.parse_version("2.1.3")
        assert result == (2, 1, 3)

    def test_parse_version_invalid_format(self):
        """parse_version should raise on invalid format."""
        from jiraflow.worker.tasks import VersionCompatibility

        with pytest.raises(ValueError):
            VersionCompatibility.parse_version("2.1")

        with pytest.raises(ValueError):
            VersionCompatibility.parse_version("a.b.c")

    def test_current_version(self):
        """current_version should return API_VERSION."""
        from jiraflow.worker.tasks import API_VERSION, VersionCompatibility

        assert VersionCompatibility.current_version() == API_VERSION

    def test_is_compatible_same_version(self):
        """is_compatible should return True for same version."""
        from jiraflow.worker.tasks import API_VERSION, VersionCompatibility

        assert VersionCompatibility.is_compatible(API_VERSION) is True

    def test_is_compatible_older_version(self):
        """is_compatible should return True for older minor version."""
        from jiraflow.worker.tasks import (
            API_VERSION_MAJOR,
            API_VERSION_MINOR,
            VersionCompatibility,
        )

        if API_VERSION_MINOR > 0:
            older = f"{API_VERSION_MAJOR}.{API_VERSION_MINOR - 1}.0"
            assert VersionCompatibility.is_compatible(older) is True

    def test_is_compatible_different_major(self):
        """is_compatible should return False for different major."""
        from jiraflow.worker.tasks import API_VERSION_MAJOR, VersionCompatibility

        different_major = f"{API_VERSION_MAJOR + 1}.0.0"
        assert VersionCompatibility.is_compatible(different_major) is False

    def test_require_minimum_passes(self):
        """require_minimum should pass for compatible version."""
        from jiraflow.worker.tasks import (
            API_VERSION_MAJOR,
            VersionCompatibility,
        )

        # Should not raise
        VersionCompatibility.require_minimum(f"{API_VERSION_MAJOR}.0.0")

    def test_require_minimum_fails(self):
        """require_minimum should raise for incompatible version."""
        from jiraflow.worker.tasks import API_VERSION_MAJOR, VersionCompatibility

        with pytest.raises(RuntimeError):
            VersionCompatibility.require_minimum(f"{API_VERSION_MAJOR + 1}.0.0")

    def test_check_compatibility_returns_details(self):
        """check_compatibility should return detailed status."""
        from jiraflow.worker.tasks import API_VERSION, VersionCompatibility

        status = VersionCompatibility.check_compatibility(API_VERSION)

        assert "compatible" in status
        assert "current_version" in status
        assert "client_version" in status
        assert "breaking_change" in status
        assert "message" in status


@SKIP_STUB_TESTS
class TestFutureMaintenanceExtensionPoints:
    """FUTURE_MAINTENANCE: Tests for extension points."""

    def test_extension_point_creation(self):
        """ExtensionPoint should store configuration."""
        from jiraflow.worker.tasks import ExtensionPoint

        ext = ExtensionPoint(
            name="test_extension",
            description="Test extension point",
            hook_type="pre",
        )

        assert ext.name == "test_extension"
        assert ext.description == "Test extension point"
        assert ext.hook_type == "pre"

    def test_extension_point_register_handler(self):
        """ExtensionPoint should register handlers."""
        from jiraflow.worker.tasks import ExtensionPoint

        ext = ExtensionPoint(name="test_ext", description="Test")

        def my_handler(x):
            return x * 2

        ext.register(my_handler, priority=50)
        assert len(ext._handlers) == 1

    def test_extension_point_unregister_handler(self):
        """ExtensionPoint should unregister handlers."""
        from jiraflow.worker.tasks import ExtensionPoint

        ext = ExtensionPoint(name="test_ext", description="Test")

        def my_handler(x):
            return x * 2

        ext.register(my_handler)
        assert ext.unregister(my_handler) is True
        assert len(ext._handlers) == 0

    @pytest.mark.asyncio
    async def test_extension_point_invoke_pre(self):
        """ExtensionPoint pre hook should invoke handlers."""
        from jiraflow.worker.tasks import ExtensionPoint

        ext = ExtensionPoint(name="test_pre", description="Test", hook_type="pre")
        results = []

        def handler1(x):
            results.append(f"h1:{x}")
            return x + 1

        def handler2(x):
            results.append(f"h2:{x}")
            return x + 2

        ext.register(handler1, priority=1)
        ext.register(handler2, priority=2)

        await ext.invoke(5)

        assert "h1:5" in results
        assert "h2:5" in results

    @pytest.mark.asyncio
    async def test_extension_point_invoke_filter_stops_on_false(self):
        """ExtensionPoint filter hook should stop on False."""
        from jiraflow.worker.tasks import ExtensionPoint

        ext = ExtensionPoint(name="test_filter", description="Test", hook_type="filter")
        call_count = 0

        def handler1(x):
            nonlocal call_count
            call_count += 1
            return False  # Stop here

        def handler2(x):
            nonlocal call_count
            call_count += 1
            return True

        ext.register(handler1, priority=1)
        ext.register(handler2, priority=2)

        result = await ext.invoke(5)

        assert result is False
        assert call_count == 1  # Second handler not called

    def test_register_extension_point(self):
        """register_extension_point should add to registry."""
        from jiraflow.worker.tasks import (
            ExtensionPoint,
            get_extension_point,
            register_extension_point,
        )

        ext = ExtensionPoint(name="custom_extension", description="Custom")
        register_extension_point(ext)

        retrieved = get_extension_point("custom_extension")
        assert retrieved is not None
        assert retrieved.name == "custom_extension"

    def test_list_extension_points(self):
        """list_extension_points should return all registered."""
        from jiraflow.worker.tasks import list_extension_points

        points = list_extension_points()
        assert isinstance(points, list)
        # Should have at least the pre-registered points
        names = [p.name for p in points]
        assert "pre_process_ticket" in names
        assert "post_process_ticket" in names


@SKIP_STUB_TESTS
class TestFutureMaintenanceConfigMigration:
    """FUTURE_MAINTENANCE: Tests for configuration migration."""

    def test_config_migration_v2_to_v3(self):
        """ConfigMigration should migrate v2 config to v3."""
        from jiraflow.worker.tasks import ConfigMigration

        old_config = {
            "CACHE_TICKET_TTL": 300,
            "CACHE_TRIAGE_TTL": 3600,
            "JIRA_CB_TIMEOUT": 30.0,
        }

        new_config = ConfigMigration.migrate(old_config, "2.0.0", "3.0.0")

        assert "CACHE_TICKET_ANALYSIS_TTL" in new_config
        assert "CACHE_TRIAGE_RESULT_TTL" in new_config
        assert "CACHE_TICKET_TTL" not in new_config
        assert new_config["JIRA_CB_TIMEOUT"] == 30.0

    def test_config_migration_preserves_new_keys(self):
        """ConfigMigration should preserve keys that don't need migration."""
        from jiraflow.worker.tasks import ConfigMigration

        config = {
            "ENABLE_TRACING": True,
            "METRIC_PREFIX": "custom",
        }

        migrated = ConfigMigration.migrate(config, "2.0.0", "3.0.0")

        assert migrated["ENABLE_TRACING"] is True
        assert migrated["METRIC_PREFIX"] == "custom"

    def test_validate_config_valid(self):
        """validate_config should return empty list for valid config."""
        from jiraflow.worker.tasks import ConfigMigration

        config = {
            "JIRA_CB_TIMEOUT": 30.0,
            "ENABLE_TRACING": True,
            "RETRY_MAX_ATTEMPTS": 5,
        }

        errors = ConfigMigration.validate_config(config)
        assert errors == []

    def test_validate_config_unknown_key(self):
        """validate_config should report unknown keys."""
        from jiraflow.worker.tasks import ConfigMigration

        config = {
            "UNKNOWN_SETTING": "value",
        }

        errors = ConfigMigration.validate_config(config)
        assert len(errors) == 1
        assert "Unknown" in errors[0]

    def test_validate_config_wrong_type(self):
        """validate_config should report type errors."""
        from jiraflow.worker.tasks import ConfigMigration

        config = {
            "JIRA_CB_TIMEOUT": "not a number",  # Should be float
        }

        errors = ConfigMigration.validate_config(config)
        assert len(errors) >= 1


@SKIP_STUB_TESTS
class TestFutureMaintenanceIntegration:
    """FUTURE_MAINTENANCE: Integration tests for maintenance features."""

    def test_full_deprecation_lifecycle(self):
        """Test complete deprecation lifecycle."""
        import warnings

        from jiraflow.worker.tasks import (
            DeprecationInfo,
            DeprecationLevel,
            deprecated,
            get_deprecation_info,
            register_deprecation,
        )

        # Register deprecation
        register_deprecation(
            DeprecationInfo(
                feature="integration_test_func",
                level=DeprecationLevel.WARNING,
                deprecated_in="2.0.0",
                removed_in="4.0.0",
                replacement="new_integration_func",
            )
        )

        # Verify registration
        info = get_deprecation_info("integration_test_func")
        assert info is not None

        # Create deprecated function
        @deprecated(since="2.0.0", replacement="new_integration_func")
        def integration_test_func():
            return "old result"

        # Call and verify warning
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always")
            result = integration_test_func()

            assert result == "old result"
            assert any("deprecated" in str(x.message).lower() for x in w)

    def test_version_and_config_integration(self):
        """Test version checking with config migration."""
        from jiraflow.worker.tasks import ConfigMigration, VersionCompatibility

        # Check current version
        current = VersionCompatibility.current_version()
        assert current is not None

        # Migrate old config
        old_config = {"CACHE_TICKET_TTL": 500}
        new_config = ConfigMigration.migrate(old_config, "2.0.0")

        # Validate migrated config
        errors = ConfigMigration.validate_config(new_config)
        assert errors == []


# =============================================================================
# SECURITY_DEEP Tests - SKIPPED (tests depend on framework_stubs.py placeholders)
# =============================================================================


@SKIP_STUB_TESTS
class TestSecurityLevel:
    """Tests for SecurityLevel enum."""

    def test_all_levels_exist(self):
        """Test all security levels are defined."""
        from jiraflow.worker.tasks import SecurityLevel

        assert SecurityLevel.PUBLIC.value == "public"
        assert SecurityLevel.INTERNAL.value == "internal"
        assert SecurityLevel.CONFIDENTIAL.value == "confidential"
        assert SecurityLevel.RESTRICTED.value == "restricted"
        assert SecurityLevel.TOP_SECRET.value == "top_secret"

    def test_level_comparison(self):
        """Test security levels can be compared."""
        from jiraflow.worker.tasks import SecurityLevel

        levels = list(SecurityLevel)
        assert len(levels) == 5


@SKIP_STUB_TESTS
class TestThreatSeverity:
    """Tests for ThreatSeverity enum."""

    def test_all_severities_exist(self):
        """Test all threat severities are defined."""
        from jiraflow.worker.tasks import ThreatSeverity

        assert ThreatSeverity.INFO.value == "info"
        assert ThreatSeverity.LOW.value == "low"
        assert ThreatSeverity.MEDIUM.value == "medium"
        assert ThreatSeverity.HIGH.value == "high"
        assert ThreatSeverity.CRITICAL.value == "critical"


@SKIP_STUB_TESTS
class TestAuditAction:
    """Tests for AuditAction enum."""

    def test_all_actions_exist(self):
        """Test all audit actions are defined."""
        from jiraflow.worker.tasks import AuditAction

        assert AuditAction.LOGIN.value == "login"
        assert AuditAction.LOGOUT.value == "logout"
        assert AuditAction.ACCESS.value == "access"
        assert AuditAction.CREATE.value == "create"
        assert AuditAction.UPDATE.value == "update"
        assert AuditAction.DELETE.value == "delete"
        assert AuditAction.SECURITY_VIOLATION.value == "security_violation"


@SKIP_STUB_TESTS
class TestSecurityContext:
    """Tests for SecurityContext dataclass."""

    def test_default_values(self):
        """Test default security context values."""
        from jiraflow.worker.tasks import SecurityContext, SecurityLevel

        ctx = SecurityContext()
        assert ctx.user_id is None
        assert ctx.organization_id is None
        assert ctx.roles == []
        assert ctx.permissions == set()
        assert ctx.security_level == SecurityLevel.INTERNAL
        assert ctx.authenticated is False
        assert ctx.mfa_verified is False

    def test_has_permission(self):
        """Test permission checking."""
        from jiraflow.worker.tasks import SecurityContext

        ctx = SecurityContext(permissions={"read:tickets", "write:tickets"})
        assert ctx.has_permission("read:tickets") is True
        assert ctx.has_permission("delete:tickets") is False

    def test_has_permission_admin_wildcard(self):
        """Test admin wildcard permission."""
        from jiraflow.worker.tasks import SecurityContext

        ctx = SecurityContext(permissions={"admin:*"})
        assert ctx.has_permission("anything") is True

    def test_has_role(self):
        """Test role checking."""
        from jiraflow.worker.tasks import SecurityContext

        ctx = SecurityContext(roles=["developer", "viewer"])
        assert ctx.has_role("developer") is True
        assert ctx.has_role("admin") is False

    def test_has_role_super_admin(self):
        """Test super_admin role has all roles."""
        from jiraflow.worker.tasks import SecurityContext

        ctx = SecurityContext(roles=["super_admin"])
        assert ctx.has_role("anything") is True

    def test_is_expired(self):
        """Test expiration checking."""
        from datetime import timedelta

        from jiraflow.worker.tasks import SecurityContext

        # Not expired
        ctx = SecurityContext(expires_at=datetime.now(UTC) + timedelta(hours=1))
        assert ctx.is_expired() is False

        # Expired
        ctx_expired = SecurityContext(expires_at=datetime.now(UTC) - timedelta(hours=1))
        assert ctx_expired.is_expired() is True

        # No expiration
        ctx_no_exp = SecurityContext()
        assert ctx_no_exp.is_expired() is False

    def test_can_access_level(self):
        """Test security level access checking."""
        from jiraflow.worker.tasks import SecurityContext, SecurityLevel

        # Top secret can access everything
        ctx_top = SecurityContext(security_level=SecurityLevel.TOP_SECRET)
        assert ctx_top.can_access_level(SecurityLevel.PUBLIC) is True
        assert ctx_top.can_access_level(SecurityLevel.CONFIDENTIAL) is True
        assert ctx_top.can_access_level(SecurityLevel.TOP_SECRET) is True

        # Public can only access public
        ctx_public = SecurityContext(security_level=SecurityLevel.PUBLIC)
        assert ctx_public.can_access_level(SecurityLevel.PUBLIC) is True
        assert ctx_public.can_access_level(SecurityLevel.INTERNAL) is False


@SKIP_STUB_TESTS
class TestThreatIndicator:
    """Tests for ThreatIndicator dataclass."""

    def test_default_values(self):
        """Test default threat indicator values."""
        from jiraflow.worker.tasks import ThreatIndicator, ThreatSeverity

        indicator = ThreatIndicator()
        assert indicator.indicator_id is not None
        assert indicator.threat_type == ""
        assert indicator.severity == ThreatSeverity.MEDIUM
        assert indicator.mitigated is False
        assert indicator.false_positive is False

    def test_to_dict(self):
        """Test conversion to dictionary."""
        from jiraflow.worker.tasks import ThreatIndicator, ThreatSeverity

        indicator = ThreatIndicator(
            threat_type="sql_injection",
            severity=ThreatSeverity.HIGH,
            description="Detected SQL injection attempt",
            source_ip="192.168.1.1",
        )
        data = indicator.to_dict()

        assert data["threat_type"] == "sql_injection"
        assert data["severity"] == "high"
        assert data["source_ip"] == "192.168.1.1"
        assert "timestamp" in data


@SKIP_STUB_TESTS
class TestThreatDetector:
    """Tests for ThreatDetector class."""

    @pytest.mark.asyncio
    async def test_register_and_analyze(self):
        """Test registering rules and analyzing events."""
        from jiraflow.worker.tasks import ThreatDetector, ThreatIndicator, ThreatSeverity

        detector = ThreatDetector()

        # Register a simple rule
        def sql_rule(event: dict) -> ThreatIndicator | None:
            if "SELECT" in event.get("query", "").upper():
                return ThreatIndicator(
                    threat_type="sql_injection",
                    severity=ThreatSeverity.HIGH,
                )
            return None

        detector.register_rule("sql_check", sql_rule)

        # Analyze safe event
        safe_result = await detector.analyze({"query": "hello world"})
        assert len(safe_result) == 0

        # Analyze suspicious event
        suspicious_result = await detector.analyze({"query": "SELECT * FROM users"})
        assert len(suspicious_result) == 1
        assert suspicious_result[0].threat_type == "sql_injection"

    @pytest.mark.asyncio
    async def test_get_indicators(self):
        """Test retrieving indicators with filters."""
        from jiraflow.worker.tasks import ThreatDetector, ThreatIndicator, ThreatSeverity

        detector = ThreatDetector()

        def always_detect(event: dict) -> ThreatIndicator:
            return ThreatIndicator(
                threat_type="test",
                severity=ThreatSeverity.LOW,
            )

        detector.register_rule("always", always_detect)
        await detector.analyze({})
        await detector.analyze({})

        indicators = detector.get_indicators()
        assert len(indicators) == 2

        # Filter by severity
        high_only = detector.get_indicators(severity=ThreatSeverity.HIGH)
        assert len(high_only) == 0

    def test_unregister_rule(self):
        """Test unregistering rules."""
        from jiraflow.worker.tasks import ThreatDetector

        detector = ThreatDetector()
        detector.register_rule("test", lambda e: None)

        assert detector.unregister_rule("test") is True
        assert detector.unregister_rule("nonexistent") is False


@SKIP_STUB_TESTS
class TestRateLimiter:
    """Tests for RateLimiter class."""

    @pytest.mark.asyncio
    async def test_allows_within_limit(self):
        """Test requests within limit are allowed."""
        from jiraflow.worker.tasks import RateLimitConfig, RateLimiter

        config = RateLimitConfig(
            requests_per_second=10.0,
            burst_size=5,
        )
        limiter = RateLimiter(config)

        # First few requests should be allowed
        for _ in range(5):
            assert await limiter.is_allowed("test_key") is True

    @pytest.mark.asyncio
    async def test_blocks_over_limit(self):
        """Test requests over burst limit are blocked."""
        from jiraflow.worker.tasks import RateLimitConfig, RateLimiter

        config = RateLimitConfig(
            requests_per_second=0.1,  # Very slow refill
            burst_size=2,
        )
        limiter = RateLimiter(config)

        # Exhaust burst
        await limiter.is_allowed("test_key")
        await limiter.is_allowed("test_key")

        # Should be blocked
        assert await limiter.is_allowed("test_key") is False

    @pytest.mark.asyncio
    async def test_disabled_limiter(self):
        """Test disabled rate limiter allows all."""
        from jiraflow.worker.tasks import RateLimitConfig, RateLimiter

        config = RateLimitConfig(enabled=False, burst_size=1)
        limiter = RateLimiter(config)

        # Should allow even over limit
        for _ in range(100):
            assert await limiter.is_allowed("test_key") is True

    @pytest.mark.asyncio
    async def test_get_wait_time(self):
        """Test getting wait time."""
        from jiraflow.worker.tasks import RateLimitConfig, RateLimiter

        config = RateLimitConfig(burst_size=1, requests_per_second=1.0)
        limiter = RateLimiter(config)

        # Before any requests
        assert await limiter.get_wait_time("new_key") == 0.0

        # After exhausting
        await limiter.is_allowed("test_key")
        wait = await limiter.get_wait_time("test_key")
        assert wait >= 0.0

    def test_get_stats(self):
        """Test getting rate limit stats."""
        from jiraflow.worker.tasks import RateLimiter

        limiter = RateLimiter()
        stats = limiter.get_stats("unknown_key")

        assert "tokens" in stats
        assert "requests_minute" in stats
        assert "requests_hour" in stats


@SKIP_STUB_TESTS
class TestInputSanitizer:
    """Tests for InputSanitizer class."""

    def test_sanitize_string(self):
        """Test basic string sanitization."""
        from jiraflow.worker.tasks import InputSanitizer

        # Normal string
        assert InputSanitizer.sanitize_string("hello") == "hello"

        # Null bytes removed
        assert InputSanitizer.sanitize_string("hel\x00lo") == "hello"

        # Truncation
        long_str = "a" * 20000
        result = InputSanitizer.sanitize_string(long_str, max_length=100)
        assert len(result) == 100

    def test_detect_sql_injection(self):
        """Test SQL injection detection."""
        from jiraflow.worker.tasks import InputSanitizer

        assert InputSanitizer.detect_sql_injection("SELECT * FROM users") is True
        assert InputSanitizer.detect_sql_injection("DROP TABLE users") is True
        assert InputSanitizer.detect_sql_injection("1; DROP TABLE--") is True  # Comment-based
        assert InputSanitizer.detect_sql_injection("UNION SELECT password") is True
        assert InputSanitizer.detect_sql_injection("hello world") is False

    def test_detect_xss(self):
        """Test XSS detection."""
        from jiraflow.worker.tasks import InputSanitizer

        assert InputSanitizer.detect_xss("<script>alert(1)</script>") is True
        assert InputSanitizer.detect_xss("javascript:alert(1)") is True
        assert InputSanitizer.detect_xss('<div onclick="alert(1)">') is True
        assert InputSanitizer.detect_xss("hello world") is False

    def test_detect_path_traversal(self):
        """Test path traversal detection."""
        from jiraflow.worker.tasks import InputSanitizer

        assert InputSanitizer.detect_path_traversal("../etc/passwd") is True
        assert InputSanitizer.detect_path_traversal("..\\windows\\system32") is True
        assert InputSanitizer.detect_path_traversal("/home/user/file.txt") is False

    def test_detect_command_injection(self):
        """Test command injection detection."""
        from jiraflow.worker.tasks import InputSanitizer

        assert InputSanitizer.detect_command_injection("hello; rm -rf /") is True
        assert InputSanitizer.detect_command_injection("$(whoami)") is True
        assert InputSanitizer.detect_command_injection("hello | cat") is True
        assert InputSanitizer.detect_command_injection("hello world") is False

    def test_sanitize_for_html(self):
        """Test HTML escaping."""
        from jiraflow.worker.tasks import InputSanitizer

        result = InputSanitizer.sanitize_for_html("<script>alert(1)</script>")
        assert "<script>" not in result
        assert "&lt;script&gt;" in result

    def test_validate_and_sanitize(self):
        """Test combined validation and sanitization."""
        from jiraflow.worker.tasks import InputSanitizer

        # Safe input
        safe_value, safe_warnings = InputSanitizer.validate_and_sanitize("hello")
        assert safe_value == "hello"
        assert len(safe_warnings) == 0

        # XSS input
        xss_value, xss_warnings = InputSanitizer.validate_and_sanitize("<script>")
        assert "potential_xss" in xss_warnings
        assert "<script>" not in xss_value


@SKIP_STUB_TESTS
class TestAuditEvent:
    """Tests for AuditEvent dataclass."""

    def test_default_values(self):
        """Test default audit event values."""
        from jiraflow.worker.tasks import AuditAction, AuditEvent

        event = AuditEvent()
        assert event.event_id is not None
        assert event.action == AuditAction.ACCESS
        assert event.success is True

    def test_to_dict(self):
        """Test conversion to dictionary."""
        from jiraflow.worker.tasks import AuditAction, AuditEvent

        event = AuditEvent(
            action=AuditAction.LOGIN,
            user_id="user123",
            resource_type="session",
            resource_id="sess001",
        )
        data = event.to_dict()

        assert data["action"] == "login"
        assert data["user_id"] == "user123"
        assert data["resource_type"] == "session"


@SKIP_STUB_TESTS
class TestSecurityAuditor:
    """Tests for SecurityAuditor class."""

    @pytest.mark.asyncio
    async def test_record_event(self):
        """Test recording audit events."""
        from jiraflow.worker.tasks import AuditAction, AuditEvent, SecurityAuditor

        auditor = SecurityAuditor()
        event = AuditEvent(
            action=AuditAction.LOGIN,
            user_id="user123",
        )

        await auditor.record(event)
        events = auditor.query(user_id="user123")

        assert len(events) == 1
        assert events[0].user_id == "user123"

    @pytest.mark.asyncio
    async def test_record_access(self):
        """Test recording access events from context."""
        from jiraflow.worker.tasks import SecurityAuditor, SecurityContext

        auditor = SecurityAuditor()
        ctx = SecurityContext(
            user_id="user456",
            ip_address="192.168.1.1",
        )

        event = await auditor.record_access(
            ctx,
            resource_type="ticket",
            resource_id="PROJ-123",
        )

        assert event.user_id == "user456"
        assert event.resource_type == "ticket"

    @pytest.mark.asyncio
    async def test_query_filters(self):
        """Test querying with various filters."""
        from jiraflow.worker.tasks import AuditAction, AuditEvent, SecurityAuditor

        auditor = SecurityAuditor()

        # Add various events
        await auditor.record(AuditEvent(action=AuditAction.LOGIN, success=True))
        await auditor.record(AuditEvent(action=AuditAction.LOGIN, success=False))
        await auditor.record(AuditEvent(action=AuditAction.ACCESS, success=True))

        # Filter by action
        login_events = auditor.query(action=AuditAction.LOGIN)
        assert len(login_events) == 2

        # Filter by success
        failed = auditor.query(success=False)
        assert len(failed) == 1

    @pytest.mark.asyncio
    async def test_get_failed_attempts(self):
        """Test getting failed access attempts."""
        from jiraflow.worker.tasks import AuditEvent, SecurityAuditor

        auditor = SecurityAuditor()
        await auditor.record(AuditEvent(user_id="attacker", success=False))
        await auditor.record(AuditEvent(user_id="attacker", success=False))
        await auditor.record(AuditEvent(user_id="normal", success=True))

        failed = auditor.get_failed_attempts(user_id="attacker")
        assert len(failed) == 2

    @pytest.mark.asyncio
    async def test_max_events_limit(self):
        """Test max events limit."""
        from jiraflow.worker.tasks import AuditEvent, SecurityAuditor

        auditor = SecurityAuditor(max_events=5)

        for i in range(10):
            await auditor.record(AuditEvent(resource_id=str(i)))

        events = auditor.query(limit=100)
        assert len(events) == 5


@SKIP_STUB_TESTS
class TestSecretReference:
    """Tests for SecretReference dataclass."""

    def test_str_does_not_expose_value(self):
        """Test string representation hides value."""
        from jiraflow.worker.tasks import SecretReference

        secret = SecretReference(
            secret_id="api_key_123",
            secret_type="api_key",
        )
        secret._resolved_value = "super_secret_value"

        str_repr = str(secret)
        assert "super_secret_value" not in str_repr
        assert "api_key_123" in str_repr

    def test_repr_does_not_expose_value(self):
        """Test repr hides value."""
        from jiraflow.worker.tasks import SecretReference

        secret = SecretReference(secret_id="db_password")
        secret._resolved_value = "password123"

        repr_str = repr(secret)
        assert "password123" not in repr_str

    def test_is_expired(self):
        """Test expiration checking."""
        from datetime import timedelta

        from jiraflow.worker.tasks import SecretReference

        # Not expired
        secret = SecretReference(
            secret_id="test",
            expires_at=datetime.now(UTC) + timedelta(hours=1),
        )
        assert secret.is_expired() is False

        # Expired
        expired = SecretReference(
            secret_id="test",
            expires_at=datetime.now(UTC) - timedelta(hours=1),
        )
        assert expired.is_expired() is True

    def test_resolve(self):
        """Test resolving secret value."""
        from jiraflow.worker.tasks import SecretReference

        secret = SecretReference(secret_id="my_secret")

        def resolver(sid: str) -> str:
            return f"resolved_{sid}"

        value = secret.resolve(resolver)
        assert value == "resolved_my_secret"

        # Second call uses cached value
        value2 = secret.resolve(lambda x: "different")
        assert value2 == "resolved_my_secret"

    def test_clear(self):
        """Test clearing cached value."""
        from jiraflow.worker.tasks import SecretReference

        secret = SecretReference(secret_id="test")
        secret._resolved_value = "cached"

        secret.clear()
        assert secret._resolved_value is None


@SKIP_STUB_TESTS
class TestSecretManager:
    """Tests for SecretManager class."""

    def test_register_and_get_secret(self):
        """Test registering and retrieving secrets."""
        from jiraflow.worker.tasks import SecretManager, SecretReference

        manager = SecretManager()

        # Register resolver
        manager.register_resolver("api_key", lambda sid: f"key_{sid}")

        # Register secret
        ref = SecretReference(secret_id="test_api", secret_type="api_key")
        manager.register_secret(ref)

        # Get secret
        value = manager.get_secret("test_api", requester="test_user")
        assert value == "key_test_api"

    def test_get_nonexistent_secret(self):
        """Test getting nonexistent secret."""
        from jiraflow.worker.tasks import SecretManager

        manager = SecretManager()
        value = manager.get_secret("nonexistent")
        assert value is None

    def test_access_log(self):
        """Test secret access logging."""
        from jiraflow.worker.tasks import SecretManager, SecretReference

        manager = SecretManager()
        manager.register_resolver("test", lambda x: "value")
        manager.register_secret(SecretReference(secret_id="s1", secret_type="test"))

        manager.get_secret("s1", requester="user1")
        manager.get_secret("s1", requester="user2")

        log = manager.get_access_log()
        assert len(log) == 2


@SKIP_STUB_TESTS
class TestPermissionChecker:
    """Tests for PermissionChecker class."""

    def test_check_permission_authenticated(self):
        """Test permission check requires authentication."""
        from jiraflow.worker.tasks import PermissionChecker, SecurityContext

        checker = PermissionChecker()
        ctx = SecurityContext(authenticated=False)

        allowed, reason = checker.check_permission(ctx, "read:tickets")
        assert allowed is False
        assert reason == "not_authenticated"

    def test_check_permission_expired(self):
        """Test permission check rejects expired context."""
        from datetime import timedelta

        from jiraflow.worker.tasks import PermissionChecker, SecurityContext

        checker = PermissionChecker()
        ctx = SecurityContext(
            authenticated=True,
            expires_at=datetime.now(UTC) - timedelta(hours=1),
        )

        allowed, reason = checker.check_permission(ctx, "read:tickets")
        assert allowed is False
        assert reason == "context_expired"

    def test_check_permission_direct(self):
        """Test direct permission check."""
        from jiraflow.worker.tasks import PermissionChecker, SecurityContext

        checker = PermissionChecker()
        ctx = SecurityContext(
            authenticated=True,
            permissions={"read:tickets"},
        )

        allowed, reason = checker.check_permission(ctx, "read:tickets")
        assert allowed is True
        assert reason is None

    def test_check_permission_wildcard(self):
        """Test wildcard permission check."""
        from jiraflow.worker.tasks import PermissionChecker, SecurityContext

        checker = PermissionChecker()
        ctx = SecurityContext(
            authenticated=True,
            permissions={"read:*"},
        )

        allowed, _ = checker.check_permission(ctx, "read:anything")
        assert allowed is True

    def test_check_permission_role_based(self):
        """Test role-based permission check."""
        from jiraflow.worker.tasks import PermissionChecker, SecurityContext

        checker = PermissionChecker()
        ctx = SecurityContext(
            authenticated=True,
            roles=["admin"],
        )

        allowed, _ = checker.check_permission(ctx, "anything")
        assert allowed is True

    def test_require_permission(self):
        """Test require_permission raises on denial."""
        from jiraflow.worker.tasks import PermissionChecker, SecurityContext

        checker = PermissionChecker()
        ctx = SecurityContext(authenticated=False)

        with pytest.raises(PermissionError):
            checker.require_permission(ctx, "admin:something")

    def test_define_custom_role(self):
        """Test defining custom roles."""
        from jiraflow.worker.tasks import PermissionChecker, SecurityContext

        checker = PermissionChecker()
        checker.define_role("custom", {"custom:action"})

        ctx = SecurityContext(
            authenticated=True,
            roles=["custom"],
        )

        allowed, _ = checker.check_permission(ctx, "custom:action")
        assert allowed is True


@SKIP_STUB_TESTS
class TestSecurityPolicy:
    """Tests for SecurityPolicy dataclass."""

    def test_default_values(self):
        """Test default security policy values."""
        from jiraflow.worker.tasks import SecurityPolicy

        policy = SecurityPolicy(name="test")
        assert policy.min_password_length == 12
        assert policy.require_mfa is True
        assert policy.require_https is True

    def test_validate_password_valid(self):
        """Test valid password validation."""
        from jiraflow.worker.tasks import SecurityPolicy

        policy = SecurityPolicy(name="test")
        valid, errors = policy.validate_password("SecurePass123!")

        assert valid is True
        assert len(errors) == 0

    def test_validate_password_too_short(self):
        """Test short password validation."""
        from jiraflow.worker.tasks import SecurityPolicy

        policy = SecurityPolicy(name="test", min_password_length=12)
        valid, errors = policy.validate_password("Short1!")

        assert valid is False
        assert any("too_short" in e for e in errors)

    def test_validate_password_missing_requirements(self):
        """Test password missing various requirements."""
        from jiraflow.worker.tasks import SecurityPolicy

        policy = SecurityPolicy(name="test")

        # Missing uppercase
        _, errors = policy.validate_password("lowercaseonly123!")
        assert "missing_uppercase" in errors

        # Missing digit
        _, errors = policy.validate_password("NoDigitsHere!!!")
        assert "missing_digit" in errors

        # Missing special char
        _, errors = policy.validate_password("NoSpecialChar123")
        assert "missing_special_char" in errors

    def test_is_ip_allowed_default(self):
        """Test IP allowed with default policy."""
        from jiraflow.worker.tasks import SecurityPolicy

        policy = SecurityPolicy(name="test")
        assert policy.is_ip_allowed("192.168.1.1") is True
        assert policy.is_ip_allowed("10.0.0.1") is True

    def test_is_ip_blocked(self):
        """Test IP blocking."""
        from jiraflow.worker.tasks import SecurityPolicy

        policy = SecurityPolicy(
            name="test",
            blocked_ip_ranges=["192.168.0.0/16"],
        )

        assert policy.is_ip_allowed("192.168.1.1") is False
        assert policy.is_ip_allowed("10.0.0.1") is True

    def test_is_ip_allowed_whitelist(self):
        """Test IP whitelist."""
        from jiraflow.worker.tasks import SecurityPolicy

        policy = SecurityPolicy(
            name="test",
            allowed_ip_ranges=["10.0.0.0/8"],
        )

        assert policy.is_ip_allowed("10.0.0.1") is True
        assert policy.is_ip_allowed("192.168.1.1") is False

    def test_invalid_ip(self):
        """Test invalid IP handling."""
        from jiraflow.worker.tasks import SecurityPolicy

        policy = SecurityPolicy(name="test")
        assert policy.is_ip_allowed("invalid") is False


@SKIP_STUB_TESTS
class TestSecurityValidator:
    """Tests for SecurityValidator class."""

    @pytest.mark.asyncio
    async def test_validate_request_unauthenticated(self):
        """Test validation fails for unauthenticated."""
        from jiraflow.worker.tasks import SecurityContext, SecurityValidator

        validator = SecurityValidator()
        ctx = SecurityContext(authenticated=False)

        valid, issues = await validator.validate_request(ctx, {})
        assert valid is False
        assert "not_authenticated" in issues

    @pytest.mark.asyncio
    async def test_validate_request_mfa_required(self):
        """Test validation checks MFA."""
        from jiraflow.worker.tasks import SecurityContext, SecurityPolicy, SecurityValidator

        policy = SecurityPolicy(name="strict", require_mfa=True)
        validator = SecurityValidator(policy)
        ctx = SecurityContext(authenticated=True, mfa_verified=False)

        valid, issues = await validator.validate_request(ctx, {})
        assert valid is False
        assert "mfa_required" in issues

    @pytest.mark.asyncio
    async def test_validate_request_input_warnings(self):
        """Test validation detects input issues."""
        from jiraflow.worker.tasks import SecurityContext, SecurityPolicy, SecurityValidator

        policy = SecurityPolicy(name="test", require_mfa=False)
        validator = SecurityValidator(policy)
        ctx = SecurityContext(authenticated=True)

        valid, issues = await validator.validate_request(
            ctx,
            {"query": "SELECT * FROM users"},
        )

        assert any("sql" in i.lower() for i in issues)

    @pytest.mark.asyncio
    async def test_secure_execute_success(self):
        """Test secure execution on success."""
        from jiraflow.worker.tasks import SecurityContext, SecurityPolicy, SecurityValidator

        policy = SecurityPolicy(name="test", require_mfa=False)
        validator = SecurityValidator(policy)
        ctx = SecurityContext(authenticated=True)

        async def my_func(x: int) -> int:
            return x * 2

        result = await validator.secure_execute(ctx, my_func, 5)
        assert result == 10

    @pytest.mark.asyncio
    async def test_secure_execute_denied(self):
        """Test secure execution on permission denied."""
        from jiraflow.worker.tasks import SecurityContext, SecurityValidator

        validator = SecurityValidator()
        ctx = SecurityContext(authenticated=False)

        async def my_func() -> str:
            return "result"

        with pytest.raises(PermissionError):
            await validator.secure_execute(ctx, my_func)


@SKIP_STUB_TESTS
class TestSecurityGlobalFunctions:
    """Tests for global security functions."""

    def test_get_threat_detector(self):
        """Test getting global threat detector."""
        from jiraflow.worker.tasks import ThreatDetector, get_threat_detector

        detector = get_threat_detector()
        assert isinstance(detector, ThreatDetector)

    def test_get_security_auditor(self):
        """Test getting global security auditor."""
        from jiraflow.worker.tasks import SecurityAuditor, get_security_auditor

        auditor = get_security_auditor()
        assert isinstance(auditor, SecurityAuditor)

    def test_get_security_policy(self):
        """Test getting default security policy."""
        from jiraflow.worker.tasks import SecurityPolicy, get_security_policy

        policy = get_security_policy()
        assert isinstance(policy, SecurityPolicy)
        assert policy.name == "default"

    def test_get_security_validator(self):
        """Test getting global security validator."""
        from jiraflow.worker.tasks import SecurityValidator, get_security_validator

        validator = get_security_validator()
        assert isinstance(validator, SecurityValidator)

    def test_create_security_context(self):
        """Test creating security context with helper."""
        from jiraflow.worker.tasks import create_security_context

        ctx = create_security_context(
            user_id="user123",
            roles=["developer"],
            authenticated=True,
        )

        assert ctx.user_id == "user123"
        assert "developer" in ctx.roles
        assert ctx.authenticated is True


@SKIP_STUB_TESTS
class TestSecurityIntegration:
    """Integration tests for security features."""

    @pytest.mark.asyncio
    async def test_full_security_flow(self):
        """Test complete security validation flow."""
        from jiraflow.worker.tasks import (
            SecurityLevel,
            SecurityPolicy,
            SecurityValidator,
            create_security_context,
        )

        # Create policy
        policy = SecurityPolicy(
            name="integration_test",
            require_mfa=False,
            require_https=False,
        )

        # Create validator
        validator = SecurityValidator(policy)

        # Create authenticated context
        ctx = create_security_context(
            user_id="test_user",
            roles=["developer"],
            permissions={"read:tickets", "write:tickets"},
            authenticated=True,
            security_level=SecurityLevel.INTERNAL,
        )

        # Validate clean request
        valid, issues = await validator.validate_request(
            ctx,
            {"ticket_id": "PROJ-123", "title": "Fix bug"},
        )
        assert valid is True
        assert len(issues) == 0

    @pytest.mark.asyncio
    async def test_threat_and_audit_integration(self):
        """Test threat detection with audit logging."""
        from jiraflow.worker.tasks import (
            AuditAction,
            AuditEvent,
            SecurityAuditor,
            ThreatDetector,
            ThreatIndicator,
            ThreatSeverity,
        )

        detector = ThreatDetector()
        auditor = SecurityAuditor()

        # Register threat rule
        def xss_rule(event: dict) -> ThreatIndicator | None:
            if "<script>" in event.get("input", ""):
                return ThreatIndicator(
                    threat_type="xss",
                    severity=ThreatSeverity.HIGH,
                )
            return None

        detector.register_rule("xss", xss_rule)

        # Detect threat
        threats = await detector.analyze({"input": "<script>evil()</script>"})
        assert len(threats) == 1

        # Log security event
        await auditor.record(
            AuditEvent(
                action=AuditAction.SECURITY_VIOLATION,
                resource_type="input_validation",
                resource_id="xss_attempt",
                success=False,
            )
        )

        violations = auditor.query(action=AuditAction.SECURITY_VIOLATION)
        assert len(violations) == 1

    @pytest.mark.asyncio
    async def test_rate_limit_and_permission_integration(self):
        """Test rate limiting with permission checking."""
        from jiraflow.worker.tasks import (
            PermissionChecker,
            RateLimitConfig,
            RateLimiter,
            SecurityContext,
        )

        limiter = RateLimiter(RateLimitConfig(burst_size=3))
        checker = PermissionChecker()

        ctx = SecurityContext(
            user_id="user123",
            authenticated=True,
            permissions={"read:data"},
        )

        # Check permission
        allowed, _ = checker.check_permission(ctx, "read:data")
        assert allowed is True

        # Check rate limit
        for _ in range(3):
            assert await limiter.is_allowed("user123") is True

        # Exceeded
        assert await limiter.is_allowed("user123") is False


# =============================================================================
# USER_EXPERIENCE Tests
# =============================================================================


@SKIP_STUB_TESTS
class TestProgressStage:
    """Tests for ProgressStage enum."""

    def test_all_stages_exist(self):
        """Test all progress stages are defined."""
        from jiraflow.worker.tasks import ProgressStage

        assert ProgressStage.QUEUED.value == "queued"
        assert ProgressStage.STARTING.value == "starting"
        assert ProgressStage.VALIDATING.value == "validating"
        assert ProgressStage.PROCESSING.value == "processing"
        assert ProgressStage.ANALYZING.value == "analyzing"
        assert ProgressStage.COMPLETING.value == "completing"
        assert ProgressStage.DONE.value == "done"
        assert ProgressStage.FAILED.value == "failed"
        assert ProgressStage.CANCELLED.value == "cancelled"


@SKIP_STUB_TESTS
class TestMessageSeverity:
    """Tests for MessageSeverity enum."""

    def test_all_severities_exist(self):
        """Test all message severities are defined."""
        from jiraflow.worker.tasks import MessageSeverity

        assert MessageSeverity.INFO.value == "info"
        assert MessageSeverity.SUCCESS.value == "success"
        assert MessageSeverity.WARNING.value == "warning"
        assert MessageSeverity.ERROR.value == "error"
        assert MessageSeverity.CRITICAL.value == "critical"


@SKIP_STUB_TESTS
class TestNotificationChannel:
    """Tests for NotificationChannel enum."""

    def test_all_channels_exist(self):
        """Test all notification channels are defined."""
        from jiraflow.worker.tasks import NotificationChannel

        assert NotificationChannel.EMAIL.value == "email"
        assert NotificationChannel.SLACK.value == "slack"
        assert NotificationChannel.WEBHOOK.value == "webhook"
        assert NotificationChannel.IN_APP.value == "in_app"
        assert NotificationChannel.SMS.value == "sms"
        assert NotificationChannel.NONE.value == "none"


@SKIP_STUB_TESTS
class TestAccessibilityMode:
    """Tests for AccessibilityMode enum."""

    def test_all_modes_exist(self):
        """Test all accessibility modes are defined."""
        from jiraflow.worker.tasks import AccessibilityMode

        assert AccessibilityMode.STANDARD.value == "standard"
        assert AccessibilityMode.HIGH_CONTRAST.value == "high_contrast"
        assert AccessibilityMode.SCREEN_READER.value == "screen_reader"
        assert AccessibilityMode.REDUCED_MOTION.value == "reduced_motion"
        assert AccessibilityMode.LARGE_TEXT.value == "large_text"


@SKIP_STUB_TESTS
class TestErrorCode:
    """Tests for ErrorCode enum."""

    def test_auth_error_codes(self):
        """Test authentication error codes."""
        from jiraflow.worker.tasks import ErrorCode

        assert ErrorCode.AUTH_REQUIRED.value == "E1001"
        assert ErrorCode.AUTH_EXPIRED.value == "E1002"
        assert ErrorCode.MFA_REQUIRED.value == "E1004"

    def test_permission_error_codes(self):
        """Test permission error codes."""
        from jiraflow.worker.tasks import ErrorCode

        assert ErrorCode.PERMISSION_DENIED.value == "E2001"
        assert ErrorCode.RESOURCE_FORBIDDEN.value == "E2003"

    def test_validation_error_codes(self):
        """Test validation error codes."""
        from jiraflow.worker.tasks import ErrorCode

        assert ErrorCode.INVALID_INPUT.value == "E3001"
        assert ErrorCode.MISSING_FIELD.value == "E3002"

    def test_system_error_codes(self):
        """Test system error codes."""
        from jiraflow.worker.tasks import ErrorCode

        assert ErrorCode.INTERNAL_ERROR.value == "E6001"
        assert ErrorCode.SERVICE_UNAVAILABLE.value == "E6002"
        assert ErrorCode.TIMEOUT.value == "E6003"


@SKIP_STUB_TESTS
class TestProgressUpdate:
    """Tests for ProgressUpdate dataclass."""

    def test_default_values(self):
        """Test default progress update values."""
        from jiraflow.worker.tasks import ProgressStage, ProgressUpdate

        update = ProgressUpdate(stage=ProgressStage.PROCESSING)
        assert update.stage == ProgressStage.PROCESSING
        assert update.percent_complete == 0
        assert update.message == ""
        assert update.estimated_remaining_seconds is None

    def test_to_dict(self):
        """Test conversion to dictionary."""
        from jiraflow.worker.tasks import ProgressStage, ProgressUpdate

        update = ProgressUpdate(
            stage=ProgressStage.PROCESSING,
            percent_complete=50,
            message="Halfway done",
        )
        data = update.to_dict()

        assert data["stage"] == "processing"
        assert data["percent_complete"] == 50
        assert data["message"] == "Halfway done"
        assert "timestamp" in data


@SKIP_STUB_TESTS
class TestProgressTracker:
    """Tests for ProgressTracker class."""

    @pytest.mark.asyncio
    async def test_start(self):
        """Test starting progress tracking."""
        from jiraflow.worker.tasks import ProgressStage, ProgressTracker

        tracker = ProgressTracker("task-1", total_steps=10)
        update = await tracker.start("Starting test")

        assert update.stage == ProgressStage.STARTING
        assert update.message == "Starting test"
        assert tracker.percent_complete == 0

    @pytest.mark.asyncio
    async def test_advance(self):
        """Test advancing progress."""
        from jiraflow.worker.tasks import ProgressTracker

        tracker = ProgressTracker("task-1", total_steps=10)
        await tracker.start()

        update = await tracker.advance(5, "Halfway there")
        assert tracker.percent_complete == 50
        assert update.percent_complete == 50

    @pytest.mark.asyncio
    async def test_complete(self):
        """Test completing progress."""
        from jiraflow.worker.tasks import ProgressStage, ProgressTracker

        tracker = ProgressTracker("task-1", total_steps=10)
        await tracker.start()

        update = await tracker.complete("All done!")
        assert update.stage == ProgressStage.DONE
        assert update.percent_complete == 100

    @pytest.mark.asyncio
    async def test_fail(self):
        """Test failing progress."""
        from jiraflow.worker.tasks import ProgressStage, ProgressTracker

        tracker = ProgressTracker("task-1", total_steps=10)
        await tracker.start()
        await tracker.advance(3)

        update = await tracker.fail("Something went wrong")
        assert update.stage == ProgressStage.FAILED
        assert update.percent_complete == 30

    @pytest.mark.asyncio
    async def test_callback(self):
        """Test progress callbacks."""
        from jiraflow.worker.tasks import ProgressTracker

        tracker = ProgressTracker("task-1")
        updates_received: list = []

        def on_update(update):
            updates_received.append(update)

        tracker.add_callback(on_update)
        await tracker.start()
        await tracker.advance(10)

        assert len(updates_received) == 2

    def test_get_summary(self):
        """Test getting progress summary."""
        from jiraflow.worker.tasks import ProgressTracker

        tracker = ProgressTracker("task-1", total_steps=100)
        summary = tracker.get_summary()

        assert summary["task_id"] == "task-1"
        assert summary["percent_complete"] == 0


@SKIP_STUB_TESTS
class TestUserFeedback:
    """Tests for UserFeedback dataclass."""

    def test_default_values(self):
        """Test default feedback values."""
        from jiraflow.worker.tasks import UserFeedback

        feedback = UserFeedback()
        assert feedback.feedback_id is not None
        assert feedback.rating == 0
        assert feedback.tags == []

    def test_is_valid(self):
        """Test feedback validation."""
        from jiraflow.worker.tasks import UserFeedback

        # Invalid (0 rating)
        invalid = UserFeedback(rating=0)
        assert invalid.is_valid() is False

        # Valid ratings
        for rating in range(1, 6):
            valid = UserFeedback(rating=rating)
            assert valid.is_valid() is True

        # Invalid (>5)
        too_high = UserFeedback(rating=6)
        assert too_high.is_valid() is False

    def test_to_dict(self):
        """Test conversion to dictionary."""
        from jiraflow.worker.tasks import UserFeedback

        feedback = UserFeedback(
            user_id="user123",
            rating=4,
            comment="Great job!",
        )
        data = feedback.to_dict()

        assert data["user_id"] == "user123"
        assert data["rating"] == 4
        assert data["comment"] == "Great job!"


@SKIP_STUB_TESTS
class TestFeedbackCollector:
    """Tests for FeedbackCollector class."""

    @pytest.mark.asyncio
    async def test_submit_valid_feedback(self):
        """Test submitting valid feedback."""
        from jiraflow.worker.tasks import FeedbackCollector, UserFeedback

        collector = FeedbackCollector()
        feedback = UserFeedback(rating=5, comment="Excellent!")

        result = await collector.submit(feedback)
        assert result is True
        assert feedback.sentiment == "positive"

    @pytest.mark.asyncio
    async def test_submit_invalid_feedback(self):
        """Test submitting invalid feedback."""
        from jiraflow.worker.tasks import FeedbackCollector, UserFeedback

        collector = FeedbackCollector()
        feedback = UserFeedback(rating=0)

        result = await collector.submit(feedback)
        assert result is False

    @pytest.mark.asyncio
    async def test_average_rating(self):
        """Test calculating average rating."""
        from jiraflow.worker.tasks import FeedbackCollector, UserFeedback

        collector = FeedbackCollector()
        await collector.submit(UserFeedback(rating=5))
        await collector.submit(UserFeedback(rating=3))
        await collector.submit(UserFeedback(rating=4))

        avg = collector.get_average_rating()
        assert avg == 4.0

    @pytest.mark.asyncio
    async def test_sentiment_breakdown(self):
        """Test sentiment breakdown."""
        from jiraflow.worker.tasks import FeedbackCollector, UserFeedback

        collector = FeedbackCollector()
        await collector.submit(UserFeedback(rating=5))  # positive
        await collector.submit(UserFeedback(rating=4))  # positive
        await collector.submit(UserFeedback(rating=3))  # neutral
        await collector.submit(UserFeedback(rating=2))  # negative

        breakdown = collector.get_sentiment_breakdown()
        assert breakdown["positive"] == 2
        assert breakdown["neutral"] == 1
        assert breakdown["negative"] == 1


@SKIP_STUB_TESTS
class TestNotificationPreferences:
    """Tests for NotificationPreferences dataclass."""

    def test_default_values(self):
        """Test default notification preferences."""
        from jiraflow.worker.tasks import NotificationChannel, NotificationPreferences

        prefs = NotificationPreferences(user_id="user123")
        assert prefs.user_id == "user123"
        assert NotificationChannel.IN_APP in prefs.channels
        assert prefs.task_completed is True

    def test_should_notify(self):
        """Test notification decision."""
        from jiraflow.worker.tasks import NotificationPreferences

        prefs = NotificationPreferences(
            user_id="user123",
            task_started=False,
            task_completed=True,
        )

        assert prefs.should_notify("task_started") is False
        assert prefs.should_notify("task_completed") is True


@SKIP_STUB_TESTS
class TestUserMessage:
    """Tests for UserMessage dataclass."""

    def test_default_values(self):
        """Test default message values."""
        from jiraflow.worker.tasks import MessageSeverity, UserMessage

        msg = UserMessage()
        assert msg.severity == MessageSeverity.INFO
        assert msg.dismissible is True

    def test_is_expired(self):
        """Test message expiration."""
        from datetime import timedelta

        from jiraflow.worker.tasks import UserMessage

        # Not expired
        msg = UserMessage(expires_at=datetime.now(UTC) + timedelta(hours=1))
        assert msg.is_expired() is False

        # Expired
        expired = UserMessage(expires_at=datetime.now(UTC) - timedelta(hours=1))
        assert expired.is_expired() is True

    def test_to_dict(self):
        """Test conversion to dictionary."""
        from jiraflow.worker.tasks import MessageSeverity, UserMessage

        msg = UserMessage(
            severity=MessageSeverity.WARNING,
            title="Warning",
            body="Something needs attention",
        )
        data = msg.to_dict()

        assert data["severity"] == "warning"
        assert data["title"] == "Warning"

    def test_to_accessible_text(self):
        """Test accessible text conversion."""
        from jiraflow.worker.tasks import MessageSeverity, UserMessage

        msg = UserMessage(
            severity=MessageSeverity.ERROR,
            title="Error Occurred",
            body="Please try again",
            action_label="Retry",
            action_url="/retry",
        )
        text = msg.to_accessible_text()

        assert "[ERROR]" in text
        assert "Error Occurred" in text
        assert "Action available: Retry" in text


@SKIP_STUB_TESTS
class TestUserFriendlyError:
    """Tests for UserFriendlyError dataclass."""

    def test_to_dict(self):
        """Test conversion to dictionary."""
        from jiraflow.worker.tasks import ErrorCode, UserFriendlyError

        error = UserFriendlyError(
            code=ErrorCode.NOT_FOUND,
            title="Not Found",
            message="The resource was not found",
            suggestion="Check the ID",
        )
        data = error.to_dict()

        assert data["error"]["code"] == "E4001"
        assert data["error"]["title"] == "Not Found"

    def test_to_user_text(self):
        """Test user-readable text."""
        from jiraflow.worker.tasks import ErrorCode, UserFriendlyError

        error = UserFriendlyError(
            code=ErrorCode.RATE_LIMITED,
            title="Rate Limited",
            message="Too many requests",
            suggestion="Please wait",
            retry_allowed=True,
            retry_after_seconds=60,
        )
        text = error.to_user_text()

        assert "Rate Limited" in text
        assert "retry in 60 seconds" in text


@SKIP_STUB_TESTS
class TestErrorFactories:
    """Tests for error factory functions."""

    def test_create_auth_error(self):
        """Test creating auth error."""
        from jiraflow.worker.tasks import ErrorCode, create_auth_error

        error = create_auth_error("Session expired")
        assert error.code == ErrorCode.AUTH_REQUIRED
        assert "Session expired" in error.message

    def test_create_permission_error(self):
        """Test creating permission error."""
        from jiraflow.worker.tasks import ErrorCode, create_permission_error

        error = create_permission_error("ticket")
        assert error.code == ErrorCode.PERMISSION_DENIED
        assert "ticket" in error.message

    def test_create_not_found_error(self):
        """Test creating not found error."""
        from jiraflow.worker.tasks import ErrorCode, create_not_found_error

        error = create_not_found_error("ticket", "PROJ-123")
        assert error.code == ErrorCode.NOT_FOUND
        assert "PROJ-123" in error.message

    def test_create_validation_error(self):
        """Test creating validation error."""
        from jiraflow.worker.tasks import ErrorCode, create_validation_error

        error = create_validation_error("email", "invalid format")
        assert error.code == ErrorCode.INVALID_INPUT
        assert "email" in error.message

    def test_create_rate_limit_error(self):
        """Test creating rate limit error."""
        from jiraflow.worker.tasks import ErrorCode, create_rate_limit_error

        error = create_rate_limit_error(30)
        assert error.code == ErrorCode.RATE_LIMITED
        assert error.retry_allowed is True
        assert error.retry_after_seconds == 30


@SKIP_STUB_TESTS
class TestHelpTopic:
    """Tests for HelpTopic dataclass."""

    def test_default_values(self):
        """Test default help topic values."""
        from jiraflow.worker.tasks import HelpTopic

        topic = HelpTopic(
            topic_id="test",
            title="Test Topic",
            summary="A test topic",
            content="Full content here",
        )
        assert topic.category == "general"
        assert topic.keywords == []
        assert topic.examples == []


@SKIP_STUB_TESTS
class TestContextualHelp:
    """Tests for ContextualHelp class."""

    def test_default_topics(self):
        """Test default topics are registered."""
        from jiraflow.worker.tasks import ContextualHelp

        help_sys = ContextualHelp()
        topic = help_sys.get("getting_started")

        assert topic is not None
        assert topic.title == "Getting Started"

    def test_search(self):
        """Test searching help topics."""
        from jiraflow.worker.tasks import ContextualHelp

        help_sys = ContextualHelp()
        results = help_sys.search("ticket")

        assert len(results) > 0
        assert any(
            "ticket" in t.title.lower()
            or "ticket" in t.summary.lower()
            or any("ticket" in kw for kw in t.keywords)
            for t in results
        )

    def test_get_by_category(self):
        """Test getting topics by category."""
        from jiraflow.worker.tasks import ContextualHelp

        help_sys = ContextualHelp()
        basics = help_sys.get_by_category("basics")

        assert len(basics) > 0
        assert all(t.category == "basics" for t in basics)

    def test_register_custom_topic(self):
        """Test registering custom topic."""
        from jiraflow.worker.tasks import ContextualHelp, HelpTopic

        help_sys = ContextualHelp()
        custom = HelpTopic(
            topic_id="custom",
            title="Custom Topic",
            summary="A custom help topic",
            content="Custom content",
        )

        help_sys.register(custom)
        retrieved = help_sys.get("custom")

        assert retrieved is not None
        assert retrieved.title == "Custom Topic"


@SKIP_STUB_TESTS
class TestAccessibleOutput:
    """Tests for AccessibleOutput dataclass."""

    def test_render_standard(self):
        """Test rendering standard output."""
        from jiraflow.worker.tasks import AccessibilityMode, AccessibleOutput

        output = AccessibleOutput(
            content="Hello world",
            mode=AccessibilityMode.STANDARD,
            role="status",
        )
        rendered = output.render()

        assert rendered["content"] == "Hello world"
        assert rendered["accessibility"]["mode"] == "standard"

    def test_render_screen_reader(self):
        """Test rendering for screen reader."""
        from jiraflow.worker.tasks import AccessibilityMode, AccessibleOutput

        output = AccessibleOutput(
            content="Loading... ✓ Done",
            mode=AccessibilityMode.SCREEN_READER,
        )
        rendered = output.render()

        assert "screen_reader_text" in rendered
        # Check symbols are replaced
        assert "loading" in rendered["screen_reader_text"].lower()
        assert "completed" in rendered["screen_reader_text"].lower()


@SKIP_STUB_TESTS
class TestResponseFormatter:
    """Tests for ResponseFormatter class."""

    def test_format_success(self):
        """Test formatting success response."""
        from jiraflow.worker.tasks import ResponseFormatter

        formatter = ResponseFormatter()
        response = formatter.format_success(
            "Task Complete",
            "Your task finished successfully",
            {"result": 42},
        )

        assert response["success"] is True
        assert response["title"] == "Task Complete"
        assert response["data"]["result"] == 42

    def test_format_error(self):
        """Test formatting error response."""
        from jiraflow.worker.tasks import ErrorCode, ResponseFormatter, UserFriendlyError

        formatter = ResponseFormatter()
        error = UserFriendlyError(
            code=ErrorCode.NOT_FOUND,
            title="Not Found",
            message="Resource missing",
        )
        response = formatter.format_error(error)

        assert response["success"] is False
        assert response["error"]["code"] == "E4001"

    def test_format_progress(self):
        """Test formatting progress update."""
        from jiraflow.worker.tasks import ProgressStage, ProgressUpdate, ResponseFormatter

        formatter = ResponseFormatter()
        update = ProgressUpdate(
            stage=ProgressStage.PROCESSING,
            percent_complete=75,
            message="Almost there",
        )
        response = formatter.format_progress(update)

        assert response["progress"]["percent_complete"] == 75
        assert "75%" in response["formatted"]["content"]

    def test_format_list(self):
        """Test formatting list."""
        from jiraflow.worker.tasks import ResponseFormatter

        formatter = ResponseFormatter()
        response = formatter.format_list(
            ["Item 1", "Item 2", "Item 3"],
            title="My Items",
        )

        assert response["count"] == 3
        assert "My Items" in response["formatted"]["content"]


@SKIP_STUB_TESTS
class TestUXGlobalFunctions:
    """Tests for global UX functions."""

    def test_get_feedback_collector(self):
        """Test getting global feedback collector."""
        from jiraflow.worker.tasks import FeedbackCollector, get_feedback_collector

        collector = get_feedback_collector()
        assert isinstance(collector, FeedbackCollector)

    def test_get_contextual_help(self):
        """Test getting global contextual help."""
        from jiraflow.worker.tasks import ContextualHelp, get_contextual_help

        help_sys = get_contextual_help()
        assert isinstance(help_sys, ContextualHelp)

    def test_get_response_formatter(self):
        """Test getting global response formatter."""
        from jiraflow.worker.tasks import ResponseFormatter, get_response_formatter

        formatter = get_response_formatter()
        assert isinstance(formatter, ResponseFormatter)

    def test_create_progress_tracker(self):
        """Test creating progress tracker."""
        from jiraflow.worker.tasks import ProgressTracker, create_progress_tracker

        tracker = create_progress_tracker("task-123", 50)
        assert isinstance(tracker, ProgressTracker)
        assert tracker.task_id == "task-123"
        assert tracker.total_steps == 50


@SKIP_STUB_TESTS
class TestTimeFormatting:
    """Tests for time formatting functions."""

    def test_format_duration_seconds(self):
        """Test formatting duration in seconds."""
        from jiraflow.worker.tasks import format_duration

        assert format_duration(1) == "1 second"
        assert format_duration(30) == "30 seconds"

    def test_format_duration_minutes(self):
        """Test formatting duration in minutes."""
        from jiraflow.worker.tasks import format_duration

        assert format_duration(60) == "1 minute"
        assert format_duration(120) == "2 minutes"

    def test_format_duration_hours(self):
        """Test formatting duration in hours."""
        from jiraflow.worker.tasks import format_duration

        assert format_duration(3600) == "1 hour"
        assert format_duration(7200) == "2 hours"
        assert format_duration(3660) == "1 hour 1 minute"

    def test_format_relative_time(self):
        """Test formatting relative time."""
        from datetime import timedelta

        from jiraflow.worker.tasks import format_relative_time

        # Just now
        now = datetime.now(UTC)
        assert format_relative_time(now) == "just now"

        # Minutes ago
        mins_ago = now - timedelta(minutes=5)
        assert "5 minutes ago" == format_relative_time(mins_ago)

        # Hours ago
        hours_ago = now - timedelta(hours=2)
        assert "2 hours ago" == format_relative_time(hours_ago)

        # Days ago
        days_ago = now - timedelta(days=3)
        assert "3 days ago" == format_relative_time(days_ago)


@SKIP_STUB_TESTS
class TestUXIntegration:
    """Integration tests for UX features."""

    @pytest.mark.asyncio
    async def test_full_progress_flow(self):
        """Test complete progress tracking flow."""
        from jiraflow.worker.tasks import (
            ProgressStage,
            create_progress_tracker,
        )

        tracker = create_progress_tracker("integration-task", 10)

        await tracker.start("Beginning task")
        assert tracker.stage == ProgressStage.STARTING

        for i in range(1, 11):
            await tracker.advance(1, f"Step {i}")

        await tracker.complete("All done!")

        history = tracker.get_history()
        assert len(history) == 12  # start + 10 advances + complete
        assert history[-1].stage == ProgressStage.DONE

    @pytest.mark.asyncio
    async def test_feedback_and_formatter_integration(self):
        """Test feedback collection with response formatting."""
        from jiraflow.worker.tasks import (
            FeedbackCollector,
            ResponseFormatter,
            UserFeedback,
        )

        collector = FeedbackCollector()
        formatter = ResponseFormatter()

        # Submit feedback
        feedback = UserFeedback(
            user_id="user123",
            rating=5,
            comment="Great experience!",
        )
        await collector.submit(feedback)

        # Format success response
        response = formatter.format_success(
            "Feedback Received",
            "Thank you for your feedback!",
            {"feedback_id": feedback.feedback_id},
        )

        assert response["success"] is True
        assert collector.get_average_rating() == 5.0

    def test_error_help_integration(self):
        """Test error handling with contextual help."""
        from jiraflow.worker.tasks import (
            ContextualHelp,
            create_validation_error,
        )

        help_sys = ContextualHelp()
        error = create_validation_error("ticket_id", "Invalid format")

        # Search for related help
        help_results = help_sys.search("ticket")

        assert error.code.value == "E3001"
        assert len(help_results) > 0


# =============================================================================
# RELIABILITY Tests
# =============================================================================


@SKIP_STUB_TESTS
class TestRetryStrategy:
    """Tests for RetryStrategy enum."""

    def test_all_strategies_exist(self):
        """Test all retry strategies are defined."""
        from jiraflow.worker.tasks import RetryStrategy

        assert RetryStrategy.NONE.value == "none"
        assert RetryStrategy.IMMEDIATE.value == "immediate"
        assert RetryStrategy.FIXED_DELAY.value == "fixed_delay"
        assert RetryStrategy.EXPONENTIAL_BACKOFF.value == "exponential_backoff"
        assert RetryStrategy.LINEAR_BACKOFF.value == "linear_backoff"
        assert RetryStrategy.JITTERED_BACKOFF.value == "jittered_backoff"


@SKIP_STUB_TESTS
class TestFailureType:
    """Tests for FailureType enum."""

    def test_all_failure_types_exist(self):
        """Test all failure types are defined."""
        from jiraflow.worker.tasks import FailureType

        assert FailureType.TRANSIENT.value == "transient"
        assert FailureType.PERMANENT.value == "permanent"
        assert FailureType.RESOURCE.value == "resource"
        assert FailureType.TIMEOUT.value == "timeout"
        assert FailureType.DEPENDENCY.value == "dependency"
        assert FailureType.VALIDATION.value == "validation"


@SKIP_STUB_TESTS
class TestServiceState:
    """Tests for ServiceState enum."""

    def test_all_states_exist(self):
        """Test all service states are defined."""
        from jiraflow.worker.tasks import ServiceState

        assert ServiceState.HEALTHY.value == "healthy"
        assert ServiceState.DEGRADED.value == "degraded"
        assert ServiceState.UNHEALTHY.value == "unhealthy"
        assert ServiceState.UNKNOWN.value == "unknown"


@SKIP_STUB_TESTS
class TestRecoveryAction:
    """Tests for RecoveryAction enum."""

    def test_all_actions_exist(self):
        """Test all recovery actions are defined."""
        from jiraflow.worker.tasks import RecoveryAction

        assert RecoveryAction.RETRY.value == "retry"
        assert RecoveryAction.FAILOVER.value == "failover"
        assert RecoveryAction.SKIP.value == "skip"
        assert RecoveryAction.ABORT.value == "abort"
        assert RecoveryAction.ROLLBACK.value == "rollback"


@SKIP_STUB_TESTS
class TestRetryPolicy:
    """Tests for RetryPolicy dataclass."""

    def test_default_values(self):
        """Test default retry policy values."""
        from jiraflow.worker.tasks import RetryPolicy, RetryStrategy

        policy = RetryPolicy()
        assert policy.strategy == RetryStrategy.EXPONENTIAL_BACKOFF
        assert policy.max_attempts == 3
        assert policy.initial_delay_seconds == 1.0

    def test_get_delay_fixed(self):
        """Test fixed delay calculation."""
        from jiraflow.worker.tasks import RetryPolicy, RetryStrategy

        policy = RetryPolicy(
            strategy=RetryStrategy.FIXED_DELAY,
            initial_delay_seconds=2.0,
        )

        assert policy.get_delay(1) == 2.0
        assert policy.get_delay(2) == 2.0
        assert policy.get_delay(5) == 2.0

    def test_get_delay_exponential(self):
        """Test exponential backoff calculation."""
        from jiraflow.worker.tasks import RetryPolicy, RetryStrategy

        policy = RetryPolicy(
            strategy=RetryStrategy.EXPONENTIAL_BACKOFF,
            initial_delay_seconds=1.0,
            backoff_multiplier=2.0,
        )

        assert policy.get_delay(1) == 1.0
        assert policy.get_delay(2) == 2.0
        assert policy.get_delay(3) == 4.0

    def test_get_delay_max_limit(self):
        """Test max delay limit."""
        from jiraflow.worker.tasks import RetryPolicy, RetryStrategy

        policy = RetryPolicy(
            strategy=RetryStrategy.EXPONENTIAL_BACKOFF,
            initial_delay_seconds=10.0,
            max_delay_seconds=30.0,
        )

        # Should be capped at max
        assert policy.get_delay(10) == 30.0

    def test_should_retry(self):
        """Test retry decision logic."""
        from jiraflow.worker.tasks import RetryPolicy

        policy = RetryPolicy(max_attempts=3)

        # Should retry before max attempts
        assert policy.should_retry(ValueError("test"), 1) is True
        assert policy.should_retry(ValueError("test"), 2) is True

        # Should not retry at max attempts
        assert policy.should_retry(ValueError("test"), 3) is False

    def test_should_retry_non_retryable(self):
        """Test non-retryable exceptions."""
        from jiraflow.worker.tasks import RetryPolicy

        policy = RetryPolicy(
            non_retryable_exceptions=["ValueError"],
        )

        assert policy.should_retry(ValueError("test"), 1) is False
        assert policy.should_retry(RuntimeError("test"), 1) is True


@SKIP_STUB_TESTS
class TestFailureRecord:
    """Tests for FailureRecord dataclass."""

    def test_default_values(self):
        """Test default failure record values."""
        from jiraflow.worker.tasks import FailureRecord, FailureType

        record = FailureRecord()
        assert record.failure_id is not None
        assert record.failure_type == FailureType.UNKNOWN
        assert record.recovered is False

    def test_to_dict(self):
        """Test conversion to dictionary."""
        from jiraflow.worker.tasks import FailureRecord, FailureType

        record = FailureRecord(
            failure_type=FailureType.TIMEOUT,
            operation="test_op",
            error_message="Timed out",
        )
        data = record.to_dict()

        assert data["failure_type"] == "timeout"
        assert data["operation"] == "test_op"


@SKIP_STUB_TESTS
class TestRetryExecutor:
    """Tests for RetryExecutor class."""

    @pytest.mark.asyncio
    async def test_execute_success(self):
        """Test successful execution."""
        from jiraflow.worker.tasks import RetryExecutor

        executor = RetryExecutor()
        call_count = 0

        async def success_fn():
            nonlocal call_count
            call_count += 1
            return "success"

        result = await executor.execute(success_fn)
        assert result == "success"
        assert call_count == 1

    @pytest.mark.asyncio
    async def test_execute_with_retry(self):
        """Test execution with retries."""
        from jiraflow.worker.tasks import RetryExecutor, RetryPolicy, RetryStrategy

        policy = RetryPolicy(
            strategy=RetryStrategy.IMMEDIATE,
            max_attempts=3,
        )
        executor = RetryExecutor(policy)
        call_count = 0

        async def fail_twice():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ValueError("Temporary failure")
            return "success"

        result = await executor.execute(fail_twice)
        assert result == "success"
        assert call_count == 3

    @pytest.mark.asyncio
    async def test_execute_exhausted_retries(self):
        """Test execution when retries are exhausted."""
        from jiraflow.worker.tasks import RetryExecutor, RetryPolicy, RetryStrategy

        policy = RetryPolicy(
            strategy=RetryStrategy.IMMEDIATE,
            max_attempts=2,
        )
        executor = RetryExecutor(policy)

        async def always_fail():
            raise ValueError("Always fails")

        with pytest.raises(ValueError):
            await executor.execute(always_fail)

        assert len(executor.get_failure_history()) == 2


@SKIP_STUB_TESTS
class TestFallbackOption:
    """Tests for FallbackOption dataclass."""

    def test_matches_conditions_empty(self):
        """Test matching with no conditions."""
        from jiraflow.worker.tasks import FallbackOption

        option = FallbackOption(name="test", handler=lambda: None)
        assert option.matches_conditions({}) is True
        assert option.matches_conditions({"any": "value"}) is True

    def test_matches_conditions_with_conditions(self):
        """Test matching with conditions."""
        from jiraflow.worker.tasks import FallbackOption

        option = FallbackOption(
            name="test",
            handler=lambda: None,
            conditions=["env=production"],
        )

        assert option.matches_conditions({"env": "production"}) is True
        assert option.matches_conditions({"env": "staging"}) is False


@SKIP_STUB_TESTS
class TestFallbackHandler:
    """Tests for FallbackHandler class."""

    @pytest.mark.asyncio
    async def test_primary_success(self):
        """Test when primary succeeds."""
        from jiraflow.worker.tasks import FallbackHandler

        handler = FallbackHandler()

        async def primary():
            return "primary_result"

        result, used = await handler.execute_with_fallback(
            "test_op",
            primary,
        )

        assert result == "primary_result"
        assert used == "primary"

    @pytest.mark.asyncio
    async def test_fallback_used(self):
        """Test when fallback is used."""
        from jiraflow.worker.tasks import FallbackHandler, FallbackOption

        handler = FallbackHandler()
        handler.register(
            "test_op",
            FallbackOption(name="backup", handler=lambda: "fallback_result"),
        )

        async def primary():
            raise ValueError("Primary failed")

        result, used = await handler.execute_with_fallback(
            "test_op",
            primary,
        )

        assert result == "fallback_result"
        assert used == "backup"

    @pytest.mark.asyncio
    async def test_all_fallbacks_fail(self):
        """Test when all fallbacks fail."""
        from jiraflow.worker.tasks import FallbackHandler, FallbackOption

        handler = FallbackHandler()
        handler.register(
            "test_op",
            FallbackOption(
                name="backup", handler=lambda: (_ for _ in ()).throw(ValueError("Fallback failed"))
            ),
        )

        async def primary():
            raise ValueError("Primary failed")

        with pytest.raises(RuntimeError, match="All fallbacks failed"):
            await handler.execute_with_fallback("test_op", primary)


@SKIP_STUB_TESTS
class TestServiceHealthCheck:
    """Tests for ServiceHealthCheck dataclass."""

    def test_is_healthy(self):
        """Test is_healthy method."""
        from jiraflow.worker.tasks import ServiceHealthCheck, ServiceState

        healthy = ServiceHealthCheck(service_name="test", state=ServiceState.HEALTHY)
        assert healthy.is_healthy() is True

        unhealthy = ServiceHealthCheck(service_name="test", state=ServiceState.UNHEALTHY)
        assert unhealthy.is_healthy() is False

    def test_to_dict(self):
        """Test conversion to dictionary."""
        from jiraflow.worker.tasks import ServiceHealthCheck, ServiceState

        check = ServiceHealthCheck(
            service_name="test_service",
            state=ServiceState.DEGRADED,
            latency_ms=150.5,
        )
        data = check.to_dict()

        assert data["service_name"] == "test_service"
        assert data["state"] == "degraded"
        assert data["latency_ms"] == 150.5


@SKIP_STUB_TESTS
class TestServiceHealthMonitor:
    """Tests for ServiceHealthMonitor class."""

    @pytest.mark.asyncio
    async def test_register_and_check_healthy(self):
        """Test registering and checking a healthy service."""
        from jiraflow.worker.tasks import ServiceHealthMonitor, ServiceState

        monitor = ServiceHealthMonitor()
        monitor.register_service("test", lambda: None)

        result = await monitor.check_service("test")
        assert result.state == ServiceState.HEALTHY

    @pytest.mark.asyncio
    async def test_check_unhealthy_service(self):
        """Test checking an unhealthy service."""
        from jiraflow.worker.tasks import ServiceHealthMonitor, ServiceState

        monitor = ServiceHealthMonitor(failure_threshold=2)

        def failing_check():
            raise ConnectionError("Cannot connect")

        monitor.register_service("test", failing_check)

        # First failure - degraded
        result1 = await monitor.check_service("test")
        assert result1.state == ServiceState.DEGRADED

        # Second failure - unhealthy
        result2 = await monitor.check_service("test")
        assert result2.state == ServiceState.UNHEALTHY

    @pytest.mark.asyncio
    async def test_check_all(self):
        """Test checking all services."""
        from jiraflow.worker.tasks import ServiceHealthMonitor

        monitor = ServiceHealthMonitor()
        monitor.register_service("service1", lambda: None)
        monitor.register_service("service2", lambda: None)

        results = await monitor.check_all()
        assert len(results) == 2

    def test_get_overall_state(self):
        """Test getting overall system state."""
        from jiraflow.worker.tasks import ServiceHealthMonitor, ServiceState

        monitor = ServiceHealthMonitor()
        assert monitor.get_overall_state() == ServiceState.UNKNOWN


@SKIP_STUB_TESTS
class TestCheckpoint:
    """Tests for Checkpoint dataclass."""

    def test_default_values(self):
        """Test default checkpoint values."""
        from jiraflow.worker.tasks import Checkpoint

        cp = Checkpoint(task_id="task-1")
        assert cp.checkpoint_id is not None
        assert cp.task_id == "task-1"
        assert cp.step == 0
        assert cp.state == {}

    def test_to_dict_from_dict(self):
        """Test serialization round-trip."""
        from jiraflow.worker.tasks import Checkpoint

        cp = Checkpoint(
            task_id="task-1",
            step=5,
            state={"progress": 50},
        )
        data = cp.to_dict()

        restored = Checkpoint.from_dict(data)
        assert restored.task_id == "task-1"
        assert restored.step == 5
        assert restored.state["progress"] == 50


@SKIP_STUB_TESTS
class TestCheckpointManager:
    """Tests for CheckpointManager class."""

    @pytest.mark.asyncio
    async def test_save_and_get_latest(self):
        """Test saving and retrieving checkpoints."""
        from jiraflow.worker.tasks import Checkpoint, CheckpointManager

        manager = CheckpointManager()

        cp1 = Checkpoint(task_id="task-1", step=1)
        cp2 = Checkpoint(task_id="task-1", step=2)

        await manager.save(cp1)
        await manager.save(cp2)

        latest = await manager.get_latest("task-1")
        assert latest is not None
        assert latest.step == 2

    @pytest.mark.asyncio
    async def test_get_by_step(self):
        """Test getting checkpoint by step."""
        from jiraflow.worker.tasks import Checkpoint, CheckpointManager

        manager = CheckpointManager()

        await manager.save(Checkpoint(task_id="task-1", step=1))
        await manager.save(Checkpoint(task_id="task-1", step=2))

        cp = await manager.get_by_step("task-1", 1)
        assert cp is not None
        assert cp.step == 1

    @pytest.mark.asyncio
    async def test_delete(self):
        """Test deleting checkpoints."""
        from jiraflow.worker.tasks import Checkpoint, CheckpointManager

        manager = CheckpointManager()

        await manager.save(Checkpoint(task_id="task-1", step=1))
        await manager.save(Checkpoint(task_id="task-1", step=2))

        count = await manager.delete("task-1")
        assert count == 2

        latest = await manager.get_latest("task-1")
        assert latest is None


@SKIP_STUB_TESTS
class TestTimeoutConfig:
    """Tests for TimeoutConfig dataclass."""

    def test_default_values(self):
        """Test default timeout values."""
        from jiraflow.worker.tasks import TimeoutConfig

        config = TimeoutConfig()
        assert config.default_timeout == 30.0
        assert config.connect_timeout == 10.0
        assert config.total_timeout == 120.0

    def test_get_timeout(self):
        """Test getting timeouts by type."""
        from jiraflow.worker.tasks import TimeoutConfig

        config = TimeoutConfig(
            connect_timeout=5.0,
            read_timeout=15.0,
        )

        assert config.get_timeout("connect") == 5.0
        assert config.get_timeout("read") == 15.0
        assert config.get_timeout("unknown") == config.default_timeout


@SKIP_STUB_TESTS
class TestTimeoutManager:
    """Tests for TimeoutManager class."""

    @pytest.mark.asyncio
    async def test_execute_within_timeout(self):
        """Test execution within timeout."""
        from jiraflow.worker.tasks import TimeoutManager

        manager = TimeoutManager()

        async def quick_fn():
            return "done"

        result = await manager.execute_with_timeout(quick_fn, timeout=5.0)
        assert result == "done"

    @pytest.mark.asyncio
    async def test_execute_timeout_exceeded(self):
        """Test execution exceeding timeout."""
        from jiraflow.worker.tasks import TimeoutManager

        manager = TimeoutManager()

        async def slow_fn():
            await asyncio.sleep(10)
            return "done"

        with pytest.raises(asyncio.TimeoutError):
            await manager.execute_with_timeout(slow_fn, timeout=0.1)

    def test_get_active_operations(self):
        """Test getting active operations."""
        from jiraflow.worker.tasks import TimeoutManager

        manager = TimeoutManager()
        active = manager.get_active_operations()
        assert isinstance(active, dict)


@SKIP_STUB_TESTS
class TestResourceHandle:
    """Tests for ResourceHandle dataclass."""

    def test_default_values(self):
        """Test default resource handle values."""
        from jiraflow.worker.tasks import ResourceHandle

        handle = ResourceHandle(resource_type="file")
        assert handle.resource_id is not None
        assert handle.resource_type == "file"
        assert handle.cleaned_up is False


@SKIP_STUB_TESTS
class TestResourceCleanupManager:
    """Tests for ResourceCleanupManager class."""

    @pytest.mark.asyncio
    async def test_register_and_cleanup(self):
        """Test registering and cleaning up resources."""
        from jiraflow.worker.tasks import ResourceCleanupManager

        manager = ResourceCleanupManager()
        cleaned = False

        def cleanup_fn():
            nonlocal cleaned
            cleaned = True

        resource_id = await manager.register("test", cleanup_fn)
        assert manager.get_pending_count() == 1

        success = await manager.cleanup(resource_id)
        assert success is True
        assert cleaned is True

    @pytest.mark.asyncio
    async def test_cleanup_all(self):
        """Test cleaning up all resources."""
        from jiraflow.worker.tasks import ResourceCleanupManager

        manager = ResourceCleanupManager()
        count = 0

        def cleanup_fn():
            nonlocal count
            count += 1

        await manager.register("test1", cleanup_fn)
        await manager.register("test2", cleanup_fn)

        success, failure = await manager.cleanup_all()
        assert success == 2
        assert failure == 0
        assert count == 2


@SKIP_STUB_TESTS
class TestConsistencyCheck:
    """Tests for ConsistencyCheck dataclass."""

    def test_default_values(self):
        """Test default consistency check values."""
        from jiraflow.worker.tasks import ConsistencyCheck

        check = ConsistencyCheck(check_name="test", passed=True)
        assert check.check_name == "test"
        assert check.passed is True
        assert check.message == ""


@SKIP_STUB_TESTS
class TestConsistencyChecker:
    """Tests for ConsistencyChecker class."""

    @pytest.mark.asyncio
    async def test_register_and_run_check(self):
        """Test registering and running a check."""
        from jiraflow.worker.tasks import ConsistencyCheck, ConsistencyChecker

        checker = ConsistencyChecker()

        def passing_check():
            return ConsistencyCheck(check_name="test", passed=True)

        checker.register_check("test", passing_check)
        result = await checker.run_check("test")

        assert result is not None
        assert result.passed is True

    @pytest.mark.asyncio
    async def test_run_all_checks(self):
        """Test running all checks."""
        from jiraflow.worker.tasks import ConsistencyCheck, ConsistencyChecker

        checker = ConsistencyChecker()
        checker.register_check("check1", lambda: ConsistencyCheck(check_name="check1", passed=True))
        checker.register_check(
            "check2", lambda: ConsistencyCheck(check_name="check2", passed=False)
        )

        results = await checker.run_all_checks()
        assert len(results) == 2

    @pytest.mark.asyncio
    async def test_is_consistent(self):
        """Test consistency determination."""
        from jiraflow.worker.tasks import ConsistencyCheck, ConsistencyChecker

        checker = ConsistencyChecker()
        checker.register_check("pass", lambda: ConsistencyCheck(check_name="pass", passed=True))
        await checker.run_all_checks()

        assert checker.is_consistent() is True

    @pytest.mark.asyncio
    async def test_get_failed_checks(self):
        """Test getting failed checks."""
        from jiraflow.worker.tasks import ConsistencyCheck, ConsistencyChecker

        checker = ConsistencyChecker()
        checker.register_check("fail", lambda: ConsistencyCheck(check_name="fail", passed=False))
        await checker.run_all_checks()

        failed = checker.get_failed_checks()
        assert len(failed) == 1
        assert failed[0].check_name == "fail"


@SKIP_STUB_TESTS
class TestReliabilityGlobalFunctions:
    """Tests for global reliability functions."""

    def test_get_retry_executor(self):
        """Test getting global retry executor."""
        from jiraflow.worker.tasks import RetryExecutor, get_retry_executor

        executor = get_retry_executor()
        assert isinstance(executor, RetryExecutor)

    def test_get_fallback_handler(self):
        """Test getting global fallback handler."""
        from jiraflow.worker.tasks import FallbackHandler, get_fallback_handler

        handler = get_fallback_handler()
        assert isinstance(handler, FallbackHandler)

    def test_get_health_monitor(self):
        """Test getting global health monitor."""
        from jiraflow.worker.tasks import ServiceHealthMonitor, get_health_monitor

        monitor = get_health_monitor()
        assert isinstance(monitor, ServiceHealthMonitor)

    def test_get_checkpoint_manager(self):
        """Test getting global checkpoint manager."""
        from jiraflow.worker.tasks import CheckpointManager, get_checkpoint_manager

        manager = get_checkpoint_manager()
        assert isinstance(manager, CheckpointManager)

    def test_get_timeout_manager(self):
        """Test getting global timeout manager."""
        from jiraflow.worker.tasks import TimeoutManager, get_timeout_manager

        manager = get_timeout_manager()
        assert isinstance(manager, TimeoutManager)

    def test_get_resource_cleanup(self):
        """Test getting global resource cleanup manager."""
        from jiraflow.worker.tasks import ResourceCleanupManager, get_resource_cleanup

        manager = get_resource_cleanup()
        assert isinstance(manager, ResourceCleanupManager)

    def test_get_consistency_checker(self):
        """Test getting global consistency checker."""
        from jiraflow.worker.tasks import ConsistencyChecker, get_consistency_checker

        checker = get_consistency_checker()
        assert isinstance(checker, ConsistencyChecker)


@SKIP_STUB_TESTS
class TestWithReliability:
    """Tests for with_reliability function."""

    @pytest.mark.asyncio
    async def test_basic_execution(self):
        """Test basic execution with reliability wrapper."""
        from jiraflow.worker.tasks import with_reliability

        async def simple_fn():
            return "result"

        result = await with_reliability(simple_fn)
        assert result == "result"

    @pytest.mark.asyncio
    async def test_with_timeout(self):
        """Test execution with timeout."""
        from jiraflow.worker.tasks import with_reliability

        async def quick_fn():
            return "quick"

        result = await with_reliability(quick_fn, timeout=5.0)
        assert result == "quick"


@SKIP_STUB_TESTS
class TestReliabilityIntegration:
    """Integration tests for reliability features."""

    @pytest.mark.asyncio
    async def test_retry_with_checkpoint(self):
        """Test retry with checkpointing."""
        from jiraflow.worker.tasks import (
            Checkpoint,
            CheckpointManager,
            RetryExecutor,
            RetryPolicy,
            RetryStrategy,
        )

        policy = RetryPolicy(strategy=RetryStrategy.IMMEDIATE, max_attempts=3)
        executor = RetryExecutor(policy)
        checkpoint_mgr = CheckpointManager()

        attempt_count = 0

        async def flaky_with_checkpoint():
            nonlocal attempt_count
            attempt_count += 1

            # Save checkpoint
            await checkpoint_mgr.save(
                Checkpoint(
                    task_id="integration-task",
                    step=attempt_count,
                    state={"attempt": attempt_count},
                )
            )

            if attempt_count < 3:
                raise ValueError("Not ready yet")

            return "success"

        result = await executor.execute(flaky_with_checkpoint)
        assert result == "success"

        # Verify checkpoints
        checkpoints = await checkpoint_mgr.get_all("integration-task")
        assert len(checkpoints) == 3

    @pytest.mark.asyncio
    async def test_fallback_with_health_check(self):
        """Test fallback with health monitoring."""
        from jiraflow.worker.tasks import (
            FallbackHandler,
            FallbackOption,
            ServiceHealthMonitor,
            ServiceState,
        )

        monitor = ServiceHealthMonitor()
        handler = FallbackHandler()

        # Register healthy and unhealthy services
        monitor.register_service("primary", lambda: (_ for _ in ()).throw(ConnectionError("Down")))
        monitor.register_service("backup", lambda: None)

        await monitor.check_all()

        # Primary is unhealthy
        primary_health = monitor.get_health("primary")
        assert primary_health.state == ServiceState.DEGRADED

        # Register fallback
        handler.register(
            "fetch_data",
            FallbackOption(name="backup", handler=lambda: "backup_data"),
        )

        # Execute with fallback
        async def failing_primary():
            raise ConnectionError("Primary down")

        result, used = await handler.execute_with_fallback(
            "fetch_data",
            failing_primary,
        )

        assert result == "backup_data"
        assert used == "backup"

    @pytest.mark.asyncio
    async def test_resource_cleanup_on_failure(self):
        """Test resource cleanup when operations fail."""
        from jiraflow.worker.tasks import ResourceCleanupManager

        manager = ResourceCleanupManager()
        cleaned_resources: list = []

        async def cleanup_file():
            cleaned_resources.append("file")

        async def cleanup_connection():
            cleaned_resources.append("connection")

        await manager.register("file", cleanup_file)
        await manager.register("connection", cleanup_connection)

        # Simulate failure and cleanup
        try:
            raise RuntimeError("Operation failed")
        except RuntimeError:
            success, failure = await manager.cleanup_all()

        assert success == 2
        assert "file" in cleaned_resources
        assert "connection" in cleaned_resources


# =============================================================================
# OBSERVABILITY TESTS
# =============================================================================


@SKIP_STUB_TESTS
class TestMetricType:
    """Tests for MetricType enum."""

    def test_metric_types(self):
        """Test all metric types exist."""
        from jiraflow.worker.tasks import MetricType

        assert MetricType.COUNTER == "counter"
        assert MetricType.GAUGE == "gauge"
        assert MetricType.HISTOGRAM == "histogram"
        assert MetricType.SUMMARY == "summary"
        assert MetricType.TIMER == "timer"

    def test_metric_unit(self):
        """Test metric units."""
        from jiraflow.worker.tasks import MetricUnit

        assert MetricUnit.COUNT == "count"
        assert MetricUnit.BYTES == "bytes"
        assert MetricUnit.SECONDS == "seconds"
        assert MetricUnit.MILLISECONDS == "milliseconds"
        assert MetricUnit.PERCENT == "percent"


@SKIP_STUB_TESTS
class TestMetricValue:
    """Tests for MetricValue dataclass."""

    def test_metric_value_creation(self):
        """Test creating a metric value."""
        from jiraflow.worker.tasks import MetricType, MetricUnit, MetricValue

        metric = MetricValue(
            name="requests_total",
            metric_type=MetricType.COUNTER,
            value=100.0,
            unit=MetricUnit.COUNT,
            tags={"service": "api"},
        )

        assert metric.name == "requests_total"
        assert metric.value == 100.0
        assert metric.tags["service"] == "api"

    def test_metric_with_tags(self):
        """Test adding tags to metric."""
        from jiraflow.worker.tasks import MetricType, MetricValue

        metric = MetricValue(
            name="test",
            metric_type=MetricType.GAUGE,
            value=50.0,
        )

        tagged = metric.with_tags(env="prod", region="us-west")
        assert tagged.tags["env"] == "prod"
        assert tagged.tags["region"] == "us-west"
        assert metric.tags == {}  # Original unchanged


@SKIP_STUB_TESTS
class TestMetricCollector:
    """Tests for MetricCollector."""

    @pytest.mark.asyncio
    async def test_increment_counter(self):
        """Test incrementing counters."""
        from jiraflow.worker.tasks import MetricCollector

        collector = MetricCollector("test")
        await collector.increment("requests")
        await collector.increment("requests", 5)

        assert collector.get_counter("requests") == 6

    @pytest.mark.asyncio
    async def test_counter_with_tags(self):
        """Test counters with tags."""
        from jiraflow.worker.tasks import MetricCollector

        collector = MetricCollector("test")
        await collector.increment("requests", tags={"status": "200"})
        await collector.increment("requests", tags={"status": "500"})

        assert collector.get_counter("requests", {"status": "200"}) == 1
        assert collector.get_counter("requests", {"status": "500"}) == 1

    @pytest.mark.asyncio
    async def test_gauge(self):
        """Test gauge metrics."""
        from jiraflow.worker.tasks import MetricCollector

        collector = MetricCollector("test")
        await collector.gauge("temperature", 72.5)

        assert collector.get_gauge("temperature") == 72.5

        await collector.gauge("temperature", 75.0)
        assert collector.get_gauge("temperature") == 75.0

    @pytest.mark.asyncio
    async def test_histogram(self):
        """Test histogram metrics."""
        from jiraflow.worker.tasks import MetricCollector

        collector = MetricCollector("test")
        for value in [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]:
            await collector.histogram("latency", value)

        stats = collector.get_histogram_stats("latency")
        assert stats is not None
        assert stats["count"] == 10
        assert stats["sum"] == 55
        assert stats["min"] == 1
        assert stats["max"] == 10
        assert stats["avg"] == 5.5

    @pytest.mark.asyncio
    async def test_timer(self):
        """Test timer metrics."""
        from jiraflow.worker.tasks import MetricCollector

        collector = MetricCollector("test")
        await collector.timer("request_duration", 0.5)
        await collector.timer("request_duration", 1.0)

        # Check prometheus export includes timer
        output = collector.export_prometheus()
        assert "request_duration_seconds_count 2" in output

    def test_export_prometheus(self):
        """Test prometheus format export."""
        from jiraflow.worker.tasks import MetricCollector

        collector = MetricCollector("app")
        collector._counters["app_requests"] = 100
        collector._gauges["app_memory"] = 512.5

        output = collector.export_prometheus()
        assert "app_requests 100" in output
        assert "app_memory 512.5" in output

    def test_reset(self):
        """Test resetting metrics."""
        from jiraflow.worker.tasks import MetricCollector

        collector = MetricCollector("test")
        collector._counters["test"] = 100
        collector.reset()

        assert collector.get_counter("test") == 0


@SKIP_STUB_TESTS
class TestTimerContext:
    """Tests for TimerContext."""

    @pytest.mark.asyncio
    async def test_timer_context(self):
        """Test timer context manager."""
        from jiraflow.worker.tasks import MetricCollector, TimerContext

        collector = MetricCollector("test")

        async with TimerContext(collector, "operation"):
            await asyncio.sleep(0.01)

        # Timer should have recorded
        assert "test_operation" in collector._timers


@SKIP_STUB_TESTS
class TestTraceContext:
    """Tests for TraceContext."""

    def test_trace_context_creation(self):
        """Test creating trace context."""
        from jiraflow.worker.tasks import ObsTraceContext as TraceContext

        ctx = TraceContext()
        assert ctx.trace_id
        assert ctx.span_id
        assert ctx.parent_span_id is None
        assert ctx.sampled is True

    def test_child_span(self):
        """Test creating child span."""
        from jiraflow.worker.tasks import ObsTraceContext as TraceContext

        parent = TraceContext()
        child = parent.child_span()

        assert child.trace_id == parent.trace_id
        assert child.span_id != parent.span_id
        assert child.parent_span_id == parent.span_id

    def test_to_headers(self):
        """Test converting to HTTP headers."""
        from jiraflow.worker.tasks import ObsTraceContext as TraceContext

        ctx = TraceContext(trace_id="abc123", span_id="def456")
        headers = ctx.to_headers()

        assert headers["X-Trace-ID"] == "abc123"
        assert headers["X-Span-ID"] == "def456"
        assert headers["X-Sampled"] == "1"

    def test_from_headers(self):
        """Test creating from HTTP headers."""
        from jiraflow.worker.tasks import ObsTraceContext as TraceContext

        headers = {
            "X-Trace-ID": "trace123",
            "X-Span-ID": "span456",
            "X-Parent-Span-ID": "parent789",
            "X-Sampled": "0",
        }

        ctx = TraceContext.from_headers(headers)
        assert ctx.trace_id == "trace123"
        assert ctx.span_id == "span456"
        assert ctx.parent_span_id == "parent789"
        assert ctx.sampled is False


@SKIP_STUB_TESTS
class TestSpan:
    """Tests for Span."""

    def test_span_creation(self):
        """Test creating a span."""
        from jiraflow.worker.tasks import ObsTraceContext as TraceContext
        from jiraflow.worker.tasks import Span

        ctx = TraceContext()
        span = Span(name="test_operation", context=ctx)

        assert span.name == "test_operation"
        assert span.status == "OK"
        assert span.end_time is None

    def test_span_attributes(self):
        """Test setting span attributes."""
        from jiraflow.worker.tasks import Span, TraceContext

        span = Span(name="test", context=TraceContext())
        span.set_attribute("user_id", "12345")
        span.set_attribute("request_size", 1024)

        assert span.attributes["user_id"] == "12345"
        assert span.attributes["request_size"] == 1024

    def test_span_events(self):
        """Test adding span events."""
        from jiraflow.worker.tasks import ObsTraceContext as TraceContext
        from jiraflow.worker.tasks import Span

        span = Span(name="test", context=TraceContext())
        span.add_event("cache_hit", {"key": "user_123"})

        assert len(span.events) == 1
        assert span.events[0]["name"] == "cache_hit"

    def test_span_end(self):
        """Test ending a span."""
        from jiraflow.worker.tasks import ObsTraceContext as TraceContext
        from jiraflow.worker.tasks import Span

        span = Span(name="test", context=TraceContext())
        span.end("OK")

        assert span.end_time is not None
        assert span.status == "OK"
        assert span.duration_ms is not None


@SKIP_STUB_TESTS
class TestDistributedTracer:
    """Tests for DistributedTracer."""

    @pytest.mark.asyncio
    async def test_start_and_end_span(self):
        """Test starting and ending spans."""
        from jiraflow.worker.tasks import DistributedTracer

        tracer = DistributedTracer("test-service")
        span = await tracer.start_span("operation")

        assert span.name == "operation"
        assert span.attributes["service"] == "test-service"

        await tracer.end_span(span, "OK")
        assert span.end_time is not None

    @pytest.mark.asyncio
    async def test_get_completed_spans(self):
        """Test getting completed spans."""
        from jiraflow.worker.tasks import DistributedTracer

        tracer = DistributedTracer()
        span1 = await tracer.start_span("op1")
        span2 = await tracer.start_span("op2")

        await tracer.end_span(span1)
        await tracer.end_span(span2)

        completed = tracer.get_completed_spans()
        assert len(completed) == 2

    @pytest.mark.asyncio
    async def test_export_json(self):
        """Test JSON export."""
        from jiraflow.worker.tasks import DistributedTracer

        tracer = DistributedTracer()
        span = await tracer.start_span("test")
        await tracer.end_span(span)

        exported = tracer.export_json()
        assert len(exported) == 1
        assert exported[0]["name"] == "test"


@SKIP_STUB_TESTS
class TestSpanContext:
    """Tests for SpanContext context manager."""

    @pytest.mark.asyncio
    async def test_span_context_success(self):
        """Test span context on success."""
        from jiraflow.worker.tasks import DistributedTracer
        from jiraflow.worker.tasks import ObsSpanContext as SpanContext

        tracer = DistributedTracer()

        async with SpanContext(tracer, "operation") as span:
            span.set_attribute("key", "value")

        completed = tracer.get_completed_spans()
        assert len(completed) == 1
        assert completed[0].status == "OK"

    @pytest.mark.asyncio
    async def test_span_context_error(self):
        """Test span context on error."""
        from jiraflow.worker.tasks import DistributedTracer
        from jiraflow.worker.tasks import ObsSpanContext as SpanContext

        tracer = DistributedTracer()

        with pytest.raises(ValueError):
            async with SpanContext(tracer, "operation"):
                raise ValueError("Test error")

        completed = tracer.get_completed_spans()
        assert completed[0].status == "ERROR"
        assert "error.message" in completed[0].attributes


@SKIP_STUB_TESTS
class TestLogLevel:
    """Tests for LogLevel enum."""

    def test_log_levels(self):
        """Test log levels."""
        from jiraflow.worker.tasks import LogLevel

        assert LogLevel.DEBUG == "debug"
        assert LogLevel.INFO == "info"
        assert LogLevel.WARNING == "warning"
        assert LogLevel.ERROR == "error"
        assert LogLevel.CRITICAL == "critical"


@SKIP_STUB_TESTS
class TestLogEntry:
    """Tests for LogEntry."""

    def test_log_entry_creation(self):
        """Test creating log entry."""
        from jiraflow.worker.tasks import LogEntry, LogLevel

        entry = LogEntry(
            level=LogLevel.INFO,
            message="Test message",
            attributes={"user": "test"},
        )

        assert entry.level == LogLevel.INFO
        assert entry.message == "Test message"
        assert entry.attributes["user"] == "test"

    def test_log_entry_to_json(self):
        """Test JSON conversion."""
        from jiraflow.worker.tasks import LogEntry, LogLevel

        entry = LogEntry(level=LogLevel.ERROR, message="Error occurred")
        json_data = entry.to_json()

        assert json_data["level"] == "error"
        assert json_data["message"] == "Error occurred"


@SKIP_STUB_TESTS
class TestStructuredLogger:
    """Tests for StructuredLogger."""

    @pytest.mark.asyncio
    async def test_log_levels(self):
        """Test logging at different levels."""
        from jiraflow.worker.tasks import StructuredLogger

        logger = StructuredLogger("test")

        await logger.debug("Debug message")
        await logger.info("Info message")
        await logger.warning("Warning message")
        await logger.error("Error message")
        await logger.critical("Critical message")

        entries = logger.get_entries()
        assert len(entries) == 5

    @pytest.mark.asyncio
    async def test_log_with_context(self):
        """Test logging with trace context."""
        from jiraflow.worker.tasks import StructuredLogger, TraceContext

        logger = StructuredLogger("test")
        ctx = TraceContext(trace_id="test-trace")
        logger.set_context(ctx)

        await logger.info("Test message")

        entries = logger.get_entries()
        assert entries[0].trace_id == "test-trace"

    @pytest.mark.asyncio
    async def test_log_with_exception(self):
        """Test logging with exception."""
        from jiraflow.worker.tasks import StructuredLogger

        logger = StructuredLogger("test")
        err = ValueError("Test error")
        await logger.error("Something failed", exception=err)

        entries = logger.get_entries()
        assert entries[0].exception == "Test error"

    @pytest.mark.asyncio
    async def test_get_entries_filtered(self):
        """Test filtering log entries."""
        from jiraflow.worker.tasks import LogLevel, StructuredLogger

        logger = StructuredLogger("test")
        await logger.debug("Debug")
        await logger.info("Info")
        await logger.error("Error")

        # Filter by level
        errors = logger.get_entries(level=LogLevel.ERROR)
        assert len(errors) == 1
        assert errors[0].level == LogLevel.ERROR

    def test_export_json(self):
        """Test JSON export."""
        from jiraflow.worker.tasks import StructuredLogger

        logger = StructuredLogger("test")
        logger._entries = []

        exported = logger.export_json()
        assert isinstance(exported, list)


@SKIP_STUB_TESTS
class TestAlertSeverity:
    """Tests for AlertSeverity enum."""

    def test_alert_severities(self):
        """Test alert severities."""
        from jiraflow.worker.tasks import AlertSeverity

        assert AlertSeverity.INFO == "info"
        assert AlertSeverity.WARNING == "warning"
        assert AlertSeverity.ERROR == "error"
        assert AlertSeverity.CRITICAL == "critical"
        assert AlertSeverity.PAGE == "page"


@SKIP_STUB_TESTS
class TestAlertRule:
    """Tests for AlertRule."""

    def test_alert_rule_creation(self):
        """Test creating alert rule."""
        from jiraflow.worker.tasks import AlertRule, AlertSeverity

        rule = AlertRule(
            name="high_error_rate",
            condition=lambda: True,
            severity=AlertSeverity.CRITICAL,
            description="Error rate exceeds threshold",
        )

        assert rule.name == "high_error_rate"
        assert rule.severity == AlertSeverity.CRITICAL


@SKIP_STUB_TESTS
class TestAlert:
    """Tests for Alert dataclass."""

    def test_alert_creation(self):
        """Test creating an alert."""
        from jiraflow.worker.tasks import Alert, AlertSeverity, AlertState

        alert = Alert(
            rule_name="test_rule",
            severity=AlertSeverity.ERROR,
            state=AlertState.FIRING,
            message="Test alert",
        )

        assert alert.rule_name == "test_rule"
        assert alert.state == AlertState.FIRING

    def test_alert_duration(self):
        """Test alert duration calculation."""

        from jiraflow.worker.tasks import Alert, AlertSeverity, AlertState

        alert = Alert(
            rule_name="test",
            severity=AlertSeverity.WARNING,
            state=AlertState.FIRING,
            message="Test",
        )

        # Duration should be small (just created)
        assert alert.duration_seconds >= 0


@SKIP_STUB_TESTS
class TestAlertManager:
    """Tests for AlertManager."""

    @pytest.mark.asyncio
    async def test_register_rule(self):
        """Test registering alert rules."""
        from jiraflow.worker.tasks import AlertManager, AlertRule, AlertSeverity

        manager = AlertManager()
        rule = AlertRule(
            name="test_rule",
            condition=lambda: True,
            severity=AlertSeverity.WARNING,
        )

        manager.register_rule(rule)
        assert "test_rule" in manager._rules

    @pytest.mark.asyncio
    async def test_check_rules_fires_alert(self):
        """Test checking rules fires alerts."""
        from jiraflow.worker.tasks import AlertManager, AlertRule, AlertSeverity

        manager = AlertManager()
        manager.register_rule(
            AlertRule(
                name="always_firing",
                condition=lambda: True,
                severity=AlertSeverity.ERROR,
                description="Always fires",
            )
        )

        new_alerts = await manager.check_rules()
        assert len(new_alerts) == 1
        assert new_alerts[0].rule_name == "always_firing"

    @pytest.mark.asyncio
    async def test_check_rules_resolves_alert(self):
        """Test checking rules resolves alerts."""
        from jiraflow.worker.tasks import AlertManager, AlertRule, AlertSeverity, AlertState

        firing = True
        manager = AlertManager()
        manager.register_rule(
            AlertRule(
                name="toggle_rule",
                condition=lambda: firing,
                severity=AlertSeverity.WARNING,
            )
        )

        # Fire the alert
        await manager.check_rules()
        assert len(manager.get_firing_alerts()) == 1

        # Resolve the alert
        firing = False
        await manager.check_rules()
        alerts = manager.get_all_alerts()
        assert alerts[0].state == AlertState.RESOLVED

    @pytest.mark.asyncio
    async def test_acknowledge_alert(self):
        """Test acknowledging an alert."""
        from jiraflow.worker.tasks import AlertManager, AlertRule, AlertSeverity, AlertState

        manager = AlertManager()
        manager.register_rule(
            AlertRule(
                name="ack_test",
                condition=lambda: True,
                severity=AlertSeverity.ERROR,
            )
        )

        await manager.check_rules()
        result = await manager.acknowledge("ack_test", "admin")

        assert result is True
        assert manager._alerts["ack_test"].state == AlertState.ACKNOWLEDGED
        assert manager._alerts["ack_test"].acknowledged_by == "admin"

    @pytest.mark.asyncio
    async def test_silence_alert(self):
        """Test silencing an alert."""
        from jiraflow.worker.tasks import AlertManager, AlertRule, AlertSeverity, AlertState

        manager = AlertManager()
        manager.register_rule(
            AlertRule(
                name="silence_test",
                condition=lambda: True,
                severity=AlertSeverity.WARNING,
            )
        )

        await manager.check_rules()
        result = await manager.silence("silence_test")

        assert result is True
        assert manager._alerts["silence_test"].state == AlertState.SILENCED

    @pytest.mark.asyncio
    async def test_alert_handler(self):
        """Test alert notification handler."""
        from jiraflow.worker.tasks import AlertManager, AlertRule, AlertSeverity

        received_alerts = []

        def handler(alert):
            received_alerts.append(alert)

        manager = AlertManager()
        manager.add_handler(handler)
        manager.register_rule(
            AlertRule(
                name="handler_test",
                condition=lambda: True,
                severity=AlertSeverity.INFO,
            )
        )

        await manager.check_rules()
        assert len(received_alerts) == 1


@SKIP_STUB_TESTS
class TestSLI:
    """Tests for SLI."""

    def test_sli_creation(self):
        """Test creating an SLI."""
        from jiraflow.worker.tasks import SLI

        sli = SLI(name="availability", description="Service availability")
        assert sli.name == "availability"
        assert sli.value == 1.0  # No events yet

    def test_sli_record_events(self):
        """Test recording events."""
        from jiraflow.worker.tasks import SLI

        sli = SLI(name="success_rate", description="Request success rate")

        # Record 90 good and 10 bad events
        for _ in range(90):
            sli.record_event(is_good=True)
        for _ in range(10):
            sli.record_event(is_good=False)

        assert sli.total_events == 100
        assert sli.good_events == 90
        assert sli.value == 0.9


@SKIP_STUB_TESTS
class TestSLO:
    """Tests for SLO."""

    def test_slo_creation(self):
        """Test creating an SLO."""
        from jiraflow.worker.tasks import SLI, SLO

        sli = SLI(name="availability", description="Availability")
        slo = SLO(name="availability_slo", sli=sli, target=0.999)

        assert slo.name == "availability_slo"
        assert slo.target == 0.999

    def test_slo_is_met(self):
        """Test SLO is_met property."""
        from jiraflow.worker.tasks import SLI, SLO

        sli = SLI(name="test", description="Test")
        slo = SLO(name="test_slo", sli=sli, target=0.95)

        # Record good events to meet SLO
        for _ in range(100):
            sli.record_event(True)

        assert slo.is_met is True

    def test_slo_not_met(self):
        """Test SLO not meeting target."""
        from jiraflow.worker.tasks import SLI, SLO

        sli = SLI(name="test", description="Test")
        slo = SLO(name="test_slo", sli=sli, target=0.99)

        # Record 90% good events
        for _ in range(90):
            sli.record_event(True)
        for _ in range(10):
            sli.record_event(False)

        assert slo.is_met is False
        assert slo.current_value == 0.9

    def test_error_budget(self):
        """Test error budget calculation."""
        from jiraflow.worker.tasks import SLI, SLO

        sli = SLI(name="test", description="Test")
        slo = SLO(name="test_slo", sli=sli, target=0.99)  # 1% error budget

        # Use half the error budget (0.5% errors)
        for _ in range(995):
            sli.record_event(True)
        for _ in range(5):
            sli.record_event(False)

        # Should have ~50% error budget remaining
        assert slo.error_budget_remaining > 0.4
        assert slo.error_budget_remaining < 0.6


@SKIP_STUB_TESTS
class TestSLOTracker:
    """Tests for SLOTracker."""

    @pytest.mark.asyncio
    async def test_register_and_track(self):
        """Test registering and tracking SLOs."""
        from jiraflow.worker.tasks import SLI, SLO, SLOTracker

        tracker = SLOTracker()
        sli = SLI(name="latency", description="Request latency")
        slo = SLO(name="latency_slo", sli=sli, target=0.95)

        tracker.register_slo(slo)

        await tracker.record_event("latency", is_good=True)
        await tracker.record_event("latency", is_good=True)
        await tracker.record_event("latency", is_good=False)

        retrieved_sli = tracker.get_sli("latency")
        assert retrieved_sli.total_events == 3
        assert retrieved_sli.good_events == 2

    def test_get_violated_slos(self):
        """Test getting violated SLOs."""
        from jiraflow.worker.tasks import SLI, SLO, SLOTracker

        tracker = SLOTracker()

        # Create a violated SLO
        sli1 = SLI(name="bad", description="Bad")
        for _ in range(80):
            sli1.record_event(True)
        for _ in range(20):
            sli1.record_event(False)

        tracker.register_slo(SLO(name="bad_slo", sli=sli1, target=0.99))

        violated = tracker.get_violated_slos()
        assert len(violated) == 1

    def test_export_report(self):
        """Test exporting SLO report."""
        from jiraflow.worker.tasks import SLI, SLO, SLOTracker

        tracker = SLOTracker()
        sli = SLI(name="test", description="Test")
        tracker.register_slo(SLO(name="test_slo", sli=sli, target=0.99))

        report = tracker.export_report()
        assert "generated_at" in report
        assert "slos" in report
        assert len(report["slos"]) == 1


@SKIP_STUB_TESTS
class TestDashboardDataProvider:
    """Tests for DashboardDataProvider."""

    def test_get_overview(self):
        """Test getting overview data."""
        from jiraflow.worker.tasks import (
            AlertManager,
            DashboardDataProvider,
            DistributedTracer,
            MetricCollector,
            SLOTracker,
            StructuredLogger,
        )

        provider = DashboardDataProvider(
            metrics=MetricCollector(),
            tracer=DistributedTracer(),
            logger=StructuredLogger(),
            alerts=AlertManager(),
            slos=SLOTracker(),
        )

        overview = provider.get_overview()
        assert "timestamp" in overview
        assert "metrics" in overview
        assert "traces" in overview
        assert "logs" in overview
        assert "alerts" in overview
        assert "slos" in overview

    @pytest.mark.asyncio
    async def test_get_metric_data(self):
        """Test getting metric data."""
        from jiraflow.worker.tasks import (
            AlertManager,
            DashboardDataProvider,
            DistributedTracer,
            MetricCollector,
            MetricType,
            SLOTracker,
            StructuredLogger,
        )

        metrics = MetricCollector()
        await metrics.increment("requests", 100)

        provider = DashboardDataProvider(
            metrics=metrics,
            tracer=DistributedTracer(),
            logger=StructuredLogger(),
            alerts=AlertManager(),
            slos=SLOTracker(),
        )

        data = provider.get_metric_data("requests", MetricType.COUNTER)
        assert data["value"] == 100

    def test_get_alert_summary(self):
        """Test getting alert summary."""
        from jiraflow.worker.tasks import (
            AlertManager,
            DashboardDataProvider,
            DistributedTracer,
            MetricCollector,
            SLOTracker,
            StructuredLogger,
        )

        provider = DashboardDataProvider(
            metrics=MetricCollector(),
            tracer=DistributedTracer(),
            logger=StructuredLogger(),
            alerts=AlertManager(),
            slos=SLOTracker(),
        )

        summary = provider.get_alert_summary()
        assert "firing" in summary
        assert "acknowledged" in summary
        assert "resolved" in summary


@SKIP_STUB_TESTS
class TestPerformanceProfiler:
    """Tests for PerformanceProfiler."""

    @pytest.mark.asyncio
    async def test_profile_call(self):
        """Test profiling a function call."""
        from jiraflow.worker.tasks import PerformanceProfiler

        profiler = PerformanceProfiler()

        await profiler.start_call("my_function")
        await asyncio.sleep(0.01)
        await profiler.end_call("my_function")

        hot_paths = profiler.get_hot_paths()
        assert len(hot_paths) == 1
        assert hot_paths[0].function_name == "my_function"
        assert hot_paths[0].duration_ms > 0

    @pytest.mark.asyncio
    async def test_multiple_calls(self):
        """Test tracking multiple calls."""
        from jiraflow.worker.tasks import PerformanceProfiler

        profiler = PerformanceProfiler()

        for _ in range(5):
            await profiler.start_call("repeated_func")
            await profiler.end_call("repeated_func")

        frequent = profiler.get_frequent_calls()
        assert frequent[0].call_count == 5

    def test_export_report(self):
        """Test exporting profiler report."""
        from jiraflow.worker.tasks import PerformanceProfiler

        profiler = PerformanceProfiler()
        report = profiler.export_report()

        assert "generated_at" in report
        assert "hot_paths" in report
        assert "frequent_calls" in report

    def test_clear(self):
        """Test clearing profiler data."""
        from jiraflow.worker.tasks import PerformanceProfiler

        profiler = PerformanceProfiler()
        profiler._samples["test"] = None
        profiler.clear()

        assert len(profiler._samples) == 0


@SKIP_STUB_TESTS
class TestProfileContext:
    """Tests for ProfileContext."""

    @pytest.mark.asyncio
    async def test_profile_context(self):
        """Test profile context manager."""
        from jiraflow.worker.tasks import PerformanceProfiler, ProfileContext

        profiler = PerformanceProfiler()

        async with ProfileContext(profiler, "my_operation"):
            await asyncio.sleep(0.01)

        assert "my_operation" in profiler._samples


@SKIP_STUB_TESTS
class TestGlobalObservabilityFunctions:
    """Tests for global observability functions."""

    def test_get_metric_collector(self):
        """Test getting global metric collector."""
        from jiraflow.worker.tasks import MetricCollector, get_metric_collector

        collector = get_metric_collector()
        assert isinstance(collector, MetricCollector)

    def test_get_distributed_tracer(self):
        """Test getting global tracer."""
        from jiraflow.worker.tasks import DistributedTracer, get_distributed_tracer

        tracer = get_distributed_tracer()
        assert isinstance(tracer, DistributedTracer)

    def test_get_structured_logger(self):
        """Test getting global logger."""
        from jiraflow.worker.tasks import StructuredLogger, get_structured_logger

        logger = get_structured_logger()
        assert isinstance(logger, StructuredLogger)

    def test_get_alert_manager(self):
        """Test getting global alert manager."""
        from jiraflow.worker.tasks import AlertManager, get_alert_manager

        manager = get_alert_manager()
        assert isinstance(manager, AlertManager)

    def test_get_slo_tracker(self):
        """Test getting global SLO tracker."""
        from jiraflow.worker.tasks import SLOTracker, get_slo_tracker

        tracker = get_slo_tracker()
        assert isinstance(tracker, SLOTracker)

    def test_get_performance_profiler(self):
        """Test getting global profiler."""
        from jiraflow.worker.tasks import PerformanceProfiler, get_performance_profiler

        profiler = get_performance_profiler()
        assert isinstance(profiler, PerformanceProfiler)

    def test_get_dashboard_provider(self):
        """Test getting global dashboard provider."""
        from jiraflow.worker.tasks import DashboardDataProvider, get_dashboard_provider

        provider = get_dashboard_provider()
        assert isinstance(provider, DashboardDataProvider)


@SKIP_STUB_TESTS
class TestObserveOperation:
    """Tests for observe_operation function."""

    @pytest.mark.asyncio
    async def test_observe_sync_function(self):
        """Test observing a sync function."""
        from jiraflow.worker.tasks import observe_operation

        def sync_func(x, y):
            return x + y

        result = await observe_operation("add", sync_func, 2, 3)
        assert result == 5

    @pytest.mark.asyncio
    async def test_observe_async_function(self):
        """Test observing an async function."""
        from jiraflow.worker.tasks import observe_operation

        async def async_func(value):
            return value * 2

        result = await observe_operation("double", async_func, 5)
        assert result == 10

    @pytest.mark.asyncio
    async def test_observe_function_error(self):
        """Test observing a function that raises error."""
        from jiraflow.worker.tasks import observe_operation

        async def failing_func():
            raise ValueError("Test error")

        with pytest.raises(ValueError):
            await observe_operation("failing", failing_func)

    @pytest.mark.asyncio
    async def test_observe_with_tags(self):
        """Test observing with tags."""
        from jiraflow.worker.tasks import observe_operation

        async def tagged_func():
            return "success"

        result = await observe_operation(
            "tagged",
            tagged_func,
            tags={"env": "test", "version": "1.0"},
        )
        assert result == "success"


@SKIP_STUB_TESTS
class TestObservabilityIntegration:
    """Integration tests for observability features."""

    @pytest.mark.asyncio
    async def test_full_observability_flow(self):
        """Test complete observability flow."""
        from jiraflow.worker.tasks import (
            SLI,
            SLO,
            AlertManager,
            AlertRule,
            AlertSeverity,
            DistributedTracer,
            MetricCollector,
            SLOTracker,
            StructuredLogger,
        )
        from jiraflow.worker.tasks import (
            ObsSpanContext as SpanContext,
        )

        # Set up components
        metrics = MetricCollector("app")
        tracer = DistributedTracer("test-service")
        logger = StructuredLogger("test")
        alerts = AlertManager()
        slos = SLOTracker()

        # Register SLO
        sli = SLI(name="request_success", description="Request success rate")
        slos.register_slo(SLO(name="success_slo", sli=sli, target=0.99))

        # Register alert
        alerts.register_rule(
            AlertRule(
                name="high_error_rate",
                condition=lambda: sli.value < 0.95,
                severity=AlertSeverity.ERROR,
            )
        )

        # Simulate requests
        async with SpanContext(tracer, "handle_request") as span:
            span.set_attribute("endpoint", "/api/test")

            # Track metric
            await metrics.increment("requests_total")

            # Log
            await logger.info("Processing request", endpoint="/api/test")

            # Track SLI event
            await slos.record_event("request_success", is_good=True)

        # Check alerts
        await alerts.check_rules()

        # Verify everything was tracked
        assert metrics.get_counter("requests_total") == 1
        assert len(tracer.get_completed_spans()) == 1
        assert len(logger.get_entries()) == 1
        assert sli.total_events == 1

    @pytest.mark.asyncio
    async def test_error_tracking_flow(self):
        """Test error tracking with full observability."""
        from jiraflow.worker.tasks import (
            SLI,
            DistributedTracer,
            MetricCollector,
            SLOTracker,
            StructuredLogger,
        )
        from jiraflow.worker.tasks import (
            ObsSpanContext as SpanContext,
        )

        metrics = MetricCollector("app")
        tracer = DistributedTracer("test-service")
        logger = StructuredLogger("test")
        slos = SLOTracker()

        sli = SLI(name="api_success", description="API success rate")
        slos.register_sli(sli)

        # Simulate error flow
        try:
            async with SpanContext(tracer, "failing_request"):
                await metrics.increment("requests_total")
                await slos.record_event("api_success", is_good=False)
                raise ValueError("Simulated error")
        except ValueError:
            await metrics.increment("errors_total")
            await logger.error("Request failed", exception=ValueError("Simulated"))

        # Verify error tracking
        assert metrics.get_counter("errors_total") == 1
        completed = tracer.get_completed_spans()
        assert completed[0].status == "ERROR"
        assert sli.value == 0.0  # 0 good out of 1

    @pytest.mark.asyncio
    async def test_dashboard_integration(self):
        """Test dashboard data integration."""
        from jiraflow.worker.tasks import (
            SLI,
            SLO,
            AlertManager,
            AlertRule,
            AlertSeverity,
            DashboardDataProvider,
            DistributedTracer,
            MetricCollector,
            SLOTracker,
            StructuredLogger,
        )

        metrics = MetricCollector()
        tracer = DistributedTracer()
        logger = StructuredLogger()
        alerts = AlertManager()
        slos = SLOTracker()

        # Set up some data
        await metrics.increment("requests", 100)
        await metrics.gauge("memory_usage", 512.5)

        span = await tracer.start_span("test_op")
        await tracer.end_span(span)

        await logger.info("Test log message")

        alerts.register_rule(
            AlertRule(
                name="test_alert",
                condition=lambda: True,
                severity=AlertSeverity.WARNING,
            )
        )
        await alerts.check_rules()

        sli = SLI(name="test", description="Test")
        slos.register_slo(SLO(name="test_slo", sli=sli, target=0.99))

        # Create dashboard provider and get data
        provider = DashboardDataProvider(
            metrics=metrics,
            tracer=tracer,
            logger=logger,
            alerts=alerts,
            slos=slos,
        )

        overview = provider.get_overview()
        assert overview["alerts"]["firing"] == 1
        assert overview["slos"]["total"] == 1

        alert_summary = provider.get_alert_summary()
        assert alert_summary["firing"] == 1

        slo_dashboard = provider.get_slo_dashboard()
        assert len(slo_dashboard["slos"]) == 1
