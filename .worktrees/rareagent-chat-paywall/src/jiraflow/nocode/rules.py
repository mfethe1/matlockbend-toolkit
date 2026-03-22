# SPDX-License-Identifier: MIT
"""
Visual Rule Builder

Create conditional logic and automation rules without code.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class ConditionOperator(str, Enum):
    """Operators for conditions."""

    # Comparison
    EQUALS = "equals"
    NOT_EQUALS = "not_equals"
    GREATER_THAN = "greater_than"
    GREATER_THAN_OR_EQUALS = "greater_than_or_equals"
    LESS_THAN = "less_than"
    LESS_THAN_OR_EQUALS = "less_than_or_equals"

    # String
    CONTAINS = "contains"
    NOT_CONTAINS = "not_contains"
    STARTS_WITH = "starts_with"
    ENDS_WITH = "ends_with"
    MATCHES_REGEX = "matches_regex"
    IS_EMPTY = "is_empty"
    IS_NOT_EMPTY = "is_not_empty"

    # Collection
    IN = "in"
    NOT_IN = "not_in"
    INCLUDES = "includes"
    EXCLUDES = "excludes"

    # Existence
    EXISTS = "exists"
    NOT_EXISTS = "not_exists"
    IS_NULL = "is_null"
    IS_NOT_NULL = "is_not_null"

    # Boolean
    IS_TRUE = "is_true"
    IS_FALSE = "is_false"

    # Date/Time
    BEFORE = "before"
    AFTER = "after"
    BETWEEN = "between"
    WITHIN_LAST = "within_last"
    OLDER_THAN = "older_than"


class LogicalOperator(str, Enum):
    """Logical operators for combining conditions."""

    AND = "and"
    OR = "or"
    NOT = "not"


@dataclass
class RuleCondition:
    """A single condition in a rule."""

    id: str
    field: str
    operator: ConditionOperator
    value: Any = None

    # For complex values
    secondary_value: Any = None  # For BETWEEN operator

    # For display
    label: str = ""

    def evaluate(self, data: dict[str, Any]) -> bool:
        """Evaluate this condition against data."""
        field_value = self._get_field_value(data, self.field)

        if self.operator == ConditionOperator.EQUALS:
            return field_value == self.value

        elif self.operator == ConditionOperator.NOT_EQUALS:
            return field_value != self.value

        elif self.operator == ConditionOperator.GREATER_THAN:
            return field_value is not None and field_value > self.value

        elif self.operator == ConditionOperator.GREATER_THAN_OR_EQUALS:
            return field_value is not None and field_value >= self.value

        elif self.operator == ConditionOperator.LESS_THAN:
            return field_value is not None and field_value < self.value

        elif self.operator == ConditionOperator.LESS_THAN_OR_EQUALS:
            return field_value is not None and field_value <= self.value

        elif self.operator == ConditionOperator.CONTAINS:
            if isinstance(field_value, str):
                return self.value in field_value
            return False

        elif self.operator == ConditionOperator.NOT_CONTAINS:
            if isinstance(field_value, str):
                return self.value not in field_value
            return True

        elif self.operator == ConditionOperator.STARTS_WITH:
            if isinstance(field_value, str):
                return field_value.startswith(self.value)
            return False

        elif self.operator == ConditionOperator.ENDS_WITH:
            if isinstance(field_value, str):
                return field_value.endswith(self.value)
            return False

        elif self.operator == ConditionOperator.MATCHES_REGEX:
            if isinstance(field_value, str):
                return bool(re.match(self.value, field_value))
            return False

        elif self.operator == ConditionOperator.IS_EMPTY:
            return field_value is None or field_value == "" or field_value == []

        elif self.operator == ConditionOperator.IS_NOT_EMPTY:
            return field_value is not None and field_value != "" and field_value != []

        elif self.operator == ConditionOperator.IN:
            return field_value in self.value

        elif self.operator == ConditionOperator.NOT_IN:
            return field_value not in self.value

        elif self.operator == ConditionOperator.INCLUDES:
            if isinstance(field_value, (list, set)):
                return self.value in field_value
            return False

        elif self.operator == ConditionOperator.EXCLUDES:
            if isinstance(field_value, (list, set)):
                return self.value not in field_value
            return True

        elif self.operator == ConditionOperator.EXISTS:
            return self._field_exists(data, self.field)

        elif self.operator == ConditionOperator.NOT_EXISTS:
            return not self._field_exists(data, self.field)

        elif self.operator == ConditionOperator.IS_NULL:
            return field_value is None

        elif self.operator == ConditionOperator.IS_NOT_NULL:
            return field_value is not None

        elif self.operator == ConditionOperator.IS_TRUE:
            return field_value is True

        elif self.operator == ConditionOperator.IS_FALSE:
            return field_value is False

        elif self.operator == ConditionOperator.BETWEEN:
            return field_value is not None and self.value <= field_value <= self.secondary_value

        return False

    def _get_field_value(self, data: dict[str, Any], field_path: str) -> Any:
        """Get value from nested field path (e.g., 'ticket.status.name')."""
        parts = field_path.split(".")
        current = data

        for part in parts:
            if isinstance(current, dict):
                current = current.get(part)
            elif hasattr(current, part):
                current = getattr(current, part)
            else:
                return None

        return current

    def _field_exists(self, data: dict[str, Any], field_path: str) -> bool:
        """Check if a field exists."""
        parts = field_path.split(".")
        current = data

        for part in parts:
            if isinstance(current, dict):
                if part not in current:
                    return False
                current = current[part]
            elif hasattr(current, part):
                current = getattr(current, part)
            else:
                return False

        return True

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "field": self.field,
            "operator": self.operator.value,
            "value": self.value,
            "secondaryValue": self.secondary_value,
            "label": self.label,
        }


@dataclass
class ConditionGroup:
    """A group of conditions with a logical operator."""

    id: str
    logical_operator: LogicalOperator
    conditions: list[RuleCondition | ConditionGroup] = field(default_factory=list)

    def evaluate(self, data: dict[str, Any]) -> bool:
        """Evaluate all conditions in this group."""
        if not self.conditions:
            return True

        results = [c.evaluate(data) for c in self.conditions]

        if self.logical_operator == LogicalOperator.AND:
            return all(results)
        elif self.logical_operator == LogicalOperator.OR:
            return any(results)
        elif self.logical_operator == LogicalOperator.NOT:
            return not results[0] if results else True

        return False

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "logicalOperator": self.logical_operator.value,
            "conditions": [c.to_dict() for c in self.conditions],
        }


class ActionType(str, Enum):
    """Types of rule actions."""

    SET_FIELD = "set_field"
    ADD_TO_FIELD = "add_to_field"
    REMOVE_FROM_FIELD = "remove_from_field"
    SEND_NOTIFICATION = "send_notification"
    SEND_EMAIL = "send_email"
    CREATE_TICKET = "create_ticket"
    UPDATE_TICKET = "update_ticket"
    ADD_COMMENT = "add_comment"
    ASSIGN_USER = "assign_user"
    CHANGE_STATUS = "change_status"
    ADD_LABEL = "add_label"
    REMOVE_LABEL = "remove_label"
    TRIGGER_WEBHOOK = "trigger_webhook"
    RUN_WORKFLOW = "run_workflow"
    LOG_MESSAGE = "log_message"
    DELAY = "delay"
    STOP = "stop"


@dataclass
class RuleAction:
    """An action to perform when rule conditions are met."""

    id: str
    type: ActionType
    config: dict[str, Any] = field(default_factory=dict)

    # Execution order
    order: int = 0

    # Conditional execution
    condition: RuleCondition | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "type": self.type.value,
            "config": self.config,
            "order": self.order,
            "condition": self.condition.to_dict() if self.condition else None,
        }


@dataclass
class Rule:
    """A complete automation rule."""

    id: str
    name: str
    description: str

    # When
    trigger_type: str
    trigger_config: dict[str, Any]

    # If (conditions)
    conditions: ConditionGroup

    # Then (actions)
    actions: list[RuleAction]

    # Settings
    enabled: bool = True
    priority: int = 0  # Higher = runs first

    # Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    created_by: str = ""
    run_count: int = 0
    last_run: datetime | None = None

    def evaluate(self, data: dict[str, Any]) -> bool:
        """Evaluate if rule conditions are met."""
        return self.conditions.evaluate(data)

    def get_actions_to_run(self, data: dict[str, Any]) -> list[RuleAction]:
        """Get actions that should run (evaluating action conditions)."""
        actions = []
        for action in sorted(self.actions, key=lambda a: a.order):
            if action.condition is None or action.condition.evaluate(data):
                actions.append(action)
        return actions

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "triggerType": self.trigger_type,
            "triggerConfig": self.trigger_config,
            "conditions": self.conditions.to_dict(),
            "actions": [a.to_dict() for a in self.actions],
            "enabled": self.enabled,
            "priority": self.priority,
            "createdAt": self.created_at.isoformat(),
            "updatedAt": self.updated_at.isoformat(),
            "createdBy": self.created_by,
            "runCount": self.run_count,
            "lastRun": self.last_run.isoformat() if self.last_run else None,
        }


class RuleBuilder:
    """
    Fluent builder for creating automation rules.

    Example:
        rule = (
            RuleBuilder()
            .name("Auto-assign high priority bugs")
            .description("Assign critical bugs to senior developers")
            .trigger("ticket_created")
            .when("issue_type", ConditionOperator.EQUALS, "Bug")
            .and_when("priority", ConditionOperator.IN, ["Highest", "High"])
            .then(ActionType.ASSIGN_USER, {"user": "senior-dev"})
            .then(ActionType.ADD_LABEL, {"label": "needs-attention"})
            .build()
        )
    """

    def __init__(self) -> None:
        self._id = str(uuid.uuid4())
        self._name = "New Rule"
        self._description = ""
        self._trigger_type = ""
        self._trigger_config: dict[str, Any] = {}
        self._root_group = ConditionGroup(
            id=str(uuid.uuid4()),
            logical_operator=LogicalOperator.AND,
        )
        self._current_group = self._root_group
        self._actions: list[RuleAction] = []
        self._priority = 0
        self._action_order = 0

    def name(self, name: str) -> RuleBuilder:
        """Set rule name."""
        self._name = name
        return self

    def description(self, description: str) -> RuleBuilder:
        """Set rule description."""
        self._description = description
        return self

    def trigger(
        self,
        trigger_type: str,
        config: dict[str, Any] | None = None,
    ) -> RuleBuilder:
        """Set the trigger for this rule."""
        self._trigger_type = trigger_type
        self._trigger_config = config or {}
        return self

    def when(
        self,
        field: str,
        op: ConditionOperator,
        value: Any = None,
        label: str = "",
    ) -> RuleBuilder:
        """Add a condition (AND with previous)."""
        condition = RuleCondition(
            id=str(uuid.uuid4()),
            field=field,
            operator=op,
            value=value,
            label=label,
        )
        self._current_group.conditions.append(condition)
        return self

    def and_when(
        self,
        field: str,
        op: ConditionOperator,
        value: Any = None,
        label: str = "",
    ) -> RuleBuilder:
        """Add an AND condition."""
        # Ensure current group is AND
        if self._current_group.logical_operator != LogicalOperator.AND:
            new_group = ConditionGroup(
                id=str(uuid.uuid4()),
                logical_operator=LogicalOperator.AND,
            )
            self._root_group.conditions.append(new_group)
            self._current_group = new_group

        return self.when(field, op, value, label)

    def or_when(
        self,
        field: str,
        op: ConditionOperator,
        value: Any = None,
        label: str = "",
    ) -> RuleBuilder:
        """Add an OR condition."""
        # Create OR group if needed
        if self._current_group.logical_operator != LogicalOperator.OR:
            # Wrap existing conditions in OR group
            or_group = ConditionGroup(
                id=str(uuid.uuid4()),
                logical_operator=LogicalOperator.OR,
                conditions=self._root_group.conditions.copy(),
            )
            self._root_group = or_group
            self._current_group = or_group

        return self.when(field, op, value, label)

    def group(self, logical_op: LogicalOperator = LogicalOperator.AND) -> RuleBuilder:
        """Start a new condition group."""
        group = ConditionGroup(
            id=str(uuid.uuid4()),
            logical_operator=logical_op,
        )
        self._current_group.conditions.append(group)
        self._current_group = group
        return self

    def end_group(self) -> RuleBuilder:
        """End current condition group and return to parent."""
        self._current_group = self._root_group
        return self

    def then(
        self,
        action_type: ActionType,
        config: dict[str, Any] | None = None,
        condition: RuleCondition | None = None,
    ) -> RuleBuilder:
        """Add an action."""
        action = RuleAction(
            id=str(uuid.uuid4()),
            type=action_type,
            config=config or {},
            order=self._action_order,
            condition=condition,
        )
        self._actions.append(action)
        self._action_order += 1
        return self

    def set_field(self, field: str, value: Any) -> RuleBuilder:
        """Add set field action."""
        return self.then(ActionType.SET_FIELD, {"field": field, "value": value})

    def notify(self, channel: str, message: str) -> RuleBuilder:
        """Add notification action."""
        return self.then(
            ActionType.SEND_NOTIFICATION,
            {"channel": channel, "message": message},
        )

    def assign(self, user: str) -> RuleBuilder:
        """Add assign user action."""
        return self.then(ActionType.ASSIGN_USER, {"user": user})

    def add_label(self, label: str) -> RuleBuilder:
        """Add label action."""
        return self.then(ActionType.ADD_LABEL, {"label": label})

    def change_status(self, status: str) -> RuleBuilder:
        """Add change status action."""
        return self.then(ActionType.CHANGE_STATUS, {"status": status})

    def comment(self, text: str) -> RuleBuilder:
        """Add comment action."""
        return self.then(ActionType.ADD_COMMENT, {"text": text})

    def priority(self, priority: int) -> RuleBuilder:
        """Set rule priority."""
        self._priority = priority
        return self

    def build(self) -> Rule:
        """Build the rule."""
        return Rule(
            id=self._id,
            name=self._name,
            description=self._description,
            trigger_type=self._trigger_type,
            trigger_config=self._trigger_config,
            conditions=self._root_group,
            actions=self._actions,
            priority=self._priority,
        )


# Available operators for different field types
FIELD_TYPE_OPERATORS: dict[str, list[ConditionOperator]] = {
    "string": [
        ConditionOperator.EQUALS,
        ConditionOperator.NOT_EQUALS,
        ConditionOperator.CONTAINS,
        ConditionOperator.NOT_CONTAINS,
        ConditionOperator.STARTS_WITH,
        ConditionOperator.ENDS_WITH,
        ConditionOperator.MATCHES_REGEX,
        ConditionOperator.IS_EMPTY,
        ConditionOperator.IS_NOT_EMPTY,
        ConditionOperator.IN,
        ConditionOperator.NOT_IN,
    ],
    "number": [
        ConditionOperator.EQUALS,
        ConditionOperator.NOT_EQUALS,
        ConditionOperator.GREATER_THAN,
        ConditionOperator.GREATER_THAN_OR_EQUALS,
        ConditionOperator.LESS_THAN,
        ConditionOperator.LESS_THAN_OR_EQUALS,
        ConditionOperator.BETWEEN,
        ConditionOperator.IN,
        ConditionOperator.NOT_IN,
    ],
    "boolean": [
        ConditionOperator.IS_TRUE,
        ConditionOperator.IS_FALSE,
    ],
    "date": [
        ConditionOperator.EQUALS,
        ConditionOperator.NOT_EQUALS,
        ConditionOperator.BEFORE,
        ConditionOperator.AFTER,
        ConditionOperator.BETWEEN,
        ConditionOperator.WITHIN_LAST,
        ConditionOperator.OLDER_THAN,
    ],
    "array": [
        ConditionOperator.INCLUDES,
        ConditionOperator.EXCLUDES,
        ConditionOperator.IS_EMPTY,
        ConditionOperator.IS_NOT_EMPTY,
    ],
    "any": [
        ConditionOperator.EXISTS,
        ConditionOperator.NOT_EXISTS,
        ConditionOperator.IS_NULL,
        ConditionOperator.IS_NOT_NULL,
    ],
}


def get_operators_for_field_type(field_type: str) -> list[ConditionOperator]:
    """Get available operators for a field type."""
    operators = FIELD_TYPE_OPERATORS.get(field_type, [])
    operators.extend(FIELD_TYPE_OPERATORS["any"])
    return operators
