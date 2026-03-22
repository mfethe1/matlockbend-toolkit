"""
Shared types for worker tasks.

This module provides strongly-typed result models for all worker tasks,
ensuring consistent error handling and response structures across the system.
"""

from datetime import UTC, datetime
from enum import Enum
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field


class TaskStatus(str, Enum):
    """Status of a worker task execution."""

    SUCCESS = "success"
    ERROR = "error"
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    PARTIAL = "partial"  # Some operations succeeded, some failed
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"


class ErrorCode(str, Enum):
    """Standard error codes for task failures."""

    # Input validation errors
    INVALID_INPUT = "INVALID_INPUT"
    INVALID_UUID = "INVALID_UUID"
    MISSING_REQUIRED_FIELD = "MISSING_REQUIRED_FIELD"

    # Resource errors
    NOT_FOUND = "NOT_FOUND"
    ALREADY_EXISTS = "ALREADY_EXISTS"
    RESOURCE_EXHAUSTED = "RESOURCE_EXHAUSTED"

    # Permission errors
    UNAUTHORIZED = "UNAUTHORIZED"
    FORBIDDEN = "FORBIDDEN"

    # External service errors
    EXTERNAL_SERVICE_ERROR = "EXTERNAL_SERVICE_ERROR"
    RATE_LIMITED = "RATE_LIMITED"
    TIMEOUT = "TIMEOUT"

    # Internal errors
    INTERNAL_ERROR = "INTERNAL_ERROR"
    DATABASE_ERROR = "DATABASE_ERROR"
    CONFIGURATION_ERROR = "CONFIGURATION_ERROR"

    # Task-specific errors
    TRIAGE_FAILED = "TRIAGE_FAILED"
    AGENT_EXECUTION_FAILED = "AGENT_EXECUTION_FAILED"
    INTEGRATION_NOT_CONFIGURED = "INTEGRATION_NOT_CONFIGURED"


class TaskError(BaseModel):
    """Structured error information for task failures."""

    code: ErrorCode
    message: str
    details: dict[str, Any] = Field(default_factory=dict)
    retryable: bool = False
    help_url: str | None = None

    @classmethod
    def not_found(cls, resource: str, identifier: str) -> "TaskError":
        """Create a NOT_FOUND error."""
        return cls(
            code=ErrorCode.NOT_FOUND,
            message=f"{resource} not found",
            details={"resource": resource, "identifier": identifier},
            retryable=False,
        )

    @classmethod
    def invalid_uuid(cls, field: str, value: str) -> "TaskError":
        """Create an INVALID_UUID error."""
        return cls(
            code=ErrorCode.INVALID_UUID,
            message=f"Invalid UUID format for {field}",
            details={"field": field, "value": value[:50] if value else ""},
            retryable=False,
        )

    @classmethod
    def timeout(cls, operation: str, timeout_seconds: float) -> "TaskError":
        """Create a TIMEOUT error."""
        return cls(
            code=ErrorCode.TIMEOUT,
            message=f"Operation timed out: {operation}",
            details={"operation": operation, "timeout_seconds": timeout_seconds},
            retryable=True,
        )

    @classmethod
    def external_service(cls, service: str, message: str, retryable: bool = True) -> "TaskError":
        """Create an EXTERNAL_SERVICE_ERROR."""
        return cls(
            code=ErrorCode.EXTERNAL_SERVICE_ERROR,
            message=f"{service}: {message}",
            details={"service": service},
            retryable=retryable,
        )


T = TypeVar("T")


class TaskResultBase(BaseModel, Generic[T]):
    """
    Base class for typed task results.

    Provides a consistent structure for all task responses with:
    - Status tracking
    - Error information
    - Timing metadata
    - Recovery guidance
    """

    status: TaskStatus
    error: TaskError | None = None
    data: T | None = None

    # Metadata
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    duration_ms: int | None = None

    # Recovery guidance
    next_steps: list[str] = Field(default_factory=list)
    retry_guidance: dict[str, Any] = Field(default_factory=dict)

    @property
    def is_success(self) -> bool:
        """Check if the task succeeded."""
        return self.status == TaskStatus.SUCCESS

    @property
    def is_error(self) -> bool:
        """Check if the task failed."""
        return self.status == TaskStatus.ERROR

    @property
    def is_retryable(self) -> bool:
        """Check if the task can be retried."""
        return self.error is not None and self.error.retryable


# Specific result types for common tasks


class TriageData(BaseModel):
    """Data returned from a triage operation."""

    ticket_id: str
    organization_id: str
    overall_score: int = Field(ge=0, le=100)
    recommendation: str
    confidence: float = Field(ge=0.0, le=1.0)
    risk_level: str
    automation_ready: bool
    automation_blockers: list[str] = Field(default_factory=list)
    category: str | None = None
    complexity: str | None = None
    next_steps: list[str] = Field(default_factory=list)

    # Optional detailed analysis
    code_locations: list[dict[str, Any]] = Field(default_factory=list)
    similar_tickets: list[dict[str, Any]] = Field(default_factory=list)


class TriageResult(TaskResultBase[TriageData]):
    """Result of a triage operation."""

    pass


class AgentExecutionData(BaseModel):
    """Data returned from agent execution."""

    task_id: str
    ticket_id: str
    summary: str
    files_modified: list[str] = Field(default_factory=list)
    pr_url: str | None = None
    pr_number: int | None = None
    tests_added: int = 0
    tests_passed: int = 0
    warnings: list[str] = Field(default_factory=list)


class AgentExecutionResult(TaskResultBase[AgentExecutionData]):
    """Result of an agent execution operation."""

    pass


class WebhookProcessingData(BaseModel):
    """Data returned from webhook processing."""

    webhook_type: str
    event_type: str
    source: str
    processed_items: int = 0
    actions_taken: list[str] = Field(default_factory=list)


class WebhookProcessingResult(TaskResultBase[WebhookProcessingData]):
    """Result of a webhook processing operation."""

    pass


# Factory functions for creating results


def success_result(
    data: T,
    duration_ms: int | None = None,
    next_steps: list[str] | None = None,
) -> TaskResultBase[T]:
    """Create a successful task result."""
    return TaskResultBase(
        status=TaskStatus.SUCCESS,
        data=data,
        duration_ms=duration_ms,
        next_steps=next_steps or [],
    )


def error_result(
    error: TaskError,
    duration_ms: int | None = None,
    next_steps: list[str] | None = None,
) -> TaskResultBase[None]:
    """Create an error task result."""
    return TaskResultBase(
        status=TaskStatus.ERROR,
        error=error,
        duration_ms=duration_ms,
        next_steps=next_steps or error_recovery_steps(error),
        retry_guidance={
            "can_retry": error.retryable,
            "message": "Retry allowed" if error.retryable else "Manual intervention required",
        },
    )


def error_recovery_steps(error: TaskError) -> list[str]:
    """Generate recovery steps based on error type."""
    steps = {
        ErrorCode.NOT_FOUND: ["Verify the resource exists", "Check the identifier is correct"],
        ErrorCode.INVALID_UUID: ["Ensure the ID is a valid UUID format"],
        ErrorCode.TIMEOUT: ["Wait a moment and retry", "Check external service status"],
        ErrorCode.RATE_LIMITED: ["Wait for rate limit to reset", "Reduce request frequency"],
        ErrorCode.UNAUTHORIZED: ["Check authentication credentials", "Refresh access tokens"],
        ErrorCode.EXTERNAL_SERVICE_ERROR: [
            "Check external service status",
            "Retry in a few minutes",
        ],
        ErrorCode.INTEGRATION_NOT_CONFIGURED: ["Configure the required integration in settings"],
    }
    return steps.get(error.code, ["Contact support if the issue persists"])


# Legacy compatibility - keep dict type for gradual migration
TaskResult = dict[str, Any]
