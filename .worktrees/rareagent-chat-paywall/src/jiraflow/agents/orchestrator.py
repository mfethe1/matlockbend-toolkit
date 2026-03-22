"""Agent orchestrator for managing and coordinating AI agents.

This module provides the AgentOrchestrator class that manages the execution of
AI coding agents. It handles task queuing, concurrent execution, progress tracking,
and integration with GitHub and Claude APIs.

Architecture:
    AgentTask -> Orchestrator -> Claude API -> GitHub API -> Pull Request

The orchestrator:

- Maintains per-organization task queues with priority ordering
- Limits concurrent tasks per organization (default: 3)
- Persists task state to database for crash recovery
- Emits real-time events via WebSocket for progress tracking
- Handles retries on transient failures

Execution Flow:
    1. Task submitted to queue (submit_task)
    2. Task picked up when slot available (_process_queue)
    3. GitHub client initialized with installation credentials
    4. Code context fetched from target files (parallel for performance)
    5. Claude analyzes code and generates changes
    6. Changes committed to feature branch
    7. Pull request created for review

Usage::

    from jiraflow.agents.orchestrator import orchestrator

    # Submit a task
    task = await orchestrator.submit_task(agent_task)
    print(f"Task queued: {task.id}, status: {task.status}")

    # Task executes automatically when queue processes
    # Progress events emitted via WebSocket

Configuration:
    ANTHROPIC_API_KEY: Required for Claude API access
    GitHub App installation ID in task context for repo access

See Also:
    jiraflow.agents.dispatcher: Creates tasks from triage results
    jiraflow.agents.task: Task and result models
    jiraflow.integrations.github: GitHub API client
    jiraflow.realtime.websocket: WebSocket event broadcasting

"""

from __future__ import annotations

import asyncio
import re
from collections.abc import Callable
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID

if TYPE_CHECKING:
    from jiraflow.core.models import AgentTaskModel

import anthropic
import structlog

from jiraflow.agents.autonomous import AutonomousAgent
from jiraflow.agents.task import (
    AgentTask,
    TaskPriority,
    TaskResult,
    TaskStatus,
    TaskType,
)
from jiraflow.core.config import settings
from jiraflow.integrations.github import GitHubClient
from jiraflow.realtime.events import AgentEvent, EventType
from jiraflow.realtime.websocket import websocket_manager

logger = structlog.get_logger()


AGENT_SYSTEM_PROMPT = """You are an expert software engineer AI agent.
Your task is to analyze code, understand issues, and implement fixes or features.

When given a task, you will:
1. Analyze the existing code to understand the context
2. Plan the necessary changes
3. Implement the changes with clean, production-ready code
4. Ensure your changes follow the existing code style and patterns

IMPORTANT GUIDELINES:
- Write clean, readable, well-documented code
- Follow existing patterns and conventions in the codebase
- Make minimal changes to solve the problem
- Do not introduce unnecessary complexity
- Consider edge cases and error handling
- Security is paramount - never introduce vulnerabilities

When you respond with code changes, use this format for EACH file you modify:
```file:path/to/file.ext
<complete file content here>
```

Include the COMPLETE file content, not just the changes.
If creating a new file, use the same format.
If no code changes are needed, explain why."""


# Scalability constants - tune these based on system capacity
class ScalabilityConfig:
    """Scalability configuration for the orchestrator.

    These limits prevent unbounded resource consumption and ensure
    the system remains responsive under load.
    """

    # Maximum tasks to load from DB on startup (prevents memory exhaustion)
    MAX_PENDING_TASKS_LOAD = 1000

    # Maximum tasks per organization queue (prevents queue bloat)
    MAX_QUEUE_SIZE_PER_ORG = 100

    # Maximum concurrent tasks per organization
    MAX_CONCURRENT_PER_ORG = 3

    # Batch size for processing tasks from DB
    TASK_BATCH_SIZE = 50

    # Maximum retries before marking task as failed
    MAX_TASK_RETRIES = 3


class AgentOrchestrator:
    """Orchestrates AI coding agents for automated ticket resolution.

    Features:
    - Task queue management with priority
    - Concurrent agent execution
    - Progress tracking and real-time updates
    - Result validation and PR creation
    - Retry handling and error recovery
    - Database persistence for task state
    """

    # Security: Allowed characters for branch names (alphanumeric, dash, underscore, slash)
    _BRANCH_NAME_PATTERN = re.compile(r"^[a-zA-Z0-9/_-]+$")
    # Security: Patterns that indicate path traversal attempts
    _PATH_TRAVERSAL_PATTERNS = (
        "..",
        "//",
        "\\",
        "\x00",  # Null byte injection
    )

    def __init__(self) -> None:
        """Initialize the orchestrator with empty queues and default settings."""
        self._queues: dict[str, list[AgentTask]] = {}  # org_id -> tasks (in-memory cache)
        self._running_tasks: dict[str, AgentTask] = {}  # task_id -> task (in-memory cache)
        # Scalability: Use centralized config for concurrency limits
        self._max_concurrent_per_org: int = ScalabilityConfig.MAX_CONCURRENT_PER_ORG
        self._task_handlers: dict[TaskType, Callable] = {}
        self._lock = asyncio.Lock()
        self._anthropic_client: anthropic.AsyncAnthropic | None = None  # Cached client

    def _sanitize_branch_name(self, ticket_id: str) -> str:
        """Sanitize ticket ID for use in branch names.

        Security: Removes potentially dangerous characters to prevent
        injection attacks via branch names.

        Args:
            ticket_id: The raw ticket ID

        Returns:
            Sanitized string safe for use in git branch names

        """
        # Remove any character that isn't alphanumeric, dash, or underscore
        sanitized = re.sub(r"[^a-zA-Z0-9_-]", "-", ticket_id.lower())
        # Collapse multiple dashes
        sanitized = re.sub(r"-+", "-", sanitized)
        # Remove leading/trailing dashes
        sanitized = sanitized.strip("-")
        return sanitized or "unnamed"

    def _validate_file_path(self, file_path: str) -> bool:
        """Validate a file path for security.

        Security: Checks for path traversal attempts and other malicious patterns.

        Args:
            file_path: The file path to validate

        Returns:
            True if path is safe, False otherwise

        """
        # Check for path traversal patterns
        for pattern in self._PATH_TRAVERSAL_PATTERNS:
            if pattern in file_path:
                return False

        # Must be relative path (no leading slash)
        if file_path.startswith("/"):
            return False

        # Check for absolute Windows paths
        if len(file_path) > 1 and file_path[1] == ":":
            return False

        return True

    async def _persist_task(self, task: AgentTask) -> None:
        """Persist task state to database.

        Creates or updates the AgentTaskModel record with current task state.

        Args:
            task: The agent task to persist

        """
        from jiraflow.core.database import db
        from jiraflow.core.models import AgentTaskModel

        try:
            async with db.session() as session:
                # Check if task exists
                from sqlalchemy import select

                result = await session.execute(
                    select(AgentTaskModel).where(AgentTaskModel.id == task.id)
                )
                existing = result.scalar_one_or_none()

                if existing:
                    # Update existing task
                    existing.status = task.status.value
                    existing.progress = task.progress
                    existing.current_step = task.current_step
                    existing.steps_completed = task.steps_completed
                    existing.logs = task.logs
                    existing.files_modified = task.files_modified
                    existing.pr_url = task.pr_url
                    existing.pr_number = task.pr_number
                    existing.error = task.error
                    existing.result = task.result
                    existing.agent_id = task.agent_id
                    existing.assigned_at = task.assigned_at
                    existing.started_at = task.started_at
                    existing.completed_at = task.completed_at
                    existing.retry_count = task.retry_count
                else:
                    # Create new task record
                    task_model = AgentTaskModel(
                        id=task.id,
                        organization_id=task.organization_id,
                        jira_key=task.ticket_id,
                        task_type=task.task_type.value,
                        priority=task.priority.value,
                        status=task.status.value,
                        title=task.title,
                        description=task.description,
                        instructions=task.instructions,
                        context=task.context,
                        repository_url=task.repository_url,
                        branch=task.branch,
                        base_branch=task.base_branch,
                        target_files=task.target_files,
                        max_file_changes=task.max_file_changes,
                        max_lines_changed=task.max_lines_changed,
                        require_tests=task.require_tests,
                        require_review=task.require_review,
                        progress=task.progress,
                        current_step=task.current_step,
                        steps_completed=task.steps_completed,
                        logs=task.logs,
                        retry_count=task.retry_count,
                        max_retries=task.max_retries,
                        created_by=task.created_by,
                    )
                    session.add(task_model)

                await session.commit()
        except Exception as e:
            logger.warning("task_persistence_failed", task_id=str(task.id), error=str(e))

    async def _load_pending_tasks(self) -> None:
        """Load pending tasks from database on startup.

        Restores queued and running tasks to in-memory state to resume
        processing after a restart.

        Scalability: Uses LIMIT to prevent loading unbounded data.
        Tasks are loaded in priority order (CRITICAL first) up to MAX_PENDING_TASKS_LOAD.
        """
        from jiraflow.core.database import db
        from jiraflow.core.models import AgentTaskModel

        try:
            async with db.session() as session:
                from sqlalchemy import select

                # Scalability: Limit query to prevent loading unbounded data
                # Order by priority to load most important tasks first
                result = await session.execute(
                    select(AgentTaskModel)
                    .where(AgentTaskModel.status.in_(["pending", "queued", "running"]))
                    .order_by(AgentTaskModel.priority.desc(), AgentTaskModel.created_at.asc())
                    .limit(ScalabilityConfig.MAX_PENDING_TASKS_LOAD)
                )
                pending_tasks = result.scalars().all()

                tasks_loaded = 0
                tasks_skipped = 0

                for task_model in pending_tasks:
                    task = self._model_to_task(task_model)
                    org_key = str(task.organization_id)

                    if org_key not in self._queues:
                        self._queues[org_key] = []

                    # Scalability: Enforce per-org queue limit
                    if len(self._queues[org_key]) >= ScalabilityConfig.MAX_QUEUE_SIZE_PER_ORG:
                        tasks_skipped += 1
                        logger.debug(
                            "queue_limit_reached",
                            organization_id=org_key,
                            task_id=str(task.id),
                        )
                        continue

                    if task.status == TaskStatus.RUNNING:
                        # Mark interrupted tasks as pending for retry
                        task.status = TaskStatus.PENDING
                        task.add_log("warning", "Task interrupted by restart, re-queuing")

                    self._queues[org_key].append(task)
                    tasks_loaded += 1

                logger.info(
                    "loaded_pending_tasks",
                    loaded=tasks_loaded,
                    skipped=tasks_skipped,
                    limit=ScalabilityConfig.MAX_PENDING_TASKS_LOAD,
                )
        except Exception as e:
            logger.warning("load_pending_tasks_failed", error=str(e))

    def _model_to_task(self, model: AgentTaskModel) -> AgentTask:
        """Convert database model to AgentTask domain object.

        Args:
            model: The SQLAlchemy AgentTaskModel instance

        Returns:
            AgentTask: The domain object with all task data

        """
        return AgentTask(
            id=model.id,
            organization_id=model.organization_id,
            ticket_id=model.jira_key,
            task_type=TaskType(model.task_type),
            priority=TaskPriority(model.priority),
            status=TaskStatus(model.status),
            title=model.title,
            description=model.description or "",
            instructions=model.instructions or "",
            context=model.context or {},
            repository_url=model.repository_url,
            branch=model.branch,
            base_branch=model.base_branch,
            target_files=model.target_files or [],
            max_file_changes=model.max_file_changes,
            max_lines_changed=model.max_lines_changed,
            require_tests=model.require_tests,
            require_review=model.require_review,
            agent_id=model.agent_id,
            assigned_at=model.assigned_at,
            started_at=model.started_at,
            completed_at=model.completed_at,
            result=model.result or {},
            files_modified=model.files_modified or [],
            pr_url=model.pr_url,
            pr_number=model.pr_number,
            error=model.error,
            progress=model.progress,
            current_step=model.current_step or "",
            steps_completed=model.steps_completed or [],
            logs=model.logs or [],
            retry_count=model.retry_count,
            max_retries=model.max_retries,
            created_by=model.created_by,
        )

    async def submit_task(self, task: AgentTask) -> AgentTask:
        """Submit a task to the orchestrator.

        Args:
            task: Task to submit

        Returns:
            Submitted task with updated status

        Raises:
            RuntimeError: If the organization's queue is at capacity

        """
        async with self._lock:
            org_key = str(task.organization_id)

            if org_key not in self._queues:
                self._queues[org_key] = []

            queue = self._queues[org_key]

            # Scalability: Enforce queue size limit to prevent unbounded growth
            if len(queue) >= ScalabilityConfig.MAX_QUEUE_SIZE_PER_ORG:
                logger.warning(
                    "queue_capacity_exceeded",
                    organization_id=org_key,
                    queue_size=len(queue),
                    limit=ScalabilityConfig.MAX_QUEUE_SIZE_PER_ORG,
                )
                raise RuntimeError(
                    f"Task queue at capacity ({ScalabilityConfig.MAX_QUEUE_SIZE_PER_ORG} tasks). "
                    "Please wait for existing tasks to complete."
                )

            task.status = TaskStatus.QUEUED
            task.add_log("info", "Task queued for execution")

            # Insert by priority
            insert_idx = len(queue)

            for i, existing in enumerate(queue):
                if self._compare_priority(task.priority, existing.priority) > 0:
                    insert_idx = i
                    break

            queue.insert(insert_idx, task)

        # Persist to database
        await self._persist_task(task)

        logger.info(
            "task_submitted",
            task_id=str(task.id),
            task_type=task.task_type.value,
            priority=task.priority.value,
        )

        # Emit event
        await self._emit_task_event(task, EventType.AGENT_ASSIGNED)

        # Try to process queue
        asyncio.create_task(self._process_queue(task.organization_id))

        return task

    def _compare_priority(self, a: TaskPriority, b: TaskPriority) -> int:
        """Compare priorities. Returns >0 if a is higher priority."""
        order = {
            TaskPriority.CRITICAL: 4,
            TaskPriority.HIGH: 3,
            TaskPriority.MEDIUM: 2,
            TaskPriority.LOW: 1,
        }
        return order[a] - order[b]

    async def _process_queue(self, organization_id: UUID) -> None:
        """Process pending tasks for an organization."""
        org_key = str(organization_id)

        async with self._lock:
            if org_key not in self._queues:
                return

            # Count running tasks for this org
            running_count = sum(
                1 for t in self._running_tasks.values() if str(t.organization_id) == org_key
            )

            if running_count >= self._max_concurrent_per_org:
                return

            # Get next task
            queue = self._queues[org_key]
            if not queue:
                return

            task = queue.pop(0)

        # Execute task
        await self._execute_task(task)

    async def _execute_task(self, task: AgentTask) -> None:
        """Execute a single task."""
        task.status = TaskStatus.RUNNING
        task.started_at = datetime.now(UTC)
        task.agent_id = f"agent_{task.id.hex[:8]}"
        task.add_log("info", "Task execution started")

        self._running_tasks[str(task.id)] = task

        # Persist running state
        await self._persist_task(task)

        # Emit started event
        await self._emit_task_event(task, EventType.AGENT_STARTED)

        try:
            # Get handler for task type
            handler = self._task_handlers.get(task.task_type)

            if handler:
                result = await handler(task)
            else:
                result = await self._default_task_handler(task)

            # Process result
            if result.success:
                task.complete(result.model_dump())
                await self._persist_task(task)
                await self._emit_task_event(task, EventType.AGENT_COMPLETED)

                # TRACKING: Funnel Event - PR Created
                if result.pr_created:
                    from jiraflow.analytics.events import FunnelEvent, track_funnel_event
                    from jiraflow.core.database import db

                    try:
                        async with db.session() as session:
                            await track_funnel_event(
                                session,
                                task.organization_id,
                                FunnelEvent.FIRST_PR_CREATED,
                                metadata={
                                    "task_id": str(task.id),
                                    "ticket_id": task.ticket_id,
                                    "pr_url": result.pr_url
                                }
                            )
                    except Exception as e:
                        logger.error("failed_to_track_pr_event", error=str(e))

                logger.info(
                    "task_completed",
                    task_id=str(task.id),
                    pr_url=result.pr_url,
                )
            else:
                task.fail(result.summary if result.summary else "Task execution failed")
                await self._persist_task(task)
                await self._emit_task_event(task, EventType.AGENT_FAILED)

        except Exception as e:
            logger.error(
                "task_execution_error",
                task_id=str(task.id),
                error=str(e),
            )

            task.fail(str(e))
            await self._persist_task(task)
            await self._emit_task_event(task, EventType.AGENT_FAILED)

            # Retry if allowed
            if task.retry_count < task.max_retries:
                task.retry_count += 1
                task.status = TaskStatus.PENDING
                await self.submit_task(task)

        finally:
            # Remove from running
            self._running_tasks.pop(str(task.id), None)

            # Process more tasks
            asyncio.create_task(self._process_queue(task.organization_id))

    async def _default_task_handler(self, task: AgentTask) -> TaskResult:
        """Default handler that chooses the best agent strategy."""

        # Use autonomous agent if requested or for complex tasks
        # For now, rely on context flag to ensure backward compatibility with tests
        use_autonomous = task.context.get("use_autonomous_agent", False)

        if use_autonomous:
            # Initialize Anthropic client if needed
            if self._anthropic_client is None:
                api_key = settings.ai.anthropic_api_key
                if not api_key:
                    raise ValueError("ANTHROPIC_API_KEY not configured")
                self._anthropic_client = anthropic.AsyncAnthropic(
                    api_key=api_key.get_secret_value()
                )

            github_installation_id = task.context.get("github_installation_id")
            github_token = task.context.get("github_token")

            if github_token:
                gh_client = GitHubClient(token=github_token)
            elif github_installation_id:
                gh_client = GitHubClient(installation_id=github_installation_id)
            else:
                # Fallback to simple handler which handles error reporting nicely
                return await self._simple_task_handler(task)

            try:
                agent = AutonomousAgent(task, gh_client, self._anthropic_client)
                return await agent.run()
            finally:
                await gh_client.close()
        else:
            return await self._simple_task_handler(task)

    async def _simple_task_handler(self, task: AgentTask) -> TaskResult:
        """Simple, single-shot implementation of the coding agent using Claude and GitHub.

        This handler:
        1. Fetches code context from GitHub
        2. Uses Claude to analyze and generate changes
        3. Creates a branch and commits changes
        4. Opens a pull request
        """
        files_modified: list[dict[str, Any]] = []
        warnings: list[str] = []

        try:
            # Parse repository URL to get owner and repo
            repo_match = re.match(
                r"https?://github\.com/([^/]+)/([^/]+?)(?:\.git)?$",
                task.repository_url,
            )
            if not repo_match:
                raise ValueError(f"Invalid GitHub repository URL: {task.repository_url}")

            repo_owner = repo_match.group(1)
            repo_name = repo_match.group(2)

            # Step 1: Initialize GitHub client
            task.update_progress(5, "Initializing GitHub connection")
            task.add_log("info", "Connecting to GitHub")
            await self._emit_task_event(task, EventType.AGENT_PROGRESS)

            # Get GitHub installation ID from task context
            github_installation_id = task.context.get("github_installation_id")
            github_token = task.context.get("github_token")

            if github_token:
                gh_client = GitHubClient(token=github_token)
            elif github_installation_id:
                gh_client = GitHubClient(installation_id=github_installation_id)
            else:
                raise ValueError(
                    "No GitHub credentials provided in task context "
                    "(need github_token or github_installation_id)"
                )

            # Step 2: Create a branch for changes
            task.update_progress(10, "Creating feature branch")
            task.add_log("info", f"Creating branch for {task.ticket_id}")
            task.steps_completed.append("Creating feature branch")
            await self._emit_task_event(task, EventType.AGENT_PROGRESS)

            # Security: Sanitize ticket ID for branch name to prevent injection
            branch_name = f"agent/{self._sanitize_branch_name(task.ticket_id)}"

            try:
                # Get base branch SHA
                base_branch = await gh_client.get_branch(repo_owner, repo_name, task.base_branch)
                # Create new branch
                await gh_client.create_branch(
                    repo_owner, repo_name, branch_name, base_branch.commit_sha
                )
                task.add_log("info", f"Created branch: {branch_name}")
            except Exception as e:
                if "Reference already exists" in str(e):
                    task.add_log("warning", f"Branch {branch_name} already exists, using it")
                    warnings.append(f"Branch {branch_name} already existed")
                else:
                    raise

            # Step 3: Fetch code context (parallel for performance)
            task.update_progress(20, "Fetching code context")
            task.add_log("info", "Reading target files from repository")
            task.steps_completed.append("Fetching code context")
            await self._emit_task_event(task, EventType.AGENT_PROGRESS)

            code_context = ""
            file_shas: dict[str, str] = {}

            # Security: Filter out any paths with traversal attempts
            safe_target_files = [
                fp for fp in task.target_files[:10] if self._validate_file_path(fp)
            ]
            rejected_paths = set(task.target_files[:10]) - set(safe_target_files)
            for rejected in rejected_paths:
                task.add_log("warning", f"Rejected unsafe path: {rejected}")
                warnings.append(f"Rejected unsafe file path: {rejected}")

            # Fetch files in parallel for better performance
            async def fetch_file(file_path: str) -> tuple[str, str | None, str | None]:
                """Fetch a single file, return (path, content, sha) or (path, None, error)."""
                try:
                    content, sha = await gh_client.get_file_content(
                        repo_owner, repo_name, file_path, ref=task.base_branch
                    )
                    return (file_path, content, sha)
                except Exception as e:
                    return (file_path, None, str(e))

            file_results = await asyncio.gather(*[fetch_file(fp) for fp in safe_target_files])

            for file_path, content, sha_or_error in file_results:
                if content is not None:
                    code_context += f"\n--- {file_path} ---\n{content}\n"
                    file_shas[file_path] = sha_or_error  # sha in this case
                    task.add_log("info", f"Read file: {file_path}")
                else:
                    task.add_log("warning", f"Could not read {file_path}: {sha_or_error}")
                    warnings.append(f"Could not read {file_path}")

            # Step 4: Use Claude to analyze and generate changes
            task.update_progress(40, "Analyzing code and generating changes")
            task.add_log("info", "Sending task to Claude for analysis")
            task.steps_completed.append("Analyzing code with Claude")
            await self._emit_task_event(task, EventType.AGENT_PROGRESS)

            claude_prompt = self._build_agent_prompt(task, code_context)
            generated_changes = await self._call_claude(claude_prompt)

            # Step 5: Parse generated changes
            task.update_progress(60, "Processing generated changes")
            task.add_log("info", "Parsing Claude's response")
            task.steps_completed.append("Processing generated changes")
            await self._emit_task_event(task, EventType.AGENT_PROGRESS)

            file_changes = self._parse_code_changes(generated_changes)

            if not file_changes:
                task.add_log("warning", "No code changes were generated")
                return TaskResult(
                    task_id=task.id,
                    success=False,
                    summary="Claude did not generate any code changes",
                    warnings=["No code changes were generated by the AI"],
                )

            # Step 6: Commit changes to GitHub
            task.update_progress(75, "Committing changes")
            task.add_log("info", f"Committing {len(file_changes)} file(s)")
            task.steps_completed.append("Committing changes")
            await self._emit_task_event(task, EventType.AGENT_PROGRESS)

            for file_path, new_content in file_changes.items():
                try:
                    existing_sha = file_shas.get(file_path)
                    commit_message = (
                        f"[{task.ticket_id}] Update {file_path}\n\n"
                        f"Task: {task.task_type.value}\n"
                        f"Automated change by JiraFlow Agent"
                    )

                    commit = await gh_client.create_or_update_file(
                        owner=repo_owner,
                        repo=repo_name,
                        path=file_path,
                        content=new_content,
                        message=commit_message,
                        branch=branch_name,
                        sha=existing_sha,
                    )

                    files_modified.append(
                        {
                            "path": file_path,
                            "sha": commit.sha,
                            "action": "updated" if existing_sha else "created",
                        }
                    )
                    task.files_modified.append(file_path)
                    task.add_log("info", f"Committed: {file_path}")

                except Exception as e:
                    task.add_log("error", f"Failed to commit {file_path}: {e}")
                    warnings.append(f"Failed to commit {file_path}: {e}")

            if not files_modified:
                return TaskResult(
                    task_id=task.id,
                    success=False,
                    summary="Failed to commit any changes",
                    warnings=warnings,
                )

            # Step 7: Create pull request
            task.update_progress(90, "Creating pull request")
            task.add_log("info", "Creating pull request")
            task.steps_completed.append("Creating pull request")
            await self._emit_task_event(task, EventType.AGENT_PROGRESS)

            pr_body = self._build_pr_description(task, files_modified, generated_changes)

            pr = await gh_client.create_pull_request(
                owner=repo_owner,
                repo=repo_name,
                title=f"[{task.ticket_id}] {task.title}",
                body=pr_body,
                head=branch_name,
                base=task.base_branch,
                draft=task.require_review,  # Create as draft if review required
            )

            task.pr_url = pr.html_url
            task.pr_number = pr.number
            task.add_log("info", f"Created PR: {pr.html_url}")

            # Step 8: Complete
            task.update_progress(100, "Completed")
            task.steps_completed.append("Pull request created")
            await self._emit_task_event(task, EventType.AGENT_PROGRESS)

            await gh_client.close()

            return TaskResult(
                task_id=task.id,
                success=True,
                summary=f"Successfully completed {task.task_type.value} for {task.ticket_id}",
                files_modified=files_modified,
                pr_created=True,
                pr_url=pr.html_url,
                warnings=warnings,
                metrics={
                    "files_changed": len(files_modified),
                    "branch": branch_name,
                    "pr_number": pr.number,
                },
            )

        except Exception as e:
            logger.error(
                "agent_task_failed",
                task_id=str(task.id),
                error=str(e),
                exc_info=True,
            )
            task.add_log("error", f"Task failed: {e}")
            return TaskResult(
                task_id=task.id,
                success=False,
                summary=f"Task failed: {e}",
                files_modified=files_modified,
                warnings=warnings,
            )

    def _build_agent_prompt(self, task: AgentTask, code_context: str) -> str:
        """Build the prompt for Claude to analyze and generate changes."""
        prompt = f"""## Task
Type: {task.task_type.value}
Ticket: {task.ticket_id}

## Description
{task.description}

## Instructions
{task.instructions}

## Current Code
{code_context if code_context else "No existing code context provided."}

## Your Task
Analyze the code and implement the required changes. Follow the instructions carefully.
Output the complete modified files using the ```file:path/to/file.ext``` format."""

        # Add context from triage
        if task.context.get("suggested_approach"):
            prompt += f"\n\n## Suggested Approach\n{task.context['suggested_approach']}"

        if task.context.get("acceptance_criteria"):
            prompt += "\n\n## Acceptance Criteria"
            for i, criterion in enumerate(task.context["acceptance_criteria"], 1):
                prompt += f"\n{i}. {criterion}"

        return prompt

    async def _call_claude(self, prompt: str) -> str:
        """Call Claude API to generate code changes."""
        # Use cached client for better performance (avoids client recreation overhead)
        if self._anthropic_client is None:
            api_key = settings.ai.anthropic_api_key
            if not api_key:
                raise ValueError("ANTHROPIC_API_KEY not configured")
            self._anthropic_client = anthropic.AsyncAnthropic(api_key=api_key.get_secret_value())

        response = await self._anthropic_client.messages.create(
            model=settings.ai.anthropic_model,
            max_tokens=settings.ai.anthropic_max_tokens,
            system=AGENT_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": prompt}],
        )

        return response.content[0].text

    def _parse_code_changes(self, response: str) -> dict[str, str]:
        """Parse Claude's response to extract file changes.

        Security: Validates all file paths to prevent path traversal attacks
        from AI-generated content.
        """
        changes: dict[str, str] = {}

        # Pattern to match ```file:path/to/file.ext ... ```
        pattern = r"```file:([^\n]+)\n(.*?)```"
        matches = re.findall(pattern, response, re.DOTALL)

        for file_path, content in matches:
            file_path = file_path.strip()
            content = content.strip()
            # Security: Validate file path before accepting
            if file_path and content and self._validate_file_path(file_path):
                changes[file_path] = content
            elif file_path and not self._validate_file_path(file_path):
                logger.warning(
                    "rejected_unsafe_ai_path",
                    file_path=file_path,
                    reason="path_traversal_detected",
                )

        # Fallback: try standard code blocks with filename comments
        if not changes:
            # Try matching ```language\n// filename: path\n content ```
            alt_pattern = r"```\w*\n(?://|#)\s*(?:filename|file):\s*([^\n]+)\n(.*?)```"
            alt_matches = re.findall(alt_pattern, response, re.DOTALL)
            for file_path, content in alt_matches:
                file_path = file_path.strip()
                content = content.strip()
                # Security: Validate file path before accepting
                if file_path and content and self._validate_file_path(file_path):
                    changes[file_path] = content
                elif file_path and not self._validate_file_path(file_path):
                    logger.warning(
                        "rejected_unsafe_ai_path",
                        file_path=file_path,
                        reason="path_traversal_detected",
                    )

        return changes

    def _build_pr_description(
        self,
        task: AgentTask,
        files_modified: list[dict[str, Any]],
        ai_explanation: str,
    ) -> str:
        """Build a descriptive PR body."""
        files_list = "\n".join(f"- `{f['path']}` ({f['action']})" for f in files_modified)

        # Extract any explanation from Claude's response (before code blocks)
        explanation = ai_explanation.split("```")[0].strip()
        if len(explanation) > 1000:
            explanation = explanation[:1000] + "..."

        return f"""## Summary
{task.description}

## Changes
{files_list}

## AI Analysis
{explanation if explanation else "No additional explanation provided."}

## Ticket
- **ID**: {task.ticket_id}
- **Type**: {task.task_type.value}

---
*This PR was automatically generated by JiraFlow Agent.*
*Please review carefully before merging.*"""

    async def _emit_task_event(self, task: AgentTask, event_type: EventType) -> None:
        """Emit a real-time event for task updates."""
        event = AgentEvent(
            type=event_type,
            organization_id=task.organization_id,
            ticket_id=task.ticket_id,
            agent_id=task.agent_id or "",
            task_type=task.task_type.value,
            progress=task.progress,
            current_action=task.current_step,
            files_modified=task.files_modified,
            data={
                "task_id": str(task.id),
                "status": task.status.value,
            },
        )

        await websocket_manager.emit(
            event,
            f"org:{task.organization_id}",
        )

    async def get_task(self, task_id: UUID) -> AgentTask | None:
        """Get a task by ID."""
        # Check running tasks
        task = self._running_tasks.get(str(task_id))
        if task:
            return task

        # Check queues
        for queue in self._queues.values():
            for task in queue:
                if task.id == task_id:
                    return task

        return None

    async def cancel_task(self, task_id: UUID) -> bool:
        """Cancel a pending or running task."""
        task = await self.get_task(task_id)

        if not task:
            return False

        if task.status == TaskStatus.RUNNING:
            # Would need to interrupt the agent
            pass

        task.status = TaskStatus.CANCELLED
        task.add_log("info", "Task cancelled by user")

        # Remove from queues
        for queue in self._queues.values():
            for i, t in enumerate(queue):
                if t.id == task_id:
                    queue.pop(i)
                    break

        self._running_tasks.pop(str(task_id), None)

        logger.info("task_cancelled", task_id=str(task_id))
        return True

    async def get_queue_status(
        self,
        organization_id: UUID,
    ) -> dict[str, Any]:
        """Get queue status for an organization."""
        org_key = str(organization_id)

        pending = self._queues.get(org_key, [])
        running = [t for t in self._running_tasks.values() if str(t.organization_id) == org_key]

        return {
            "pending_count": len(pending),
            "running_count": len(running),
            "max_concurrent": self._max_concurrent_per_org,
            "pending_tasks": [
                {
                    "id": str(t.id),
                    "ticket_id": t.ticket_id,
                    "type": t.task_type.value,
                    "priority": t.priority.value,
                }
                for t in pending[:10]  # Limit
            ],
            "running_tasks": [
                {
                    "id": str(t.id),
                    "ticket_id": t.ticket_id,
                    "type": t.task_type.value,
                    "progress": t.progress,
                    "current_step": t.current_step,
                }
                for t in running
            ],
        }

    def register_handler(
        self,
        task_type: TaskType,
        handler: Callable[[AgentTask], TaskResult],
    ) -> None:
        """Register a custom task handler."""
        self._task_handlers[task_type] = handler


# Global orchestrator instance
orchestrator = AgentOrchestrator()
