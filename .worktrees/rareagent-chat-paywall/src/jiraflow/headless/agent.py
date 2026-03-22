# SPDX-License-Identifier: MIT
"""
Headless Agent Implementation

Stateless, embeddable agent that can process tickets and generate
code without requiring the full JiraFlow UI.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import UUID, uuid4


class AgentTaskStatus(str, Enum):
    """Status of an agent task."""

    PENDING = "pending"  # Queued, waiting to start
    RUNNING = "running"  # Currently processing
    PAUSED = "paused"  # Paused, waiting for input
    COMPLETED = "completed"  # Successfully completed
    FAILED = "failed"  # Failed with error
    CANCELLED = "cancelled"  # Cancelled by user
    TIMEOUT = "timeout"  # Exceeded time limit


class AgentCapability(str, Enum):
    """Agent capabilities."""

    CODE_GENERATION = "code_generation"
    CODE_REVIEW = "code_review"
    CODE_REFACTOR = "code_refactor"
    TEST_GENERATION = "test_generation"
    BUG_FIX = "bug_fix"
    DOCUMENTATION = "documentation"
    TICKET_ANALYSIS = "ticket_analysis"
    PR_CREATION = "pr_creation"
    DEPENDENCY_UPDATE = "dependency_update"


@dataclass
class AgentConfig:
    """Configuration for headless agent."""

    # Model configuration
    model: str = "claude-sonnet-4-20250514"
    max_tokens: int = 8192
    temperature: float = 0.0

    # Execution limits
    max_execution_time_seconds: int = 300
    max_iterations: int = 50
    max_file_changes: int = 20

    # Capabilities
    enabled_capabilities: list[AgentCapability] = field(
        default_factory=lambda: list(AgentCapability)
    )

    # Sandbox settings
    use_sandbox: bool = True
    sandbox_image: str = "jiraflow/agent-sandbox:latest"
    sandbox_memory_mb: int = 2048
    sandbox_cpu_limit: float = 1.0

    # Repository access
    clone_depth: int = 1
    checkout_branch: str | None = None
    create_branch: bool = True
    branch_prefix: str = "jiraflow/"

    # Output settings
    create_pr: bool = True
    auto_merge: bool = False
    require_approval: bool = True


@dataclass
class TicketInput:
    """Input ticket for agent processing."""

    id: str
    title: str
    description: str
    issue_type: str  # "bug", "feature", "task", "improvement"
    priority: str  # "critical", "high", "medium", "low"

    # Context
    labels: list[str] = field(default_factory=list)
    components: list[str] = field(default_factory=list)
    acceptance_criteria: list[str] = field(default_factory=list)

    # Related information
    related_tickets: list[str] = field(default_factory=list)
    attachments: list[str] = field(default_factory=list)
    comments: list[dict[str, str]] = field(default_factory=list)

    # Technical hints
    affected_files: list[str] = field(default_factory=list)
    stack_trace: str | None = None
    reproduction_steps: list[str] = field(default_factory=list)

    # Metadata
    reporter: str | None = None
    assignee: str | None = None
    created_at: datetime | None = None
    custom_fields: dict[str, Any] = field(default_factory=dict)


@dataclass
class RepositoryContext:
    """Repository context for agent."""

    # Connection
    provider: str  # "github", "gitlab", "bitbucket"
    owner: str
    repo: str
    default_branch: str = "main"

    # Authentication (one of these)
    access_token: str | None = None
    installation_id: int | None = None  # For GitHub Apps
    ssh_key_path: str | None = None

    # Existing context
    base_branch: str | None = None
    target_branch: str | None = None

    # Rules and guidelines
    coding_guidelines: str | None = None
    test_requirements: str | None = None
    pr_template: str | None = None


@dataclass
class FileChange:
    """A file change made by the agent."""

    path: str
    action: str  # "create", "modify", "delete", "rename"
    old_path: str | None = None  # For renames
    content: str | None = None
    diff: str | None = None
    language: str | None = None
    lines_added: int = 0
    lines_removed: int = 0


@dataclass
class TestResult:
    """Result of running tests."""

    passed: bool
    total_tests: int
    passed_tests: int
    failed_tests: int
    skipped_tests: int
    duration_seconds: float
    output: str
    failures: list[dict[str, str]] = field(default_factory=list)


@dataclass
class AgentTaskResult:
    """Result of an agent task."""

    task_id: UUID
    status: AgentTaskStatus
    started_at: datetime
    completed_at: datetime | None

    # Changes
    file_changes: list[FileChange]
    branch_name: str | None

    # PR info
    pr_url: str | None = None
    pr_number: int | None = None
    pr_title: str | None = None
    pr_body: str | None = None

    # Test results
    test_results: TestResult | None = None

    # Metrics
    total_tokens_used: int = 0
    iterations: int = 0
    execution_time_seconds: float = 0.0

    # Analysis
    ticket_analysis: dict[str, Any] = field(default_factory=dict)
    confidence_score: float = 0.0
    risk_assessment: str | None = None

    # Errors
    error: str | None = None
    error_details: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "task_id": str(self.task_id),
            "status": self.status.value,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "file_changes": [
                {
                    "path": fc.path,
                    "action": fc.action,
                    "lines_added": fc.lines_added,
                    "lines_removed": fc.lines_removed,
                }
                for fc in self.file_changes
            ],
            "branch_name": self.branch_name,
            "pr_url": self.pr_url,
            "pr_number": self.pr_number,
            "test_results": {
                "passed": self.test_results.passed,
                "total": self.test_results.total_tests,
            }
            if self.test_results
            else None,
            "metrics": {
                "tokens_used": self.total_tokens_used,
                "iterations": self.iterations,
                "execution_seconds": self.execution_time_seconds,
            },
            "confidence_score": self.confidence_score,
            "risk_assessment": self.risk_assessment,
            "error": self.error,
        }


@dataclass
class AgentTask:
    """A task for the headless agent."""

    id: UUID
    organization_id: UUID
    created_at: datetime
    created_by: UUID

    # Input
    ticket: TicketInput
    repository: RepositoryContext
    config: AgentConfig

    # State
    status: AgentTaskStatus = AgentTaskStatus.PENDING
    started_at: datetime | None = None
    completed_at: datetime | None = None

    # Progress
    current_step: str = "pending"
    progress_percent: int = 0
    logs: list[dict[str, Any]] = field(default_factory=list)

    # Result
    result: AgentTaskResult | None = None

    # Callbacks
    webhook_url: str | None = None
    callback_token: str | None = None


class HeadlessAgent:
    """
    Headless agent for programmatic ticket processing.

    Features:
    - Stateless execution
    - Configurable capabilities
    - Sandbox isolation
    - Progress streaming
    - Webhook notifications
    """

    def __init__(
        self,
        anthropic_api_key: str,
        default_config: AgentConfig | None = None,
    ) -> None:
        self.anthropic_api_key = anthropic_api_key
        self.default_config = default_config or AgentConfig()

        # Task storage (would be database in production)
        self._tasks: dict[UUID, AgentTask] = {}
        self._running_tasks: set[UUID] = set()

        # Event handlers
        self._event_handlers: dict[str, list[Callable]] = {}

    async def create_task(
        self,
        organization_id: UUID,
        user_id: UUID,
        ticket: TicketInput,
        repository: RepositoryContext,
        config: AgentConfig | None = None,
        webhook_url: str | None = None,
    ) -> AgentTask:
        """Create a new agent task."""
        task = AgentTask(
            id=uuid4(),
            organization_id=organization_id,
            created_at=datetime.now(UTC),
            created_by=user_id,
            ticket=ticket,
            repository=repository,
            config=config or self.default_config,
            webhook_url=webhook_url,
            callback_token=str(uuid4()) if webhook_url else None,
        )

        self._tasks[task.id] = task

        # Emit event
        await self._emit_event("task.created", task)

        return task

    async def start_task(self, task_id: UUID) -> AgentTask:
        """Start processing a task."""
        task = self._tasks.get(task_id)
        if not task:
            raise ValueError(f"Task {task_id} not found")

        if task.status != AgentTaskStatus.PENDING:
            raise ValueError(f"Task {task_id} is not pending (status: {task.status})")

        # Update status
        task.status = AgentTaskStatus.RUNNING
        task.started_at = datetime.now(UTC)
        self._running_tasks.add(task_id)

        # Emit event
        await self._emit_event("task.started", task)

        # Start processing in background
        asyncio.create_task(self._process_task(task))

        return task

    async def cancel_task(self, task_id: UUID) -> AgentTask:
        """Cancel a running task."""
        task = self._tasks.get(task_id)
        if not task:
            raise ValueError(f"Task {task_id} not found")

        if task.status not in (
            AgentTaskStatus.PENDING,
            AgentTaskStatus.RUNNING,
            AgentTaskStatus.PAUSED,
        ):
            raise ValueError(f"Task {task_id} cannot be cancelled (status: {task.status})")

        task.status = AgentTaskStatus.CANCELLED
        task.completed_at = datetime.now(UTC)
        self._running_tasks.discard(task_id)

        # Emit event
        await self._emit_event("task.cancelled", task)

        return task

    def get_task(self, task_id: UUID) -> AgentTask | None:
        """Get task by ID."""
        return self._tasks.get(task_id)

    def list_tasks(
        self,
        organization_id: UUID | None = None,
        status: AgentTaskStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[AgentTask]:
        """List tasks with optional filters."""
        tasks = list(self._tasks.values())

        if organization_id:
            tasks = [t for t in tasks if t.organization_id == organization_id]

        if status:
            tasks = [t for t in tasks if t.status == status]

        # Sort by created_at descending
        tasks.sort(key=lambda t: t.created_at, reverse=True)

        return tasks[offset : offset + limit]

    def on_event(self, event_type: str, handler: Callable) -> None:
        """Register an event handler."""
        if event_type not in self._event_handlers:
            self._event_handlers[event_type] = []
        self._event_handlers[event_type].append(handler)

    # Private methods

    async def _process_task(self, task: AgentTask) -> None:
        """Process a task (main execution logic)."""
        try:
            # Step 1: Analyze ticket
            task.current_step = "analyzing_ticket"
            task.progress_percent = 10
            await self._emit_event("task.progress", task)

            analysis = await self._analyze_ticket(task)
            task.logs.append(
                {
                    "step": "analyze",
                    "timestamp": datetime.now(UTC).isoformat(),
                    "message": f"Analyzed ticket: {analysis.get('summary', 'N/A')}",
                }
            )

            # Step 2: Clone repository
            task.current_step = "cloning_repository"
            task.progress_percent = 20
            await self._emit_event("task.progress", task)

            repo_path = await self._clone_repository(task)
            task.logs.append(
                {
                    "step": "clone",
                    "timestamp": datetime.now(UTC).isoformat(),
                    "message": f"Cloned repository to {repo_path}",
                }
            )

            # Step 3: Generate code changes
            task.current_step = "generating_code"
            task.progress_percent = 40
            await self._emit_event("task.progress", task)

            changes = await self._generate_changes(task, analysis)
            task.logs.append(
                {
                    "step": "generate",
                    "timestamp": datetime.now(UTC).isoformat(),
                    "message": f"Generated {len(changes)} file changes",
                }
            )

            # Step 4: Run tests
            task.current_step = "running_tests"
            task.progress_percent = 60
            await self._emit_event("task.progress", task)

            test_results = await self._run_tests(task, changes)
            task.logs.append(
                {
                    "step": "test",
                    "timestamp": datetime.now(UTC).isoformat(),
                    "message": f"Tests: {test_results.passed_tests}/{test_results.total_tests} passed",
                }
            )

            # Step 5: Create PR
            task.current_step = "creating_pr"
            task.progress_percent = 80
            await self._emit_event("task.progress", task)

            pr_info = await self._create_pull_request(task, changes, analysis)
            task.logs.append(
                {
                    "step": "pr",
                    "timestamp": datetime.now(UTC).isoformat(),
                    "message": f"Created PR: {pr_info.get('url', 'N/A')}",
                }
            )

            # Complete task
            task.status = AgentTaskStatus.COMPLETED
            task.completed_at = datetime.now(UTC)
            task.progress_percent = 100
            task.current_step = "completed"

            task.result = AgentTaskResult(
                task_id=task.id,
                status=AgentTaskStatus.COMPLETED,
                started_at=task.started_at or datetime.now(UTC),
                completed_at=task.completed_at,
                file_changes=changes,
                branch_name=pr_info.get("branch"),
                pr_url=pr_info.get("url"),
                pr_number=pr_info.get("number"),
                pr_title=pr_info.get("title"),
                pr_body=pr_info.get("body"),
                test_results=test_results,
                ticket_analysis=analysis,
                confidence_score=analysis.get("confidence", 0.0),
                risk_assessment=analysis.get("risk_level", "low"),
                execution_time_seconds=(task.completed_at - task.started_at).total_seconds(),
            )

            await self._emit_event("task.completed", task)

        except TimeoutError:
            task.status = AgentTaskStatus.TIMEOUT
            task.completed_at = datetime.now(UTC)
            task.result = AgentTaskResult(
                task_id=task.id,
                status=AgentTaskStatus.TIMEOUT,
                started_at=task.started_at or datetime.now(UTC),
                completed_at=task.completed_at,
                file_changes=[],
                branch_name=None,
                error="Task exceeded maximum execution time",
            )
            await self._emit_event("task.timeout", task)

        except Exception as e:
            task.status = AgentTaskStatus.FAILED
            task.completed_at = datetime.now(UTC)
            task.result = AgentTaskResult(
                task_id=task.id,
                status=AgentTaskStatus.FAILED,
                started_at=task.started_at or datetime.now(UTC),
                completed_at=task.completed_at,
                file_changes=[],
                branch_name=None,
                error=str(e),
                error_details={"type": type(e).__name__},
            )
            await self._emit_event("task.failed", task)

        finally:
            self._running_tasks.discard(task.id)

    async def _analyze_ticket(self, task: AgentTask) -> dict[str, Any]:
        """Analyze the ticket to understand requirements."""
        # Would call Claude API for analysis
        ticket = task.ticket

        # Determine automation confidence based on ticket quality
        confidence = 0.5

        # Check for clear description
        if len(ticket.description) > 100:
            confidence += 0.1

        # Check for acceptance criteria
        if ticket.acceptance_criteria:
            confidence += 0.15

        # Check for affected files hints
        if ticket.affected_files:
            confidence += 0.1

        # Check for reproduction steps (for bugs)
        if ticket.reproduction_steps:
            confidence += 0.1

        # Determine risk level
        risk_level = "low"
        if "security" in ticket.title.lower() or "security" in ticket.description.lower():
            risk_level = "high"
        elif ticket.priority in ("critical", "high"):
            risk_level = "medium"

        return {
            "summary": ticket.title,
            "issue_type": ticket.issue_type,
            "confidence": min(confidence, 0.95),
            "risk_level": risk_level,
            "suggested_approach": "incremental",
            "estimated_complexity": "medium",
            "affected_areas": ticket.components or ["unknown"],
            "test_strategy": "unit + integration",
        }

    async def _clone_repository(self, task: AgentTask) -> str:
        """Clone the repository into sandbox."""
        # Would actually clone the repo
        repo = task.repository
        return f"/sandbox/{repo.owner}/{repo.repo}"

    async def _generate_changes(
        self,
        task: AgentTask,
        analysis: dict[str, Any],
    ) -> list[FileChange]:
        """Generate code changes based on ticket and analysis."""
        # Would call Claude API for code generation
        # Placeholder implementation
        changes: list[FileChange] = []

        # Example change based on ticket type
        if task.ticket.issue_type == "bug":
            changes.append(
                FileChange(
                    path=task.ticket.affected_files[0]
                    if task.ticket.affected_files
                    else "src/fix.py",
                    action="modify",
                    content="# Bug fix implementation",
                    language="python",
                    lines_added=10,
                    lines_removed=5,
                )
            )

        elif task.ticket.issue_type == "feature":
            changes.append(
                FileChange(
                    path="src/new_feature.py",
                    action="create",
                    content="# New feature implementation",
                    language="python",
                    lines_added=50,
                    lines_removed=0,
                )
            )

        # Add test file
        changes.append(
            FileChange(
                path="tests/test_changes.py",
                action="create",
                content="# Test cases",
                language="python",
                lines_added=30,
                lines_removed=0,
            )
        )

        return changes

    async def _run_tests(
        self,
        task: AgentTask,
        changes: list[FileChange],
    ) -> TestResult:
        """Run tests in sandbox."""
        # Would actually run tests
        return TestResult(
            passed=True,
            total_tests=10,
            passed_tests=10,
            failed_tests=0,
            skipped_tests=0,
            duration_seconds=5.5,
            output="All tests passed.",
        )

    async def _create_pull_request(
        self,
        task: AgentTask,
        changes: list[FileChange],
        analysis: dict[str, Any],
    ) -> dict[str, Any]:
        """Create a pull request with the changes."""
        # Would actually create PR via GitHub/GitLab API
        repo = task.repository
        ticket = task.ticket

        branch_name = f"{task.config.branch_prefix}{ticket.id.lower()}"

        pr_title = f"[{ticket.id}] {ticket.title}"
        pr_body = f"""## Summary

This PR addresses [{ticket.id}]({ticket.id}).

{ticket.description[:500]}

## Changes

{"".join(f"- {c.action.title()} `{c.path}` (+{c.lines_added}/-{c.lines_removed})" + chr(10) for c in changes)}

## Testing

- [x] Unit tests added/updated
- [x] All tests passing

---

_Generated by JiraFlow Agent with {analysis.get("confidence", 0) * 100:.0f}% confidence_
"""

        return {
            "url": f"https://github.com/{repo.owner}/{repo.repo}/pull/123",
            "number": 123,
            "branch": branch_name,
            "title": pr_title,
            "body": pr_body,
        }

    async def _emit_event(self, event_type: str, task: AgentTask) -> None:
        """Emit an event to handlers and webhook."""
        # Call local handlers
        handlers = self._event_handlers.get(event_type, [])
        for handler in handlers:
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(event_type, task)
                else:
                    handler(event_type, task)
            except Exception:
                pass  # Don't let handler errors affect task

        # Send webhook if configured
        if task.webhook_url:
            await self._send_webhook(task, event_type)

    async def _send_webhook(self, task: AgentTask, event_type: str) -> None:
        """Send webhook notification."""
        # Would send HTTP POST to webhook_url
        payload = {
            "event": event_type,
            "task_id": str(task.id),
            "status": task.status.value,
            "progress": task.progress_percent,
            "current_step": task.current_step,
            "timestamp": datetime.now(UTC).isoformat(),
        }

        if task.result:
            payload["result"] = task.result.to_dict()

        # HTTP POST to task.webhook_url with payload
        # (implementation would use aiohttp or httpx)
