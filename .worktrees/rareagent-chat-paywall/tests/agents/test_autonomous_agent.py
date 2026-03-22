from unittest.mock import ANY, AsyncMock, MagicMock
from uuid import uuid4

import pytest

from jiraflow.agents.autonomous import AutonomousAgent
from jiraflow.agents.task import AgentTask, TaskType
from jiraflow.integrations.github import GitHubClient


class TestAutonomousAgent:
    @pytest.fixture
    def mock_github(self):
        gh = AsyncMock(spec=GitHubClient)
        gh.get_file_content.return_value = ("original content", "sha123")
        gh.get_branch.return_value = MagicMock(commit_sha="base_sha")
        gh.create_pull_request.return_value = MagicMock(html_url="http://github.com/pr/1")
        return gh

    @pytest.fixture
    def mock_anthropic(self):
        ai = AsyncMock()
        return ai

    @pytest.fixture
    def task(self):
        return AgentTask(
            organization_id=uuid4(),
            ticket_id="TEST-101",
            task_type=TaskType.FIX_BUG,
            title="Fix bug",
            description="Fix the bug",
            repository_url="https://github.com/org/repo",
            target_files=["src/main.py"],
        )

    @pytest.mark.asyncio
    async def test_run_success_flow(self, mock_github, mock_anthropic, task):
        # Setup LLM responses
        # Response 1: Write file
        response1 = MagicMock()
        response1.content = [
            MagicMock(text="THOUGHT: Fix bug.\nACTION: write_file\nsrc/main.py\nfixed content")
        ]

        # Response 2: Submit
        response2 = MagicMock()
        response2.content = [MagicMock(text="THOUGHT: Done.\nACTION: submit\nFixed the bug.")]

        mock_anthropic.messages.create.side_effect = [response1, response2]

        agent = AutonomousAgent(task, mock_github, mock_anthropic)

        result = await agent.run()

        assert result.success is True
        assert result.pr_created is True

        # Verify GitHub interactions
        # 1. Initial read
        mock_github.get_file_content.assert_any_call("org", "repo", "src/main.py", "main")

        # 2. Branch creation (during submit)
        assert mock_github.create_branch.called

        # 3. File commit
        mock_github.create_or_update_file.assert_called_with(
            "org",
            "repo",
            "src/main.py",
            "fixed content",
            "Update src/main.py",
            ANY,  # branch name is random
        )

        # 4. PR creation
        assert mock_github.create_pull_request.called

    @pytest.mark.asyncio
    async def test_run_timeout(self, mock_github, mock_anthropic, task):
        # Setup LLM to loop forever
        response = MagicMock()
        response.content = [MagicMock(text="THOUGHT: Thinking...\nACTION: read_file\nsrc/main.py")]

        mock_anthropic.messages.create.return_value = response

        agent = AutonomousAgent(task, mock_github, mock_anthropic, max_steps=2)

        result = await agent.run()

        assert result.success is False
        assert "Max steps reached" in result.summary
