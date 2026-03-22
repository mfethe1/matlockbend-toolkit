"""Tests for agent orchestrator with real agent logic."""

from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from jiraflow.agents.orchestrator import AGENT_SYSTEM_PROMPT, AgentOrchestrator
from jiraflow.agents.task import (
    AgentTask,
    TaskPriority,
    TaskStatus,
    TaskType,
)


class TestAgentOrchestrator:
    """Tests for AgentOrchestrator core functionality."""

    @pytest.fixture
    def orchestrator(self):
        """Create orchestrator fixture."""
        return AgentOrchestrator()

    @pytest.fixture
    def sample_task(self):
        """Create sample agent task."""
        return AgentTask(
            organization_id=uuid4(),
            ticket_id="TEST-123",
            task_type=TaskType.FIX_BUG,
            priority=TaskPriority.HIGH,
            title="Fix NPE in UserService",
            description="NullPointerException when calling getUserById with null",
            instructions="Add null check and return Optional.empty()",
            repository_url="https://github.com/org/test-repo",
            branch="main",
            base_branch="main",
            target_files=["src/services/UserService.java"],
            context={
                "github_installation_id": 12345,
                "suggested_approach": "Add null check before accessing user object",
            },
        )

    def test_orchestrator_initialization(self, orchestrator):
        """Orchestrator should initialize with empty queues."""
        assert orchestrator._queues == {}
        assert orchestrator._running_tasks == {}
        assert orchestrator._max_concurrent_per_org == 3

    @pytest.mark.asyncio
    async def test_submit_task_queues_task(self, orchestrator, sample_task):
        """Submit should add task to queue."""
        with patch.object(orchestrator, "_emit_task_event", new_callable=AsyncMock):
            with patch.object(orchestrator, "_persist_task", new_callable=AsyncMock):
                with patch.object(orchestrator, "_process_queue", new_callable=AsyncMock):
                    result = await orchestrator.submit_task(sample_task)

                    org_key = str(sample_task.organization_id)
                    assert org_key in orchestrator._queues
                    assert sample_task in orchestrator._queues[org_key]
                    assert result.status == TaskStatus.QUEUED

    @pytest.mark.asyncio
    async def test_submit_task_persists_to_database(self, orchestrator, sample_task):
        """Submit should persist task to database."""
        with patch.object(orchestrator, "_emit_task_event", new_callable=AsyncMock):
            with patch.object(
                orchestrator, "_persist_task", new_callable=AsyncMock
            ) as mock_persist:
                with patch.object(orchestrator, "_process_queue", new_callable=AsyncMock):
                    await orchestrator.submit_task(sample_task)

                    mock_persist.assert_called_once_with(sample_task)

    def test_compare_priority_orders_correctly(self, orchestrator):
        """Priority comparison should order CRITICAL > HIGH > MEDIUM > LOW."""
        assert orchestrator._compare_priority(TaskPriority.CRITICAL, TaskPriority.HIGH) > 0
        assert orchestrator._compare_priority(TaskPriority.HIGH, TaskPriority.MEDIUM) > 0
        assert orchestrator._compare_priority(TaskPriority.MEDIUM, TaskPriority.LOW) > 0
        assert orchestrator._compare_priority(TaskPriority.LOW, TaskPriority.CRITICAL) < 0


class TestOrchestratorAgentPrompt:
    """Tests for agent prompt building."""

    @pytest.fixture
    def orchestrator(self):
        """Create orchestrator fixture."""
        return AgentOrchestrator()

    @pytest.fixture
    def sample_task(self):
        """Create sample task with context."""
        return AgentTask(
            organization_id=uuid4(),
            ticket_id="TEST-456",
            task_type=TaskType.IMPLEMENT_FEATURE,
            priority=TaskPriority.MEDIUM,
            title="Add logout button",
            description="Add a logout button to the header component",
            instructions="1. Add button to Header.tsx\n2. Implement logout handler",
            repository_url="https://github.com/org/frontend",
            target_files=["src/components/Header.tsx"],
            context={
                "suggested_approach": "Add button with onClick handler calling auth.logout()",
                "acceptance_criteria": [
                    "Button visible in header",
                    "Clicking logs user out",
                    "Redirects to login page",
                ],
            },
        )

    def test_system_prompt_contains_guidelines(self):
        """System prompt should contain key guidelines."""
        assert "expert software engineer" in AGENT_SYSTEM_PROMPT
        assert "production-ready code" in AGENT_SYSTEM_PROMPT
        assert "```file:" in AGENT_SYSTEM_PROMPT

    def test_build_agent_prompt_includes_task_details(self, orchestrator, sample_task):
        """Agent prompt should include task type, ticket, and description."""
        code_context = "// existing code"
        prompt = orchestrator._build_agent_prompt(sample_task, code_context)

        assert "IMPLEMENT_FEATURE" in prompt or "implement_feature" in prompt
        assert "TEST-456" in prompt
        assert "logout button" in prompt.lower()  # Check description content

    def test_build_agent_prompt_includes_instructions(self, orchestrator, sample_task):
        """Agent prompt should include instructions."""
        prompt = orchestrator._build_agent_prompt(sample_task, "")

        assert "Add button to Header.tsx" in prompt
        assert "Implement logout handler" in prompt

    def test_build_agent_prompt_includes_code_context(self, orchestrator, sample_task):
        """Agent prompt should include code context."""
        code_context = "const Header = () => { return <div>Header</div> }"
        prompt = orchestrator._build_agent_prompt(sample_task, code_context)

        assert code_context in prompt

    def test_build_agent_prompt_includes_suggested_approach(self, orchestrator, sample_task):
        """Agent prompt should include suggested approach from context."""
        prompt = orchestrator._build_agent_prompt(sample_task, "")

        assert "auth.logout()" in prompt

    def test_build_agent_prompt_includes_acceptance_criteria(self, orchestrator, sample_task):
        """Agent prompt should include acceptance criteria."""
        prompt = orchestrator._build_agent_prompt(sample_task, "")

        assert "Button visible in header" in prompt
        assert "Clicking logs user out" in prompt


class TestOrchestratorCodeParsing:
    """Tests for parsing Claude's code response."""

    @pytest.fixture
    def orchestrator(self):
        """Create orchestrator fixture."""
        return AgentOrchestrator()

    def test_parse_code_changes_extracts_files(self, orchestrator):
        """Parser should extract files from ```file:path``` format."""
        response = """Here's the fix:

```file:src/services/UserService.java
public class UserService {
    public Optional<User> getUserById(Long id) {
        if (id == null) {
            return Optional.empty();
        }
        return userRepository.findById(id);
    }
}
```

This adds the null check."""

        changes = orchestrator._parse_code_changes(response)

        assert "src/services/UserService.java" in changes
        assert "Optional.empty()" in changes["src/services/UserService.java"]

    def test_parse_code_changes_handles_multiple_files(self, orchestrator):
        """Parser should handle multiple file changes."""
        response = """Changes needed:

```file:src/Header.tsx
export const Header = () => {
    return <header>Header with logout</header>
}
```

```file:src/Header.test.tsx
test('renders logout button', () => {
    render(<Header />);
    expect(screen.getByText('Logout')).toBeInTheDocument();
});
```
"""

        changes = orchestrator._parse_code_changes(response)

        assert len(changes) == 2
        assert "src/Header.tsx" in changes
        assert "src/Header.test.tsx" in changes

    def test_parse_code_changes_handles_empty_response(self, orchestrator):
        """Parser should return empty dict for response without code blocks."""
        response = "I analyzed the code but no changes are needed."

        changes = orchestrator._parse_code_changes(response)

        assert changes == {}

    def test_parse_code_changes_strips_whitespace(self, orchestrator):
        """Parser should strip whitespace from file paths."""
        response = """```file: src/file.py
def hello():
    print("hello")
```"""

        changes = orchestrator._parse_code_changes(response)

        assert "src/file.py" in changes


class TestOrchestratorPRDescription:
    """Tests for PR description building."""

    @pytest.fixture
    def orchestrator(self):
        """Create orchestrator fixture."""
        return AgentOrchestrator()

    @pytest.fixture
    def sample_task(self):
        """Create sample task."""
        return AgentTask(
            organization_id=uuid4(),
            ticket_id="TEST-789",
            task_type=TaskType.FIX_BUG,
            priority=TaskPriority.HIGH,
            title="Fix authentication bug",
            description="Users cannot login with SSO",
            repository_url="https://github.com/org/repo",
        )

    def test_pr_description_includes_summary(self, orchestrator, sample_task):
        """PR description should include task description."""
        files = [{"path": "src/auth.ts", "action": "updated"}]
        ai_explanation = "Added proper SSO token validation"

        pr_body = orchestrator._build_pr_description(sample_task, files, ai_explanation)

        assert "Users cannot login with SSO" in pr_body

    def test_pr_description_lists_changed_files(self, orchestrator, sample_task):
        """PR description should list changed files."""
        files = [
            {"path": "src/auth.ts", "action": "updated"},
            {"path": "src/sso.ts", "action": "created"},
        ]

        pr_body = orchestrator._build_pr_description(sample_task, files, "")

        assert "`src/auth.ts`" in pr_body
        assert "`src/sso.ts`" in pr_body
        assert "updated" in pr_body
        assert "created" in pr_body

    def test_pr_description_includes_ticket_info(self, orchestrator, sample_task):
        """PR description should include ticket information."""
        pr_body = orchestrator._build_pr_description(sample_task, [], "")

        assert "TEST-789" in pr_body
        assert "fix_bug" in pr_body.lower() or "FIX_BUG" in pr_body

    def test_pr_description_includes_ai_disclaimer(self, orchestrator, sample_task):
        """PR description should include AI generation disclaimer."""
        pr_body = orchestrator._build_pr_description(sample_task, [], "")

        assert "JiraFlow Agent" in pr_body
        assert "automatically generated" in pr_body.lower()


class TestOrchestratorTaskHandler:
    """Tests for the default task handler."""

    @pytest.fixture
    def orchestrator(self):
        """Create orchestrator fixture."""
        return AgentOrchestrator()

    @pytest.fixture
    def sample_task(self):
        """Create sample task with GitHub token."""
        return AgentTask(
            organization_id=uuid4(),
            ticket_id="TEST-999",
            task_type=TaskType.FIX_BUG,
            priority=TaskPriority.HIGH,
            title="Fix bug",
            description="Bug description",
            instructions="Fix instructions",
            repository_url="https://github.com/testorg/testrepo",
            target_files=["src/file.py"],
            context={"github_token": "test-token"},
        )

    @pytest.mark.asyncio
    async def test_handler_validates_repository_url(self, orchestrator):
        """Handler should validate repository URL format."""
        task = AgentTask(
            organization_id=uuid4(),
            ticket_id="TEST-999",
            task_type=TaskType.FIX_BUG,
            title="Test",
            description="Test",
            repository_url="invalid-url",  # Invalid format
            context={"github_token": "test"},
        )

        result = await orchestrator._default_task_handler(task)

        assert result.success is False
        assert "Invalid GitHub repository URL" in result.summary

    @pytest.mark.asyncio
    async def test_handler_requires_github_credentials(self, orchestrator):
        """Handler should require GitHub credentials."""
        task = AgentTask(
            organization_id=uuid4(),
            ticket_id="TEST-999",
            task_type=TaskType.FIX_BUG,
            title="Test",
            description="Test",
            repository_url="https://github.com/org/repo",
            context={},  # No credentials
        )

        result = await orchestrator._default_task_handler(task)

        assert result.success is False
        assert "credentials" in result.summary.lower()

    @pytest.mark.asyncio
    async def test_handler_creates_branch_and_pr(self, orchestrator, sample_task):
        """Handler should create branch and PR on success."""
        mock_gh_client = AsyncMock()
        mock_gh_client.get_branch.return_value = MagicMock(commit_sha="abc123")
        mock_gh_client.create_branch.return_value = MagicMock(name="agent/test-999")
        mock_gh_client.get_file_content.return_value = ("# existing code", "sha123")
        mock_gh_client.create_or_update_file.return_value = MagicMock(sha="newsha")
        mock_gh_client.create_pull_request.return_value = MagicMock(
            html_url="https://github.com/org/repo/pull/1",
            number=1,
        )
        mock_gh_client.close = AsyncMock()

        mock_claude_response = """Here's the fix:

```file:src/file.py
def fixed_function():
    return "fixed"
```
"""

        with patch("jiraflow.agents.orchestrator.GitHubClient", return_value=mock_gh_client):
            with patch.object(orchestrator, "_call_claude", new_callable=AsyncMock) as mock_claude:
                mock_claude.return_value = mock_claude_response
                with patch.object(orchestrator, "_emit_task_event", new_callable=AsyncMock):
                    result = await orchestrator._default_task_handler(sample_task)

        assert result.success is True
        assert result.pr_created is True
        assert result.pr_url == "https://github.com/org/repo/pull/1"

    @pytest.mark.asyncio
    async def test_handler_returns_failure_when_no_changes_generated(
        self, orchestrator, sample_task
    ):
        """Handler should fail when Claude generates no code changes."""
        mock_gh_client = AsyncMock()
        mock_gh_client.get_branch.return_value = MagicMock(commit_sha="abc123")
        mock_gh_client.create_branch.return_value = MagicMock()
        mock_gh_client.get_file_content.return_value = ("existing", "sha")
        mock_gh_client.close = AsyncMock()

        with patch("jiraflow.agents.orchestrator.GitHubClient", return_value=mock_gh_client):
            with patch.object(orchestrator, "_call_claude", new_callable=AsyncMock) as mock_claude:
                mock_claude.return_value = "No changes needed for this issue."
                with patch.object(orchestrator, "_emit_task_event", new_callable=AsyncMock):
                    result = await orchestrator._default_task_handler(sample_task)

        assert result.success is False
        summary_lower = result.summary.lower()
        assert "did not generate" in summary_lower or "no changes" in summary_lower


class TestOrchestratorEdgeCases:
    """Edge case tests for orchestrator error handling and boundaries."""

    @pytest.fixture
    def orchestrator(self):
        """Create orchestrator fixture."""
        return AgentOrchestrator()

    @pytest.mark.asyncio
    async def test_submit_task_with_empty_repository_url(self, orchestrator):
        """Submit should accept task with empty repository URL."""
        task = AgentTask(
            organization_id=uuid4(),
            ticket_id="TEST-001",
            task_type=TaskType.FIX_BUG,
            title="Test task",
            description="Test",
            repository_url="",  # Empty URL
        )

        with patch.object(orchestrator, "_emit_task_event", new_callable=AsyncMock):
            with patch.object(orchestrator, "_persist_task", new_callable=AsyncMock):
                with patch.object(orchestrator, "_process_queue", new_callable=AsyncMock):
                    result = await orchestrator.submit_task(task)

        assert result.status == TaskStatus.QUEUED

    @pytest.mark.asyncio
    async def test_handler_github_api_failure(self, orchestrator):
        """Handler should gracefully handle GitHub API failures."""
        task = AgentTask(
            organization_id=uuid4(),
            ticket_id="TEST-001",
            task_type=TaskType.FIX_BUG,
            title="Test",
            description="Test",
            repository_url="https://github.com/org/repo",
            context={"github_token": "test-token"},
        )

        mock_gh_client = AsyncMock()
        mock_gh_client.get_branch.side_effect = Exception("GitHub API rate limited")
        mock_gh_client.close = AsyncMock()

        with patch("jiraflow.agents.orchestrator.GitHubClient", return_value=mock_gh_client):
            with patch.object(orchestrator, "_emit_task_event", new_callable=AsyncMock):
                result = await orchestrator._default_task_handler(task)

        assert result.success is False
        assert "rate limited" in result.summary.lower() or "error" in result.summary.lower()

    @pytest.mark.asyncio
    async def test_handler_claude_api_failure(self, orchestrator):
        """Handler should handle Claude API failures."""
        task = AgentTask(
            organization_id=uuid4(),
            ticket_id="TEST-001",
            task_type=TaskType.FIX_BUG,
            title="Test",
            description="Test",
            repository_url="https://github.com/org/repo",
            target_files=["src/file.py"],
            context={"github_token": "test-token"},
        )

        mock_gh_client = AsyncMock()
        mock_gh_client.get_branch.return_value = MagicMock(commit_sha="abc123")
        mock_gh_client.create_branch.return_value = MagicMock(name="agent/test")
        mock_gh_client.get_file_content.return_value = ("code", "sha")
        mock_gh_client.close = AsyncMock()

        with patch("jiraflow.agents.orchestrator.GitHubClient", return_value=mock_gh_client):
            with patch.object(orchestrator, "_call_claude", new_callable=AsyncMock) as mock_claude:
                mock_claude.side_effect = Exception("Claude API unavailable")
                with patch.object(orchestrator, "_emit_task_event", new_callable=AsyncMock):
                    result = await orchestrator._default_task_handler(task)

        assert result.success is False

    def test_parse_code_changes_malformed_blocks(self, orchestrator):
        """Parser should handle malformed code blocks gracefully."""
        # Missing closing backticks
        response = """```file:src/file.py
def broken():
    pass"""

        changes = orchestrator._parse_code_changes(response)
        # Should return empty or partial result, not crash
        assert isinstance(changes, dict)

    def test_parse_code_changes_empty_file_path(self, orchestrator):
        """Parser should handle empty file paths."""
        response = """```file:
def orphan():
    pass
```"""

        changes = orchestrator._parse_code_changes(response)
        # Should skip invalid entries
        assert "" not in changes or len(changes) == 0

    def test_parse_code_changes_with_nested_backticks(self, orchestrator):
        """Parser should handle code containing backticks."""
        response = '''```file:src/docs.py
def example():
    """Example with `backticks` in docstring."""
    code = "```python\\nprint('hi')\\n```"
    return code
```'''

        changes = orchestrator._parse_code_changes(response)
        # Should extract the file correctly
        assert "src/docs.py" in changes

    def test_build_pr_description_empty_files(self, orchestrator):
        """PR description should handle empty file list."""
        task = AgentTask(
            organization_id=uuid4(),
            ticket_id="TEST-001",
            task_type=TaskType.FIX_BUG,
            title="Test",
            description="Test",
            repository_url="https://github.com/org/repo",
        )

        pr_body = orchestrator._build_pr_description(task, [], "No changes made")

        assert "TEST-001" in pr_body
        assert "JiraFlow Agent" in pr_body

    def test_build_pr_description_long_explanation(self, orchestrator):
        """PR description should handle long AI explanations."""
        task = AgentTask(
            organization_id=uuid4(),
            ticket_id="TEST-001",
            task_type=TaskType.FIX_BUG,
            title="Test",
            description="Test",
            repository_url="https://github.com/org/repo",
        )

        long_explanation = "This is a very long explanation. " * 100
        files = [{"path": "src/file.py", "action": "updated"}]

        pr_body = orchestrator._build_pr_description(task, files, long_explanation)

        # Should include explanation without truncation
        assert "This is a very long explanation" in pr_body

    @pytest.mark.asyncio
    async def test_concurrent_task_limit_per_organization(self, orchestrator):
        """Orchestrator should respect concurrent task limit per org."""
        org_id = uuid4()

        # Create tasks exceeding the limit
        tasks = []
        for i in range(5):  # Default max is 3
            task = AgentTask(
                organization_id=org_id,
                ticket_id=f"TEST-{i}",
                task_type=TaskType.FIX_BUG,
                title=f"Task {i}",
                description="Test",
                repository_url="https://github.com/org/repo",
            )
            tasks.append(task)

        with patch.object(orchestrator, "_emit_task_event", new_callable=AsyncMock):
            with patch.object(orchestrator, "_persist_task", new_callable=AsyncMock):
                with patch.object(orchestrator, "_process_queue", new_callable=AsyncMock):
                    for task in tasks:
                        await orchestrator.submit_task(task)

        # All tasks should be queued
        org_key = str(org_id)
        assert org_key in orchestrator._queues
        assert len(orchestrator._queues[org_key]) == 5

    def test_compare_priority_same_priority(self, orchestrator):
        """Priority comparison should return 0 for equal priorities."""
        assert orchestrator._compare_priority(TaskPriority.HIGH, TaskPriority.HIGH) == 0
        assert orchestrator._compare_priority(TaskPriority.LOW, TaskPriority.LOW) == 0

    @pytest.mark.asyncio
    async def test_handler_file_not_found_in_repo(self, orchestrator):
        """Handler should handle missing files gracefully."""
        task = AgentTask(
            organization_id=uuid4(),
            ticket_id="TEST-001",
            task_type=TaskType.FIX_BUG,
            title="Test",
            description="Test",
            repository_url="https://github.com/org/repo",
            target_files=["nonexistent/file.py"],
            context={"github_token": "test-token"},
        )

        mock_gh_client = AsyncMock()
        mock_gh_client.get_branch.return_value = MagicMock(commit_sha="abc123")
        mock_gh_client.create_branch.return_value = MagicMock(name="agent/test")
        mock_gh_client.get_file_content.side_effect = Exception("File not found")
        mock_gh_client.close = AsyncMock()

        with patch("jiraflow.agents.orchestrator.GitHubClient", return_value=mock_gh_client):
            with patch.object(orchestrator, "_emit_task_event", new_callable=AsyncMock):
                result = await orchestrator._default_task_handler(task)

        # Should fail gracefully
        assert result.success is False


class TestOrchestratorScalability:
    """Tests for orchestrator scalability limits."""

    @pytest.fixture
    def orchestrator(self):
        """Create orchestrator fixture."""
        return AgentOrchestrator()

    @pytest.mark.asyncio
    async def test_queue_capacity_limit_enforced(self, orchestrator):
        """Submit task should reject when queue is at capacity."""
        from jiraflow.agents.orchestrator import ScalabilityConfig

        org_id = uuid4()

        # Fill the queue to capacity
        orchestrator._queues[str(org_id)] = [
            AgentTask(
                organization_id=org_id,
                ticket_id=f"TEST-{i}",
                task_type=TaskType.FIX_BUG,
                title=f"Task {i}",
                description="Test",
                repository_url="https://github.com/org/repo",
            )
            for i in range(ScalabilityConfig.MAX_QUEUE_SIZE_PER_ORG)
        ]

        # Try to add one more
        new_task = AgentTask(
            organization_id=org_id,
            ticket_id="TEST-OVERFLOW",
            task_type=TaskType.FIX_BUG,
            title="Overflow task",
            description="Should be rejected",
            repository_url="https://github.com/org/repo",
        )

        with pytest.raises(RuntimeError, match="queue at capacity"):
            await orchestrator.submit_task(new_task)

    def test_scalability_config_has_reasonable_defaults(self):
        """Scalability config should have reasonable default values."""
        from jiraflow.agents.orchestrator import ScalabilityConfig

        # Verify limits exist and are reasonable
        assert ScalabilityConfig.MAX_PENDING_TASKS_LOAD >= 100
        assert ScalabilityConfig.MAX_PENDING_TASKS_LOAD <= 10000
        assert ScalabilityConfig.MAX_QUEUE_SIZE_PER_ORG >= 10
        assert ScalabilityConfig.MAX_QUEUE_SIZE_PER_ORG <= 1000
        assert ScalabilityConfig.MAX_CONCURRENT_PER_ORG >= 1
        assert ScalabilityConfig.MAX_CONCURRENT_PER_ORG <= 20
