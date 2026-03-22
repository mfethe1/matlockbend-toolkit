"""
Automation rule definitions and evaluation.
"""

from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class ConditionOperator(str, Enum):
    """Operators for rule conditions."""

    EQUALS = "equals"
    NOT_EQUALS = "not_equals"
    CONTAINS = "contains"
    NOT_CONTAINS = "not_contains"
    STARTS_WITH = "starts_with"
    ENDS_WITH = "ends_with"
    GREATER_THAN = "greater_than"
    LESS_THAN = "less_than"
    GREATER_OR_EQUAL = "greater_or_equal"
    LESS_OR_EQUAL = "less_or_equal"
    IN = "in"
    NOT_IN = "not_in"
    IS_EMPTY = "is_empty"
    IS_NOT_EMPTY = "is_not_empty"
    MATCHES_REGEX = "matches_regex"


class ActionType(str, Enum):
    """Types of automated actions."""

    # Ticket actions
    UPDATE_FIELD = "update_field"
    ADD_LABEL = "add_label"
    REMOVE_LABEL = "remove_label"
    TRANSITION = "transition"
    ADD_COMMENT = "add_comment"
    ASSIGN = "assign"
    SET_PRIORITY = "set_priority"

    # Triage actions
    RUN_TRIAGE = "run_triage"
    AUTO_CATEGORIZE = "auto_categorize"
    ESTIMATE_EFFORT = "estimate_effort"

    # Agent actions
    DISPATCH_AGENT = "dispatch_agent"
    CREATE_PR = "create_pr"
    RUN_TESTS = "run_tests"

    # Notification actions
    SEND_NOTIFICATION = "send_notification"
    SEND_SLACK = "send_slack"
    SEND_EMAIL = "send_email"
    CALL_WEBHOOK = "call_webhook"

    # Workflow actions
    TRIGGER_WORKFLOW = "trigger_workflow"
    WAIT = "wait"
    BRANCH = "branch"


class RuleCondition(BaseModel):
    """Single condition in a rule."""

    field: str  # e.g., "issue.priority", "triage.score", "issue.labels"
    operator: ConditionOperator
    value: Any
    case_sensitive: bool = False

    def evaluate(self, context: dict[str, Any]) -> bool:
        """Evaluate this condition against context."""
        # Get field value from context using dot notation
        field_value = self._get_field_value(context, self.field)

        # Apply operator
        return self._apply_operator(field_value, self.value)

    def _get_field_value(self, context: dict[str, Any], field: str) -> Any:
        """Get nested field value using dot notation."""
        parts = field.split(".")
        value = context

        for part in parts:
            if isinstance(value, dict):
                value = value.get(part)
            else:
                return None

        return value

    def _apply_operator(self, field_value: Any, target_value: Any) -> bool:
        """Apply the condition operator."""
        # Handle case sensitivity for strings
        if isinstance(field_value, str) and not self.case_sensitive:
            field_value = field_value.lower()
        if isinstance(target_value, str) and not self.case_sensitive:
            target_value = target_value.lower()

        operators = {
            ConditionOperator.EQUALS: lambda f, t: f == t,
            ConditionOperator.NOT_EQUALS: lambda f, t: f != t,
            ConditionOperator.CONTAINS: lambda f, t: t in str(f) if f else False,
            ConditionOperator.NOT_CONTAINS: lambda f, t: t not in str(f) if f else True,
            ConditionOperator.STARTS_WITH: lambda f, t: str(f).startswith(t) if f else False,
            ConditionOperator.ENDS_WITH: lambda f, t: str(f).endswith(t) if f else False,
            ConditionOperator.GREATER_THAN: lambda f, t: f > t if f is not None else False,
            ConditionOperator.LESS_THAN: lambda f, t: f < t if f is not None else False,
            ConditionOperator.GREATER_OR_EQUAL: lambda f, t: f >= t if f is not None else False,
            ConditionOperator.LESS_OR_EQUAL: lambda f, t: f <= t if f is not None else False,
            ConditionOperator.IN: lambda f, t: f in t if isinstance(t, list) else False,
            ConditionOperator.NOT_IN: lambda f, t: f not in t if isinstance(t, list) else True,
            ConditionOperator.IS_EMPTY: lambda f, t: not f,
            ConditionOperator.IS_NOT_EMPTY: lambda f, t: bool(f),
        }

        operator_func = operators.get(self.operator)
        if operator_func:
            return operator_func(field_value, target_value)

        return False


class RuleAction(BaseModel):
    """Action to execute when rule matches."""

    type: ActionType
    config: dict[str, Any] = Field(default_factory=dict)
    delay_seconds: int = 0  # Delay before execution
    continue_on_error: bool = True


class ConditionGroup(BaseModel):
    """Group of conditions with AND/OR logic."""

    conditions: list[RuleCondition]
    logic: str = "and"  # "and" or "or"

    def evaluate(self, context: dict[str, Any]) -> bool:
        """Evaluate all conditions in this group."""
        results = [c.evaluate(context) for c in self.conditions]

        if self.logic == "and":
            return all(results)
        else:  # or
            return any(results)


class Rule(BaseModel):
    """Complete automation rule definition."""

    id: str
    name: str
    description: str = ""
    organization_id: UUID
    enabled: bool = True
    priority: int = 0  # Higher priority rules run first

    # Conditions (can have multiple groups with AND/OR between them)
    condition_groups: list[ConditionGroup]
    conditions_logic: str = "and"  # Logic between groups

    # Actions to execute
    actions: list[RuleAction]

    # Execution settings
    run_once_per_ticket: bool = False  # Only trigger once per ticket
    cooldown_seconds: int = 0  # Minimum time between executions

    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    last_triggered_at: datetime | None = None
    trigger_count: int = 0

    def evaluate(self, context: dict[str, Any]) -> bool:
        """Evaluate if this rule matches the context."""
        if not self.enabled:
            return False

        results = [g.evaluate(context) for g in self.condition_groups]

        if self.conditions_logic == "and":
            return all(results)
        else:  # or
            return any(results)


class RuleTemplate(BaseModel):
    """Pre-built rule template for common automation scenarios."""

    id: str
    name: str
    description: str
    category: str  # triage, assignment, notification, agent
    condition_groups: list[ConditionGroup]
    actions: list[RuleAction]
    variables: list[dict[str, Any]] = Field(default_factory=list)  # Customizable parts
