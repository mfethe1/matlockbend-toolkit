"""
Utilities for Worker Tasks.
"""

import asyncio
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Any, Literal, TypeVar
from uuid import UUID

import structlog

from jiraflow.worker.config import (
    ALLOWED_ACTIONS,
    REPOSITORY_URL_PATTERN,
    TICKET_ID_PATTERN,
    SecurityError,
    TaskConfig,
    UserMessages,
)

logger = structlog.get_logger()
T = TypeVar("T")


class UUIDValidationError(ValueError):
    """Raised when a UUID string is invalid."""

    def __init__(self, field_name: str, value: str, message: str = "Invalid UUID format"):
        self.field_name = field_name
        self.value = value
        self.message = message
        super().__init__(
            f"{field_name}: {message} (got: '{value[:20]}...' if len(value) > 20 else '{value}')"
        )


def validate_uuid(value: str, field_name: str = "id") -> UUID:
    """
    Validate and parse a UUID string.

    Args:
        value: The string to validate as a UUID
        field_name: Name of the field for error messages

    Returns:
        Parsed UUID object

    Raises:
        UUIDValidationError: If the value is not a valid UUID
    """
    if not value:
        raise UUIDValidationError(field_name, value or "", "cannot be empty")

    # Check for reasonable length (UUID is 36 chars with hyphens, 32 without)
    if len(value) > 50:
        raise UUIDValidationError(field_name, value, "exceeds maximum length")

    try:
        return UUID(value)
    except (ValueError, AttributeError) as e:
        raise UUIDValidationError(field_name, value, f"Invalid UUID format: {e}")


def validate_uuid_optional(value: str | None, field_name: str = "id") -> UUID | None:
    """
    Validate an optional UUID string.

    Args:
        value: The string to validate as a UUID, or None
        field_name: Name of the field for error messages

    Returns:
        Parsed UUID object or None

    Raises:
        UUIDValidationError: If the value is present but not a valid UUID
    """
    if value is None:
        return None
    return validate_uuid(value, field_name)


def _validate_ticket_id(ticket_id: str) -> str:
    """Validate and sanitize ticket ID input."""
    if not ticket_id:
        raise SecurityError("ticket_id", "cannot be empty")

    if len(ticket_id) > 50:
        raise SecurityError("ticket_id", "exceeds maximum length (50 chars)")

    normalized = ticket_id.upper().strip()

    if not TICKET_ID_PATTERN.match(normalized):
        raise SecurityError(
            "ticket_id",
            "must match format PROJECT-123 (letters, numbers, underscore, hyphen)",
        )

    return normalized


def _validate_action(action: str) -> Literal["analyze", "fix", "both"]:
    """Validate action parameter against whitelist."""
    if action not in ALLOWED_ACTIONS:
        raise SecurityError("action", f"must be one of: {', '.join(sorted(ALLOWED_ACTIONS))}")
    return action  # type: ignore


def _validate_repository_url(url: str | None) -> str | None:
    """Validate repository URL to prevent SSRF attacks."""
    if url is None:
        return None

    if len(url) > 500:
        raise SecurityError("repository_url", "exceeds maximum length (500 chars)")

    if "@" in url and "://" in url:
        pre_path = url.split("/")[2] if len(url.split("/")) > 2 else ""
        if "@" in pre_path:
            raise SecurityError("repository_url", "must not contain embedded credentials")

    if not REPOSITORY_URL_PATTERN.match(url):
        raise SecurityError("repository_url", "must be a valid GitHub HTTPS URL")

    return url


def _redact_sensitive_value(value: str | None, visible_chars: int = 4) -> str:
    """Redact sensitive values for safe logging."""
    if value is None:
        return "<not-provided>"
    if len(value) <= visible_chars:
        return "***"
    return f"***{value[-visible_chars:]}"


async def _with_timeout(
    operation: Callable[[], Awaitable[T]],
    operation_name: str,
    timeout: float,
) -> T:
    """Execute an async operation with timeout protection."""
    try:
        return await asyncio.wait_for(operation(), timeout=timeout)
    except TimeoutError:
        logger.warning("operation_timeout", operation=operation_name, timeout_seconds=timeout)
        raise TimeoutError(
            operation_name
        )  # Uses builtin or config? Let's assume built-in for now to match interface


async def _retry_with_backoff(
    operation: Callable[[], Awaitable[T]],
    operation_name: str,
    max_attempts: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 30.0,
    exponential_base: float = 2.0,
    retryable_exceptions: tuple[type[Exception], ...] | None = None,
) -> T:
    """Execute an async operation with exponential backoff retry.

    Args:
        operation: Async callable to execute
        operation_name: Name for logging
        max_attempts: Maximum number of attempts (including initial)
        base_delay: Initial delay between retries in seconds
        max_delay: Maximum delay between retries
        exponential_base: Base for exponential backoff
        retryable_exceptions: Tuple of exception types to retry (default: all exceptions)

    Returns:
        Result from successful operation

    Raises:
        The last exception if all retries fail
    """
    last_exception: Exception | None = None

    for attempt in range(max_attempts):
        try:
            return await operation()
        except Exception as e:
            # If retryable_exceptions specified, only retry those types
            if retryable_exceptions is not None and not isinstance(e, retryable_exceptions):
                raise

            last_exception = e
            if attempt < max_attempts - 1:
                delay = min(base_delay * (exponential_base ** attempt), max_delay)
                logger.warning(
                    "operation_retry",
                    operation=operation_name,
                    attempt=attempt + 1,
                    max_attempts=max_attempts,
                    delay_seconds=delay,
                    error=str(e),
                )
                await asyncio.sleep(delay)
            else:
                logger.error(
                    "operation_failed_all_retries",
                    operation=operation_name,
                    total_attempts=max_attempts,
                    final_error=str(e),
                )

    # This should never happen, but satisfy type checker
    if last_exception:
        raise last_exception
    raise RuntimeError(f"Unexpected state in {operation_name} retry logic")


def _create_fallback_triage_result(
    ticket_id: str, organization_id: Any, reason: str
) -> dict[str, Any]:
    """Create a fallback triage result."""
    return {
        "ticket_id": ticket_id,
        "organization_id": str(organization_id),
        "overall_score": 0,
        "recommendation": "manual",
        "confidence": 0.0,
        "risk_level": "unknown",
        "automation_ready": False,
        "automation_blockers": [f"Fallback mode: {reason}"],
        "is_fallback": True,
        "fallback_reason": reason,
        "next_steps": ["AI analysis unavailable. Manual review required."],
    }


def _convert_jira_issue_to_ticket_input(jira_issue: Any) -> Any:
    """Convert a JiraIssue to TicketInput for triage analysis."""
    # Lazy import to avoid circular dependency
    from jiraflow.triage.engine import TicketInput

    return TicketInput(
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


def _build_error_response(
    *,
    identifier: dict[str, Any],
    error_code: str,
    error_type: str,
    message: str,
    hint: str,
    context: str,
    original_error: str,
    retryable: bool = False,
) -> dict[str, Any]:
    """Build a standardized error response."""
    recovery_actions = UserMessages.get_recovery_actions(error_code)

    response = {
        **identifier,
        "status": "error",
        "status_message": UserMessages.STATUS_DESCRIPTIONS.get("error", "An error occurred."),
        "error": {
            "code": error_code,
            "message": message,
            "details": {"hint": hint, "context": context, "original_error": original_error},
            "help_url": f"{TaskConfig.ERROR_DOCS_BASE_URL}/{error_code.lower()}",
        },
        "recovery_actions": recovery_actions,
        "next_steps": recovery_actions[:2] if recovery_actions else ["Contact support."],
        "error_code": error_code,
        "error_type": error_type,
        "message": message,
        "hint": hint,
        "context": context,
        "retryable": retryable,
        "timestamp": datetime.now(UTC).isoformat(),
    }

    response["retry_guidance"] = {
        "can_retry": retryable,
        "message": "Retry allowed" if retryable else "Manual intervention required",
    }

    return response


def _build_success_response(
    *,
    identifier: dict[str, Any],
    status: str,
    data: dict[str, Any],
) -> dict[str, Any]:
    """Build a user-friendly success response."""
    response = {
        **identifier,
        "status": status,
        "status_message": UserMessages.STATUS_DESCRIPTIONS.get(status, "Operation complete."),
        "data": data,
        "timestamp": datetime.now(UTC).isoformat(),
    }

    # Merge data fields for top-level access if needed, or keep clean
    # The original implementation had specific logic here, simplified for now

    if "next_steps" not in response:
        # Construct a pseudo-result to get next steps
        pseudo_result = {**data, "status": status}
        response["next_steps"] = UserMessages.get_next_steps(pseudo_result)

    return response
