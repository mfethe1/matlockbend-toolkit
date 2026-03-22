"""Tests for run_autonomous_agent worker task - agent execution logic."""

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from jiraflow.agents.task import TaskResult, TaskType


class TestRunAutonomousAgent:
    """Tests for BLOCKER-002 Step 6: Run autonomous agent worker."""

    @pytest.fixture
    def mock_ticket(self):
        """Create mock ticket from database with triage results."""
        ticket = MagicMock()
        ticket.id = uuid4()
        ticket.organization_id = uuid4()
        ticket.jira_key = "TEST-123"
        ticket.project_key = "TEST"
        ticket.summary = "Fix NullPointerException in UserService"
        ticket.description = "Users get NPE when calling getUserById with null"
        ticket.issue_type = "Bug"
        ticket.priority = "High"
        ticket.triage_category = "bug_fix"
        ticket.triage_complexity = "simple"
        ticket.triage_result = {
            "analysis": {
                "suggested_approach": "Add null check before accessing user object",
                "code_locations": [
                    {"file_path": "src/services/UserService.java", "confidence": 0.9}
                ],
            }
        }
        return ticket

    @pytest.fixture
    def mock_github_integration(self):
        """Create mock GitHub integration."""
        integration = MagicMock()
        integration.installation_id = 12345
        integration.metadata = {"default_repo": "https://github.com/testorg/testrepo"}
        return integration

    @pytest.fixture
    def mock_task_result(self):
        """Create successful task result."""
        return TaskResult(
            task_id=uuid4(),
            success=True,
            summary="Successfully fixed NPE by adding null check",
            files_modified=[{"path": "src/services/UserService.java"}],
            pr_created=True,
            pr_url="https://github.com/testorg/testrepo/pull/42",
        )

    @pytest.mark.asyncio
    async def test_run_autonomous_agent_successful_execution(
        self, mock_ticket, mock_github_integration, mock_task_result
    ):
        """RED: Agent should fetch ticket, run agent, and store results."""
        from jiraflow.worker.tasks import run_autonomous_agent

        with patch("jiraflow.core.database.db") as mock_db:
            # Setup database mock
            mock_session = AsyncMock()
            mock_db.session.return_value.__aenter__.return_value = mock_session
            mock_db.session.return_value.__aexit__.return_value = None

            # Mock ticket fetch
            mock_ticket_result = MagicMock()
            mock_ticket_result.scalar_one_or_none.return_value = mock_ticket

            # Mock GitHub integration fetch
            mock_gh_result = MagicMock()
            mock_gh_result.scalar_one_or_none.return_value = mock_github_integration

            # Setup execute to return different results for different queries
            def execute_side_effect(query):
                # Check if it's a ticket query or GitHub integration query
                query_str = str(query)
                if "TicketModel" in query_str or "tickets" in query_str:
                    return mock_ticket_result
                elif "GitHubIntegrationModel" in query_str or "integrations" in query_str:
                    return mock_gh_result
                return MagicMock()

            mock_session.execute = AsyncMock(side_effect=execute_side_effect)

            # Mock the autonomous agent
            with patch("jiraflow.agents.autonomous.AutonomousAgent") as mock_agent_class:
                mock_agent = MagicMock()
                mock_agent_class.return_value = mock_agent
                mock_agent.run = AsyncMock(return_value=mock_task_result)

                # Mock GitHub client
                with patch("jiraflow.integrations.github.GitHubClient") as mock_gh_class:
                    mock_gh_client = AsyncMock()
                    mock_gh_class.return_value = mock_gh_client

                    # Mock Anthropic client
                    with patch("anthropic.AsyncAnthropic") as mock_ai_class:
                        mock_ai_client = AsyncMock()
                        mock_ai_class.return_value = mock_ai_client

                        # Mock settings
                        with patch("jiraflow.core.config.settings") as mock_settings:
                            mock_settings.ai.anthropic_api_key.get_secret_value.return_value = (
                                "fake-key"
                            )

                            result = await run_autonomous_agent(
                                ctx={},
                                ticket_id=str(mock_ticket.id),
                                organization_id=str(mock_ticket.organization_id),
                            )

                            mock_agent_class.assert_called_once()
                            call_kwargs = mock_agent_class.call_args[1]
                            assert call_kwargs["task"].ticket_id == "TEST-123"
                            assert call_kwargs["task"].title == mock_ticket.summary
                            assert call_kwargs["github_client"] == mock_gh_client
                            assert call_kwargs["anthropic_client"] is not None

                            mock_agent.run.assert_called_once()

                            assert result["status"] == "success"
                            assert result["ticket_id"] == str(mock_ticket.id)
                            assert result["pr_url"] == mock_task_result.pr_url
                            assert result["files_modified"] == 1

    @pytest.mark.asyncio
    async def test_run_autonomous_agent_ticket_not_found(self):
        """Agent should return error if ticket not found."""
        from jiraflow.worker.tasks import run_autonomous_agent

        with patch("jiraflow.core.database.db") as mock_db:
            mock_session = AsyncMock()
            mock_db.session.return_value.__aenter__.return_value = mock_session
            mock_db.session.return_value.__aexit__.return_value = None

            # Mock ticket not found
            mock_result = MagicMock()
            mock_result.scalar_one_or_none.return_value = None
            mock_session.execute.return_value = mock_result

            result = await run_autonomous_agent(
                ctx={}, ticket_id=str(uuid4()), organization_id=str(uuid4())
            )

            assert result["status"] == "error"
            assert "ticket" in result["reason"].lower() and "found" in result["reason"].lower()

    @pytest.mark.asyncio
    async def test_run_autonomous_agent_no_github_integration(self, mock_ticket):
        """Agent should return error if GitHub integration not configured."""
        from jiraflow.worker.tasks import run_autonomous_agent

        with patch("jiraflow.core.database.db") as mock_db:
            mock_session = AsyncMock()
            mock_db.session.return_value.__aenter__.return_value = mock_session
            mock_db.session.return_value.__aexit__.return_value = None

            # Mock ticket found
            mock_ticket_result = MagicMock()
            mock_ticket_result.scalar_one_or_none.return_value = mock_ticket

            # Mock GitHub integration not found
            mock_gh_result = MagicMock()
            mock_gh_result.scalar_one_or_none.return_value = None

            def execute_side_effect(query):
                query_str = str(query)
                if "TicketModel" in query_str or "tickets" in query_str:
                    return mock_ticket_result
                elif "GitHubIntegrationModel" in query_str or "integrations" in query_str:
                    return mock_gh_result
                return MagicMock()

            mock_session.execute = AsyncMock(side_effect=execute_side_effect)

            result = await run_autonomous_agent(
                ctx={},
                ticket_id=str(mock_ticket.id),
                organization_id=str(mock_ticket.organization_id),
            )

            assert result["status"] == "error"
            assert "github" in result["reason"].lower()

    @pytest.mark.asyncio
    async def test_run_autonomous_agent_handles_agent_failure(
        self, mock_ticket, mock_github_integration
    ):
        """Agent should handle agent execution failures gracefully."""
        from jiraflow.worker.tasks import run_autonomous_agent

        with patch("jiraflow.core.database.db") as mock_db:
            mock_session = AsyncMock()
            mock_db.session.return_value.__aenter__.return_value = mock_session
            mock_db.session.return_value.__aexit__.return_value = None

            mock_ticket_result = MagicMock()
            mock_ticket_result.scalar_one_or_none.return_value = mock_ticket

            mock_gh_result = MagicMock()
            mock_gh_result.scalar_one_or_none.return_value = mock_github_integration

            def execute_side_effect(query):
                query_str = str(query)
                if "TicketModel" in query_str or "tickets" in query_str:
                    return mock_ticket_result
                elif "GitHubIntegrationModel" in query_str or "integrations" in query_str:
                    return mock_gh_result
                return MagicMock()

            mock_session.execute = AsyncMock(side_effect=execute_side_effect)

            # Mock agent failure
            with patch("jiraflow.agents.autonomous.AutonomousAgent") as mock_agent_class:
                mock_agent = MagicMock()
                mock_agent_class.return_value = mock_agent
                mock_agent.run = AsyncMock(
                    return_value=TaskResult(
                        task_id=uuid4(),
                        success=False,
                        summary="Agent failed: API timeout",
                        warnings=["Timeout after 10 steps"],
                    )
                )

                with patch("jiraflow.integrations.github.GitHubClient"):
                    with patch("anthropic.AsyncAnthropic"):
                        with patch("jiraflow.core.config.settings") as mock_settings:
                            mock_settings.ai.anthropic_api_key.get_secret_value.return_value = (
                                "fake-key"
                            )

                            result = await run_autonomous_agent(
                                ctx={},
                                ticket_id=str(mock_ticket.id),
                                organization_id=str(mock_ticket.organization_id),
                            )

                            assert result["status"] == "failed"
                            assert result["ticket_id"] == str(mock_ticket.id)
                            assert "timeout" in result["error"].lower()

    @pytest.mark.asyncio
    async def test_run_autonomous_agent_creates_correct_agent_task(
        self, mock_ticket, mock_github_integration
    ):
        """Agent task should be created with correct parameters from ticket."""
        from jiraflow.worker.tasks import run_autonomous_agent

        with patch("jiraflow.core.database.db") as mock_db:
            mock_session = AsyncMock()
            mock_db.session.return_value.__aenter__.return_value = mock_session
            mock_db.session.return_value.__aexit__.return_value = None

            mock_ticket_result = MagicMock()
            mock_ticket_result.scalar_one_or_none.return_value = mock_ticket

            mock_gh_result = MagicMock()
            mock_gh_result.scalar_one_or_none.return_value = mock_github_integration

            def execute_side_effect(query):
                query_str = str(query)
                if "TicketModel" in query_str or "tickets" in query_str:
                    return mock_ticket_result
                elif "GitHubIntegrationModel" in query_str or "integrations" in query_str:
                    return mock_gh_result
                return MagicMock()

            mock_session.execute = AsyncMock(side_effect=execute_side_effect)

            with patch("jiraflow.agents.autonomous.AutonomousAgent") as mock_agent_class:
                mock_agent = MagicMock()
                mock_agent_class.return_value = mock_agent
                mock_agent.run = AsyncMock(
                    return_value=TaskResult(task_id=uuid4(), success=True, summary="Done")
                )

                with patch("jiraflow.integrations.github.GitHubClient"):
                    with patch("anthropic.AsyncAnthropic"):
                        with patch("jiraflow.core.config.settings") as mock_settings:
                            mock_settings.ai.anthropic_api_key.get_secret_value.return_value = (
                                "fake-key"
                            )

                            await run_autonomous_agent(
                                ctx={},
                                ticket_id=str(mock_ticket.id),
                                organization_id=str(mock_ticket.organization_id),
                            )

                            # Verify AgentTask was created correctly
                            call_kwargs = mock_agent_class.call_args[1]
                            task = call_kwargs["task"]

                            assert task.ticket_id == "TEST-123"
                            assert task.title == mock_ticket.summary
                            assert task.description == mock_ticket.description
                            assert task.task_type == TaskType.FIX_BUG
                            assert task.repository_url == "https://github.com/testorg/testrepo"
                            assert "src/services/UserService.java" in task.target_files

    @pytest.mark.asyncio
    async def test_run_autonomous_agent_updates_jira_with_pr_link(
        self, mock_ticket, mock_github_integration, mock_task_result
    ):
        """Step 7: Agent should update Jira ticket with PR link after success."""

        from jiraflow.worker.tasks import run_autonomous_agent

        # Create mock Jira integration
        mock_jira_integration = MagicMock()
        mock_jira_integration.is_active = True
        mock_jira_integration.cloud_id = "test-cloud-id"
        mock_jira_integration.access_token = "test-access-token"
        mock_jira_integration.refresh_token = "test-refresh-token"
        mock_jira_integration.token_expires_at = datetime.now(UTC)
        mock_jira_integration.scopes = "read:jira-work write:jira-work"

        with patch("jiraflow.core.database.db") as mock_db:
            mock_session = AsyncMock()
            mock_db.session.return_value.__aenter__.return_value = mock_session
            mock_db.session.return_value.__aexit__.return_value = None

            # Track query execution order to return different results
            query_counter = [0]  # Use list for mutability in closure

            def execute_side_effect(query):
                query_counter[0] += 1
                result = MagicMock()
                # First query: TicketModel, Second: GitHubIntegrationModel, Third: JiraIntegrationModel
                if query_counter[0] == 1:
                    result.scalar_one_or_none.return_value = mock_ticket
                elif query_counter[0] == 2:
                    result.scalar_one_or_none.return_value = mock_github_integration
                elif query_counter[0] == 3:
                    result.scalar_one_or_none.return_value = mock_jira_integration
                else:
                    result.scalar_one_or_none.return_value = None
                return result

            mock_session.execute = AsyncMock(side_effect=execute_side_effect)

            with patch("jiraflow.agents.autonomous.AutonomousAgent") as mock_agent_class:
                mock_agent = MagicMock()
                mock_agent_class.return_value = mock_agent
                mock_agent.run = AsyncMock(return_value=mock_task_result)

                with patch("jiraflow.integrations.github.GitHubClient"):
                    with patch("anthropic.AsyncAnthropic"):
                        with patch("jiraflow.core.config.settings") as mock_settings:
                            mock_settings.ai.anthropic_api_key.get_secret_value.return_value = (
                                "fake-key"
                            )

                            # Mock Jira client
                            with patch("jiraflow.integrations.jira.JiraClient") as mock_jira_class:
                                mock_jira_client = AsyncMock()
                                mock_jira_class.return_value = mock_jira_client
                                mock_jira_client.add_comment = AsyncMock()
                                mock_jira_client.close = AsyncMock()

                                result = await run_autonomous_agent(
                                    ctx={},
                                    ticket_id=str(mock_ticket.id),
                                    organization_id=str(mock_ticket.organization_id),
                                )

                                # Verify Jira comment was added
                                mock_jira_client.add_comment.assert_called_once()
                                call_args = mock_jira_client.add_comment.call_args
                                assert call_args[0][0] == "TEST-123"  # jira_key
                                comment_body = call_args[0][1]
                                assert mock_task_result.pr_url in comment_body
                                assert "Pull Request" in comment_body

                                # Verify client was closed
                                mock_jira_client.close.assert_called_once()

                                # Verify result still succeeds
                                assert result["status"] == "success"

    @pytest.mark.asyncio
    async def test_run_autonomous_agent_handles_missing_jira_integration(
        self, mock_ticket, mock_github_integration, mock_task_result
    ):
        """Agent should continue successfully even if Jira integration is not configured."""
        from jiraflow.worker.tasks import run_autonomous_agent

        with patch("jiraflow.core.database.db") as mock_db:
            mock_session = AsyncMock()
            mock_db.session.return_value.__aenter__.return_value = mock_session
            mock_db.session.return_value.__aexit__.return_value = None

            query_counter = [0]

            def execute_side_effect(query):
                query_counter[0] += 1
                result = MagicMock()
                if query_counter[0] == 1:
                    result.scalar_one_or_none.return_value = mock_ticket
                elif query_counter[0] == 2:
                    result.scalar_one_or_none.return_value = mock_github_integration
                elif query_counter[0] == 3:
                    result.scalar_one_or_none.return_value = None
                else:
                    result.scalar_one_or_none.return_value = None
                return result

            mock_session.execute = AsyncMock(side_effect=execute_side_effect)

            with patch("jiraflow.agents.autonomous.AutonomousAgent") as mock_agent_class:
                mock_agent = MagicMock()
                mock_agent_class.return_value = mock_agent
                mock_agent.run = AsyncMock(return_value=mock_task_result)

                with patch("jiraflow.integrations.github.GitHubClient"):
                    with patch("anthropic.AsyncAnthropic"):
                        with patch("jiraflow.core.config.settings") as mock_settings:
                            mock_settings.ai.anthropic_api_key.get_secret_value.return_value = (
                                "fake-key"
                            )

                            result = await run_autonomous_agent(
                                ctx={},
                                ticket_id=str(mock_ticket.id),
                                organization_id=str(mock_ticket.organization_id),
                            )

                            assert result["status"] == "success"
                            assert result["pr_url"] == mock_task_result.pr_url

    @pytest.mark.asyncio
    async def test_run_autonomous_agent_handles_jira_api_failure(
        self, mock_ticket, mock_github_integration, mock_task_result
    ):
        """Agent should continue successfully even if Jira API call fails."""

        from jiraflow.worker.tasks import run_autonomous_agent

        mock_jira_integration = MagicMock()
        mock_jira_integration.is_active = True
        mock_jira_integration.cloud_id = "test-cloud-id"
        mock_jira_integration.access_token = "test-access-token"
        mock_jira_integration.refresh_token = "test-refresh-token"
        mock_jira_integration.token_expires_at = datetime.now(UTC)
        mock_jira_integration.scopes = "read:jira-work write:jira-work"

        with patch("jiraflow.core.database.db") as mock_db:
            mock_session = AsyncMock()
            mock_db.session.return_value.__aenter__.return_value = mock_session
            mock_db.session.return_value.__aexit__.return_value = None

            query_counter = [0]

            def execute_side_effect(query):
                query_counter[0] += 1
                result = MagicMock()
                if query_counter[0] == 1:
                    result.scalar_one_or_none.return_value = mock_ticket
                elif query_counter[0] == 2:
                    result.scalar_one_or_none.return_value = mock_github_integration
                elif query_counter[0] == 3:
                    result.scalar_one_or_none.return_value = mock_jira_integration
                else:
                    result.scalar_one_or_none.return_value = None
                return result

            mock_session.execute = AsyncMock(side_effect=execute_side_effect)

            with patch("jiraflow.agents.autonomous.AutonomousAgent") as mock_agent_class:
                mock_agent = MagicMock()
                mock_agent_class.return_value = mock_agent
                mock_agent.run = AsyncMock(return_value=mock_task_result)

                with patch("jiraflow.integrations.github.GitHubClient"):
                    with patch("anthropic.AsyncAnthropic"):
                        with patch("jiraflow.core.config.settings") as mock_settings:
                            mock_settings.ai.anthropic_api_key.get_secret_value.return_value = (
                                "fake-key"
                            )

                            with patch("jiraflow.integrations.jira.JiraClient") as mock_jira_class:
                                mock_jira_client = AsyncMock()
                                mock_jira_class.return_value = mock_jira_client
                                mock_jira_client.add_comment = AsyncMock(
                                    side_effect=Exception("Jira API error")
                                )

                                result = await run_autonomous_agent(
                                    ctx={},
                                    ticket_id=str(mock_ticket.id),
                                    organization_id=str(mock_ticket.organization_id),
                                )

                                assert result["status"] == "success"
                                assert result["pr_url"] == mock_task_result.pr_url
