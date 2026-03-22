"""
Automation workflow engine for custom automation rules.
"""

from jiraflow.automation.engine import WorkflowEngine, workflow_engine
from jiraflow.automation.rules import (
    ActionType,
    ConditionGroup,
    ConditionOperator,
    Rule,
    RuleAction,
    RuleCondition,
    RuleTemplate,
)
from jiraflow.automation.triggers import (
    ScheduleTrigger,
    ThresholdTrigger,
    Trigger,
    TriggerEvent,
    TriggerHistory,
    TriggerType,
)

__all__ = [
    # Engine
    "WorkflowEngine",
    "workflow_engine",
    # Rules
    "ActionType",
    "ConditionGroup",
    "ConditionOperator",
    "Rule",
    "RuleAction",
    "RuleCondition",
    "RuleTemplate",
    # Triggers
    "ScheduleTrigger",
    "ThresholdTrigger",
    "Trigger",
    "TriggerEvent",
    "TriggerHistory",
    "TriggerType",
]
