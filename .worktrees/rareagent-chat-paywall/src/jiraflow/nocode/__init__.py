# SPDX-License-Identifier: MIT
"""
No-Code Interface Module

Provides visual workflow building and configuration for non-technical users.

Features:
- Visual workflow builder with drag-and-drop
- Form builder for custom inputs
- Template library for common workflows
- Visual condition/rule builder
- Integration connectors
- Preview and simulation
"""

from jiraflow.nocode.connectors import (
    AuthType as ConnectorAuthType,
)
from jiraflow.nocode.connectors import (
    Connector,
    ConnectorAction,
    ConnectorCategory,
    ConnectorConfig,
    ConnectorField,
    ConnectorRegistry,
    ConnectorTrigger,
    connector_registry,
)
from jiraflow.nocode.connectors import (
    FieldType as ConnectorFieldType,
)
from jiraflow.nocode.forms import (
    ConditionalDisplay,
    FieldType,
    Form,
    FormBuilder,
    FormField,
    FormSection,
    FormSubmission,
    SelectOption,
    ValidationOperator,
    ValidationRule,
    create_pr_request_form,
    create_ticket_form,
)
from jiraflow.nocode.rules import (
    ActionType as RuleActionType,
)
from jiraflow.nocode.rules import (
    ConditionGroup,
    ConditionOperator,
    LogicalOperator,
    Rule,
    RuleAction,
    RuleBuilder,
    RuleCondition,
    get_operators_for_field_type,
)
from jiraflow.nocode.simulator import (
    MockConfig,
    SimulationMode,
    SimulationPresets,
    SimulationResult,
    SimulationStep,
    StepStatus,
    WorkflowSimulator,
)
from jiraflow.nocode.templates import (
    TemplateCategory,
    TemplateLibrary,
    TemplateVariable,
    WorkflowTemplate,
    template_library,
)
from jiraflow.nocode.workflow import (
    ActionNode,
    ConditionNode,
    NodeConfig,
    NodeType,
    Position,
    TriggerNode,
    Workflow,
    WorkflowBuilder,
    WorkflowEdge,
    WorkflowNode,
    get_available_nodes,
)

__all__ = [
    # Workflow
    "ActionNode",
    "ConditionNode",
    "get_available_nodes",
    "NodeConfig",
    "NodeType",
    "Position",
    "TriggerNode",
    "Workflow",
    "WorkflowBuilder",
    "WorkflowEdge",
    "WorkflowNode",
    # Forms
    "ConditionalDisplay",
    "create_pr_request_form",
    "create_ticket_form",
    "FieldType",
    "Form",
    "FormBuilder",
    "FormField",
    "FormSection",
    "FormSubmission",
    "SelectOption",
    "ValidationOperator",
    "ValidationRule",
    # Templates
    "template_library",
    "TemplateCategory",
    "TemplateLibrary",
    "TemplateVariable",
    "WorkflowTemplate",
    # Rules
    "ConditionGroup",
    "ConditionOperator",
    "get_operators_for_field_type",
    "LogicalOperator",
    "Rule",
    "RuleAction",
    "RuleActionType",
    "RuleBuilder",
    "RuleCondition",
    # Connectors
    "Connector",
    "ConnectorAction",
    "ConnectorAuthType",
    "ConnectorCategory",
    "ConnectorConfig",
    "ConnectorField",
    "ConnectorFieldType",
    "connector_registry",
    "ConnectorRegistry",
    "ConnectorTrigger",
    # Simulator
    "MockConfig",
    "SimulationMode",
    "SimulationPresets",
    "SimulationResult",
    "SimulationStep",
    "StepStatus",
    "WorkflowSimulator",
]
