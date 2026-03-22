from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from jiraflow.agents.orchestrator import AgentOrchestrator
from jiraflow.agents.task import AgentTask, TaskType


class TestOrchestratorAutonomousIntegration:
    @pytest.fixture
    def orchestrator(self):
        return AgentOrchestrator()

    @pytest.fixture
    def task(self):
        return AgentTask(
            organization_id=uuid4(),
            ticket_id="TEST-AUTO-1",
            task_type=TaskType.FIX_BUG,
            title="Auto Fix",
            description="Fix automatically",
            repository_url="https://github.com/org/repo",
            context={"use_autonomous_agent": True, "github_token": "token"},
        )

    @pytest.mark.asyncio
    async def test_orchestrator_uses_autonomous_agent(self, orchestrator, task):
        # Mock settings to avoid API key error
        with patch("jiraflow.agents.orchestrator.settings") as mock_settings:
            mock_settings.ai.anthropic_api_key.get_secret_value.return_value = "sk-test"

            # Mock AutonomousAgent class
            with patch("jiraflow.agents.orchestrator.AutonomousAgent") as MockAgentClass:
                mock_agent_instance = MockAgentClass.return_value
                mock_agent_instance.run = AsyncMock(return_value=MagicMock(success=True))

                # Mock GitHubClient
                with patch("jiraflow.agents.orchestrator.GitHubClient") as MockGH:
                    mock_gh_instance = MockGH.return_value
                    mock_gh_instance.close = AsyncMock()

                    # Execute
                    result = await orchestrator._default_task_handler(task)

                    # Verify
                    MockAgentClass.assert_called_once()
                    mock_agent_instance.run.assert_awaited_once()
                    assert result.success is True

    @pytest.mark.asyncio
    async def test_orchestrator_falls_back_if_no_creds(self, orchestrator, task):
        # Remove creds
        task.context = {"use_autonomous_agent": True}  # Missing github token

        with patch("jiraflow.agents.orchestrator.settings") as mock_settings:
            mock_settings.ai.anthropic_api_key.get_secret_value.return_value = "sk-test"

            # Mock _simple_task_handler to verify fallback
            with patch.object(
                orchestrator, "_simple_task_handler", new_callable=AsyncMock
            ) as mock_simple:
                mock_simple.return_value = MagicMock(success=True)

                # Execute
                await orchestrator._default_task_handler(task)

                # Verify fallback
                mock_simple.assert_awaited_once_with(task)
