"""
Action Plugin Interface

Allows external agents to register custom automation actions.
"""

from abc import abstractmethod
from datetime import UTC, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from jiraflow.plugins.base import Plugin, PluginType


class ActionStatus(str, Enum):
    """Status of an action execution."""

    SUCCESS = "success"
    FAILURE = "failure"
    SKIPPED = "skipped"
    PENDING = "pending"


class ActionContext(BaseModel):
    """Context provided to action plugins."""

    # Ticket information
    ticket_id: str
    ticket_external_id: str | None = None
    ticket_title: str = ""
    ticket_description: str = ""

    # Organization context
    organization_id: str
    organization_name: str = ""

    # User context
    user_id: str | None = None
    user_email: str | None = None

    # Integration configuration
    integration_config: dict[str, Any] = Field(default_factory=dict)

    # Credentials (provided securely at runtime)
    credentials: dict[str, str] = Field(default_factory=dict)

    # Execution context
    workflow_id: str | None = None
    step_id: str | None = None
    execution_id: str | None = None

    # Custom metadata
    metadata: dict[str, Any] = Field(default_factory=dict)


class ActionResult(BaseModel):
    """Result of an action execution."""

    # Execution status
    success: bool
    status: ActionStatus = ActionStatus.SUCCESS

    # Result message
    message: str = ""

    # Error details (if failed)
    error: str | None = None
    error_code: str | None = None

    # Output data
    output: dict[str, Any] = Field(default_factory=dict)

    # Execution metadata
    started_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = None
    duration_ms: int = 0

    # Follow-up actions
    next_actions: list[str] = Field(default_factory=list)

    def mark_completed(self) -> None:
        """Mark the action as completed and calculate duration."""
        self.completed_at = datetime.now(UTC)
        self.duration_ms = int((self.completed_at - self.started_at).total_seconds() * 1000)


class ActionPlugin(Plugin):
    """
    Base class for custom action plugins.

    Implement this to add new actions that can be used in
    JiraFlow workflows and automation rules.

    Example:
        class JiraCommentAction(ActionPlugin):
            name = "jira-comment"
            version = "1.0.0"
            action_id = "jira.add_comment"
            description = "Add a comment to a JIRA ticket"

            parameters_schema = {
                "type": "object",
                "properties": {
                    "comment": {"type": "string"},
                    "internal": {"type": "boolean", "default": False},
                },
                "required": ["comment"],
            }

            async def execute(
                self,
                context: ActionContext,
                parameters: dict,
            ) -> ActionResult:
                # Add comment via JIRA API
                ...
                return ActionResult(success=True, message="Comment added")
    """

    plugin_type: PluginType = PluginType.ACTION

    # Action identifier (used in workflows)
    action_id: str = "custom.action"

    # JSON Schema for parameters
    parameters_schema: dict[str, Any] = Field(default_factory=dict)

    # Action categories for UI grouping
    categories: list[str] = Field(default_factory=list)

    # Whether action requires user confirmation
    requires_confirmation: bool = False

    # Estimated execution time in seconds
    estimated_duration: float = 5.0

    # Whether action can be retried on failure
    retriable: bool = True
    max_retries: int = 3

    @abstractmethod
    async def execute(
        self,
        context: ActionContext,
        parameters: dict[str, Any],
    ) -> ActionResult:
        """
        Execute the action.

        This is the main method to implement. Perform your action
        logic and return an ActionResult indicating success/failure.

        Args:
            context: Execution context with ticket, org, and user info
            parameters: Action parameters (validated against parameters_schema)

        Returns:
            ActionResult with status, message, and output data
        """
        raise NotImplementedError

    async def validate_parameters(
        self,
        parameters: dict[str, Any],
    ) -> list[str]:
        """
        Validate parameters before execution.

        Override for custom validation logic.
        Default: No validation (returns empty list).

        Args:
            parameters: Parameters to validate

        Returns:
            List of validation error messages (empty if valid)
        """
        return []

    async def can_execute(self, context: ActionContext) -> tuple[bool, str]:
        """
        Check if action can execute in the given context.

        Override to add precondition checks.
        Default: Always can execute.

        Args:
            context: Execution context

        Returns:
            Tuple of (can_execute, reason_if_not)
        """
        return (True, "")

    async def on_retry(
        self,
        context: ActionContext,
        parameters: dict[str, Any],
        attempt: int,
        last_error: str,
    ) -> bool:
        """
        Called before a retry attempt.

        Override to customize retry behavior.
        Return False to abort retries.

        Args:
            context: Execution context
            parameters: Action parameters
            attempt: Current attempt number (1-based)
            last_error: Error from last attempt

        Returns:
            True to continue with retry, False to abort
        """
        return True

    async def process(
        self,
        context: ActionContext,
        parameters: dict[str, Any],
    ) -> ActionResult:
        """
        Process an action with validation and error handling.

        Handles validation, can_execute check, and error wrapping.
        Plugins should override execute(), not this method.

        Args:
            context: Execution context
            parameters: Action parameters

        Returns:
            ActionResult with execution outcome
        """
        if not self.enabled:
            return ActionResult(
                success=False,
                status=ActionStatus.SKIPPED,
                message="Action is disabled",
            )

        # Validate parameters
        errors = await self.validate_parameters(parameters)
        if errors:
            return ActionResult(
                success=False,
                status=ActionStatus.FAILURE,
                message="Parameter validation failed",
                error="; ".join(errors),
                error_code="VALIDATION_ERROR",
            )

        # Check if action can execute
        can_exec, reason = await self.can_execute(context)
        if not can_exec:
            return ActionResult(
                success=False,
                status=ActionStatus.SKIPPED,
                message=reason or "Action cannot execute in this context",
            )

        try:
            result = await self.execute(context, parameters)
            result.mark_completed()

            self.logger.info(
                "action_executed",
                action_id=self.action_id,
                ticket_id=context.ticket_id,
                success=result.success,
                duration_ms=result.duration_ms,
            )

            return result

        except Exception as e:
            self.logger.error(
                "action_error",
                action_id=self.action_id,
                ticket_id=context.ticket_id,
                error=str(e),
                exc_info=True,
            )

            result = ActionResult(
                success=False,
                status=ActionStatus.FAILURE,
                message="Action execution failed",
                error=str(e),
                error_code="EXECUTION_ERROR",
            )
            result.mark_completed()
            return result

    def get_schema(self) -> dict[str, Any]:
        """Get the full action schema for documentation/UI."""
        return {
            "action_id": self.action_id,
            "name": self.name,
            "version": self.version,
            "description": self.description,
            "categories": self.categories,
            "parameters": self.parameters_schema,
            "requires_confirmation": self.requires_confirmation,
            "estimated_duration": self.estimated_duration,
            "retriable": self.retriable,
        }


# Built-in actions


class LogAction(ActionPlugin):
    """
    Simple logging action for debugging workflows.
    """

    name = "log-action"
    version = "1.0.0"
    action_id = "system.log"
    description = "Log a message (for debugging)"
    categories = ["system", "debug"]

    parameters_schema = {
        "type": "object",
        "properties": {
            "message": {"type": "string", "description": "Message to log"},
            "level": {
                "type": "string",
                "enum": ["debug", "info", "warning", "error"],
                "default": "info",
            },
        },
        "required": ["message"],
    }

    async def execute(
        self,
        context: ActionContext,
        parameters: dict[str, Any],
    ) -> ActionResult:
        message = parameters.get("message", "")
        level = parameters.get("level", "info")

        log_method = getattr(self.logger, level, self.logger.info)
        log_method(
            "workflow_log",
            message=message,
            ticket_id=context.ticket_id,
            workflow_id=context.workflow_id,
        )

        return ActionResult(
            success=True,
            message=f"Logged: {message}",
            output={"logged_message": message, "level": level},
        )


class WaitAction(ActionPlugin):
    """
    Wait/delay action for workflows.
    """

    name = "wait-action"
    version = "1.0.0"
    action_id = "system.wait"
    description = "Wait for a specified duration"
    categories = ["system", "flow-control"]

    parameters_schema = {
        "type": "object",
        "properties": {
            "seconds": {
                "type": "number",
                "minimum": 0,
                "maximum": 3600,
                "description": "Seconds to wait",
            },
        },
        "required": ["seconds"],
    }

    async def execute(
        self,
        context: ActionContext,
        parameters: dict[str, Any],
    ) -> ActionResult:
        import asyncio

        seconds = min(parameters.get("seconds", 0), 3600)  # Max 1 hour
        await asyncio.sleep(seconds)

        return ActionResult(
            success=True,
            message=f"Waited {seconds} seconds",
            output={"waited_seconds": seconds},
        )


class HttpRequestAction(ActionPlugin):
    """
    Make HTTP requests from workflows.
    """

    name = "http-request"
    version = "1.0.0"
    action_id = "system.http_request"
    description = "Make an HTTP request"
    categories = ["system", "integration"]

    parameters_schema = {
        "type": "object",
        "properties": {
            "url": {"type": "string", "format": "uri"},
            "method": {
                "type": "string",
                "enum": ["GET", "POST", "PUT", "PATCH", "DELETE"],
                "default": "GET",
            },
            "headers": {"type": "object", "additionalProperties": {"type": "string"}},
            "body": {"type": "object"},
            "timeout": {"type": "number", "default": 30},
        },
        "required": ["url"],
    }

    async def execute(
        self,
        context: ActionContext,
        parameters: dict[str, Any],
    ) -> ActionResult:
        import httpx

        url = parameters["url"]
        method = parameters.get("method", "GET")
        headers = parameters.get("headers", {})
        body = parameters.get("body")
        timeout = parameters.get("timeout", 30)

        try:
            async with httpx.AsyncClient() as client:
                response = await client.request(
                    method=method,
                    url=url,
                    headers=headers,
                    json=body if body else None,
                    timeout=timeout,
                )

            return ActionResult(
                success=response.is_success,
                message=f"{method} {url} returned {response.status_code}",
                output={
                    "status_code": response.status_code,
                    "headers": dict(response.headers),
                    "body": response.text[:10000],  # Limit response size
                },
            )

        except httpx.TimeoutException:
            return ActionResult(
                success=False,
                error="Request timed out",
                error_code="TIMEOUT",
            )
        except httpx.RequestError as e:
            return ActionResult(
                success=False,
                error=str(e),
                error_code="REQUEST_ERROR",
            )


class ConditionalAction(ActionPlugin):
    """
    Conditional branching in workflows.
    """

    name = "conditional-action"
    version = "1.0.0"
    action_id = "system.conditional"
    description = "Execute actions conditionally"
    categories = ["system", "flow-control"]

    parameters_schema = {
        "type": "object",
        "properties": {
            "condition": {
                "type": "object",
                "properties": {
                    "field": {"type": "string"},
                    "operator": {"type": "string"},
                    "value": {},
                },
            },
            "true_actions": {"type": "array", "items": {"type": "string"}},
            "false_actions": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["condition"],
    }

    async def execute(
        self,
        context: ActionContext,
        parameters: dict[str, Any],
    ) -> ActionResult:
        condition = parameters.get("condition", {})
        field = condition.get("field", "")
        operator = condition.get("operator", "eq")
        expected = condition.get("value")

        # Get actual value from context
        actual = context.metadata.get(field) or getattr(context, field, None)

        # Evaluate condition
        result = self._evaluate(actual, operator, expected)

        next_actions = (
            parameters.get("true_actions", []) if result else parameters.get("false_actions", [])
        )

        return ActionResult(
            success=True,
            message=f"Condition evaluated to {result}",
            output={"condition_result": result, "field": field, "actual": actual},
            next_actions=next_actions,
        )

    def _evaluate(self, actual: Any, operator: str, expected: Any) -> bool:
        if operator == "eq":
            return actual == expected
        elif operator == "neq":
            return actual != expected
        elif operator == "gt":
            return actual > expected if actual is not None else False
        elif operator == "gte":
            return actual >= expected if actual is not None else False
        elif operator == "lt":
            return actual < expected if actual is not None else False
        elif operator == "lte":
            return actual <= expected if actual is not None else False
        elif operator == "in":
            return actual in expected if expected else False
        elif operator == "contains":
            return expected in str(actual) if actual else False
        elif operator == "exists":
            return actual is not None
        elif operator == "not_exists":
            return actual is None
        return False
