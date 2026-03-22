from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from jiraflow.worker.handlers.ticket import ProcessTicketHandler


@pytest.mark.asyncio
async def test_process_ticket_handler_full_flow(mock_jira_client):
    # Setup
    handler = ProcessTicketHandler()
    organization_id = uuid4()
    ticket_id = "PROJ-123"

    # Mock Context and DB
    mock_db = MagicMock()
    mock_session = AsyncMock()
    mock_db.session.return_value.__aenter__.return_value = mock_session

    # Mock DB Result for JiraIntegration
    mock_integration = MagicMock()
    mock_integration.cloud_id = "cloud-id"
    mock_integration.access_token = "access-token"
    mock_integration.refresh_token = "refresh-token"
    mock_integration.is_active = True

    mock_result = MagicMock()
    mock_result.scalar_one_or_none.return_value = mock_integration
    mock_session.execute.return_value = mock_result

    ctx = {"db": mock_db}

    # Mock Jira Issue Response (needs to be an object, not dict)
    mock_issue = MagicMock()
    mock_issue.key = ticket_id
    mock_issue.summary = "Test Issue"
    mock_issue.description = "Test Description"
    mock_issue.issue_type = "Bug"
    mock_issue.priority = "High"
    mock_issue.labels = []
    mock_issue.components = []
    mock_issue.reporter = MagicMock()
    mock_issue.reporter.display_name = "Test User"
    mock_issue.created.isoformat.return_value = "2023-01-01T00:00:00Z"
    mock_issue.comments = []

    mock_jira_client.get_issue.return_value = mock_issue

    # Mock Triage Engine
    with (
        patch("jiraflow.worker.handlers.ticket.TriageEngine") as MockTriageEngine,
        patch("jiraflow.worker.handlers.ticket.JiraClient") as MockJiraClientClass,
    ):
        # Configure MockJiraClientClass to return the fixture mock
        MockJiraClientClass.return_value = mock_jira_client

        mock_engine = MockTriageEngine.return_value
        mock_triage_result = MagicMock()
        mock_triage_result.overall_score = 85
        mock_triage_result.automation_ready = True
        mock_triage_result.recommendation = "auto"
        mock_triage_result.reasoning = "Clear bug"
        mock_triage_result.breakdown = {"clarity": 10}

        mock_engine.triage = AsyncMock(return_value=mock_triage_result)

        # Mock Cache
        with patch("jiraflow.worker.handlers.ticket.cache") as mock_cache:
            mock_cache.get = AsyncMock(return_value=None)
            mock_cache.set = AsyncMock()

            # Execute
            result = await handler.execute(
                ctx, ticket_id=ticket_id, organization_id=organization_id, action="analyze"
            )

            # Assertions
            assert result["status"] == "analyzed"
            assert result["data"]["triage_score"] == 85

            # Verify Jira Sync
            # Note: mock_jira_client is the one yielded by the fixture.
            # However, ProcessTicketHandler instantiates a NEW JiraClient.
            # We need to ensure the fixture patches the class instantiation.
            # The conftest fixture does patch("jiraflow.integrations.jira.JiraClient"),
            # so any instantiation returns the mock.

            # Since the handler instantiates a new client:
            # jira_client = JiraClient(...)
            # This returns the mock object from the patch.

            mock_jira_client.get_issue.assert_called()
            mock_jira_client.add_comment.assert_called_once()

            # Verify comment content
            args, _ = mock_jira_client.add_comment.call_args
            assert "85/100" in args[1]
            assert "AUTO" in args[1]
            assert "✅ Yes" in args[1]

            # Verify label update
            mock_jira_client.update_issue.assert_called_once()
