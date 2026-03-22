"""
Agent task definitions and management.
"""

from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class TaskType(str, Enum):
    """Types of agent tasks."""

    ANALYZE = "analyze"  # Analyze code and provide insights
    FIX_BUG = "fix_bug"  # Fix a bug
    IMPLEMENT_FEATURE = "implement_feature"  # Implement new feature
    REFACTOR = "refactor"  # Refactor existing code
    WRITE_TESTS = "write_tests"  # Write unit/integration tests
    REVIEW_CODE = "review_code"  # Review code changes
    DOCUMENTATION = "documentation"  # Write/update documentation
    SECURITY_SCAN = "security_scan"  # Security analysis


class TaskStatus(str, Enum):
    """Task execution status."""

    PENDING = "pending"  # Waiting to be picked up
    QUEUED = "queued"  # In queue for execution
    ASSIGNED = "assigned"  # Assigned to an agent
    RUNNING = "running"  # Currently executing
    PAUSED = "paused"  # Paused by user
    WAITING_REVIEW = "waiting_review"  # Waiting for human review
    COMPLETED = "completed"  # Successfully completed
    FAILED = "failed"  # Failed with error
    CANCELLED = "cancelled"  # Cancelled by user


class TaskPriority(str, Enum):
    """Task priority levels."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AgentTask(BaseModel):
    """A task to be executed by an AI agent."""

    id: UUID = Field(default_factory=uuid4)
    organization_id: UUID
    ticket_id: str
    task_type: TaskType
    priority: TaskPriority = TaskPriority.MEDIUM
    status: TaskStatus = TaskStatus.PENDING

    # Task details
    title: str
    description: str
    instructions: str = ""  # Detailed agent instructions
    context: dict[str, Any] = Field(default_factory=dict)  # Additional context

    # Repository info
    repository_url: str
    branch: str = "main"
    base_branch: str = "main"
    target_files: list[str] = Field(default_factory=list)

    # Constraints
    max_file_changes: int = 10
    max_lines_changed: int = 500
    require_tests: bool = True
    require_review: bool = True

    # Execution details
    agent_id: str | None = None
    assigned_at: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None

    # Results
    result: dict[str, Any] = Field(default_factory=dict)
    files_modified: list[str] = Field(default_factory=list)
    pr_url: str | None = None
    pr_number: int | None = None
    error: str | None = None

    # Progress tracking
    progress: float = 0.0  # 0-100
    current_step: str = ""
    steps_completed: list[str] = Field(default_factory=list)
    logs: list[dict[str, Any]] = Field(default_factory=list)

    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    created_by: UUID | None = None
    retry_count: int = 0
    max_retries: int = 3

    def add_log(self, level: str, message: str, data: dict | None = None) -> None:
        """Add a log entry."""
        self.logs.append(
            {
                "timestamp": datetime.now(UTC).isoformat(),
                "level": level,
                "message": message,
                "data": data or {},
            }
        )
        self.updated_at = datetime.now(UTC)

    def update_progress(self, progress: float, step: str) -> None:
        """Update task progress."""
        self.progress = min(100, max(0, progress))
        self.current_step = step
        self.updated_at = datetime.now(UTC)

    def complete(self, result: dict[str, Any]) -> None:
        """Mark task as completed."""
        self.status = TaskStatus.COMPLETED
        self.result = result
        self.completed_at = datetime.now(UTC)
        self.progress = 100
        self.current_step = "Completed"

    def fail(self, error: str) -> None:
        """Mark task as failed."""
        self.status = TaskStatus.FAILED
        self.error = error
        self.completed_at = datetime.now(UTC)


class TaskQueue(BaseModel):
    """Queue of tasks for an organization."""

    organization_id: UUID
    pending_tasks: list[AgentTask] = Field(default_factory=list)
    running_tasks: list[AgentTask] = Field(default_factory=list)
    max_concurrent: int = 3

    @property
    def can_accept_task(self) -> bool:
        """Check if queue can accept new tasks."""
        return len(self.running_tasks) < self.max_concurrent


class TaskResult(BaseModel):
    """Result of an agent task execution."""

    task_id: UUID
    success: bool
    summary: str
    files_modified: list[dict[str, Any]] = Field(default_factory=list)
    tests_added: int = 0
    tests_passed: int = 0
    pr_created: bool = False
    pr_url: str | None = None
    metrics: dict[str, Any] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
