# SPDX-License-Identifier: MIT
"""
Visual Workflow Builder

Drag-and-drop workflow construction for non-technical users.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any


class NodeType(str, Enum):
    """Types of workflow nodes."""

    # Triggers
    TRIGGER_TICKET_CREATED = "trigger_ticket_created"
    TRIGGER_TICKET_UPDATED = "trigger_ticket_updated"
    TRIGGER_TICKET_COMMENTED = "trigger_ticket_commented"
    TRIGGER_SCHEDULE = "trigger_schedule"
    TRIGGER_WEBHOOK = "trigger_webhook"
    TRIGGER_MANUAL = "trigger_manual"

    # Actions
    ACTION_CREATE_PR = "action_create_pr"
    ACTION_UPDATE_TICKET = "action_update_ticket"
    ACTION_ADD_COMMENT = "action_add_comment"
    ACTION_SEND_NOTIFICATION = "action_send_notification"
    ACTION_ASSIGN_USER = "action_assign_user"
    ACTION_CHANGE_STATUS = "action_change_status"
    ACTION_ADD_LABEL = "action_add_label"
    ACTION_CREATE_SUBTASK = "action_create_subtask"
    ACTION_LINK_TICKETS = "action_link_tickets"
    ACTION_HTTP_REQUEST = "action_http_request"
    ACTION_RUN_SCRIPT = "action_run_script"
    ACTION_AI_ANALYZE = "action_ai_analyze"
    ACTION_AI_GENERATE = "action_ai_generate"

    # Flow Control
    CONDITION = "condition"
    SWITCH = "switch"
    LOOP = "loop"
    PARALLEL = "parallel"
    DELAY = "delay"
    WAIT_FOR = "wait_for"

    # Data
    TRANSFORM = "transform"
    FILTER = "filter"
    AGGREGATE = "aggregate"
    SPLIT = "split"
    MERGE = "merge"


@dataclass
class Position:
    """Node position on canvas."""

    x: float
    y: float


@dataclass
class NodeConfig:
    """Configuration for a workflow node."""

    inputs: dict[str, Any] = field(default_factory=dict)
    outputs: dict[str, str] = field(default_factory=dict)
    settings: dict[str, Any] = field(default_factory=dict)


@dataclass
class WorkflowNode:
    """A node in the visual workflow."""

    id: str
    type: NodeType
    name: str
    position: Position
    config: NodeConfig = field(default_factory=NodeConfig)
    description: str = ""

    # Visual properties
    color: str | None = None
    icon: str | None = None
    collapsed: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "id": self.id,
            "type": self.type.value,
            "name": self.name,
            "position": {"x": self.position.x, "y": self.position.y},
            "config": {
                "inputs": self.config.inputs,
                "outputs": self.config.outputs,
                "settings": self.config.settings,
            },
            "description": self.description,
            "color": self.color,
            "icon": self.icon,
            "collapsed": self.collapsed,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> WorkflowNode:
        """Create from dictionary."""
        return cls(
            id=data["id"],
            type=NodeType(data["type"]),
            name=data["name"],
            position=Position(
                x=data["position"]["x"],
                y=data["position"]["y"],
            ),
            config=NodeConfig(
                inputs=data.get("config", {}).get("inputs", {}),
                outputs=data.get("config", {}).get("outputs", {}),
                settings=data.get("config", {}).get("settings", {}),
            ),
            description=data.get("description", ""),
            color=data.get("color"),
            icon=data.get("icon"),
            collapsed=data.get("collapsed", False),
        )


@dataclass
class TriggerNode(WorkflowNode):
    """A trigger node that starts the workflow."""

    # Trigger-specific settings
    filter_conditions: list[dict[str, Any]] = field(default_factory=list)
    enabled: bool = True


@dataclass
class ActionNode(WorkflowNode):
    """An action node that performs operations."""

    # Action-specific settings
    retry_count: int = 0
    retry_delay_seconds: int = 60
    timeout_seconds: int = 300
    continue_on_error: bool = False


@dataclass
class ConditionNode(WorkflowNode):
    """A condition node for branching logic."""

    # Condition branches
    conditions: list[dict[str, Any]] = field(default_factory=list)
    default_branch: str | None = None


@dataclass
class WorkflowEdge:
    """A connection between two nodes."""

    id: str
    source_node_id: str
    source_port: str  # Output port name
    target_node_id: str
    target_port: str  # Input port name

    # Edge properties
    label: str = ""
    condition: str | None = None  # For conditional edges

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "source": self.source_node_id,
            "sourcePort": self.source_port,
            "target": self.target_node_id,
            "targetPort": self.target_port,
            "label": self.label,
            "condition": self.condition,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> WorkflowEdge:
        """Create from dictionary."""
        return cls(
            id=data["id"],
            source_node_id=data["source"],
            source_port=data.get("sourcePort", "output"),
            target_node_id=data["target"],
            target_port=data.get("targetPort", "input"),
            label=data.get("label", ""),
            condition=data.get("condition"),
        )


@dataclass
class Workflow:
    """A complete workflow definition."""

    id: str
    name: str
    description: str
    nodes: list[WorkflowNode]
    edges: list[WorkflowEdge]

    # Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    created_by: str = ""
    version: int = 1

    # Settings
    enabled: bool = True
    tags: list[str] = field(default_factory=list)
    variables: dict[str, Any] = field(default_factory=dict)

    def get_node(self, node_id: str) -> WorkflowNode | None:
        """Get node by ID."""
        for node in self.nodes:
            if node.id == node_id:
                return node
        return None

    def get_trigger_nodes(self) -> list[WorkflowNode]:
        """Get all trigger nodes."""
        return [n for n in self.nodes if n.type.value.startswith("trigger_")]

    def get_edges_from(self, node_id: str) -> list[WorkflowEdge]:
        """Get all edges originating from a node."""
        return [e for e in self.edges if e.source_node_id == node_id]

    def get_edges_to(self, node_id: str) -> list[WorkflowEdge]:
        """Get all edges targeting a node."""
        return [e for e in self.edges if e.target_node_id == node_id]

    def validate(self) -> list[str]:
        """Validate workflow structure."""
        errors = []

        # Check for at least one trigger
        triggers = self.get_trigger_nodes()
        if not triggers:
            errors.append("Workflow must have at least one trigger node")

        # Check all edges reference valid nodes
        node_ids = {n.id for n in self.nodes}
        for edge in self.edges:
            if edge.source_node_id not in node_ids:
                errors.append(f"Edge {edge.id} references unknown source: {edge.source_node_id}")
            if edge.target_node_id not in node_ids:
                errors.append(f"Edge {edge.id} references unknown target: {edge.target_node_id}")

        # Check for orphan nodes (except triggers)
        connected_nodes = set()
        for edge in self.edges:
            connected_nodes.add(edge.source_node_id)
            connected_nodes.add(edge.target_node_id)

        for node in self.nodes:
            if not node.type.value.startswith("trigger_") and node.id not in connected_nodes:
                errors.append(f"Node '{node.name}' is not connected to any other node")

        # Check for cycles (simple detection)
        # Full cycle detection would need a proper graph traversal

        return errors

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "nodes": [n.to_dict() for n in self.nodes],
            "edges": [e.to_dict() for e in self.edges],
            "createdAt": self.created_at.isoformat(),
            "updatedAt": self.updated_at.isoformat(),
            "createdBy": self.created_by,
            "version": self.version,
            "enabled": self.enabled,
            "tags": self.tags,
            "variables": self.variables,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Workflow:
        """Create from dictionary."""
        return cls(
            id=data["id"],
            name=data["name"],
            description=data.get("description", ""),
            nodes=[WorkflowNode.from_dict(n) for n in data.get("nodes", [])],
            edges=[WorkflowEdge.from_dict(e) for e in data.get("edges", [])],
            created_at=datetime.fromisoformat(data["createdAt"])
            if "createdAt" in data
            else datetime.now(UTC),
            updated_at=datetime.fromisoformat(data["updatedAt"])
            if "updatedAt" in data
            else datetime.now(UTC),
            created_by=data.get("createdBy", ""),
            version=data.get("version", 1),
            enabled=data.get("enabled", True),
            tags=data.get("tags", []),
            variables=data.get("variables", {}),
        )


class WorkflowBuilder:
    """
    Fluent builder for creating workflows visually.

    Features:
    - Drag-and-drop node creation
    - Visual edge connections
    - Undo/redo support
    - Copy/paste nodes
    - Auto-layout
    """

    def __init__(self) -> None:
        self._id = str(uuid.uuid4())
        self._name = "New Workflow"
        self._description = ""
        self._nodes: list[WorkflowNode] = []
        self._edges: list[WorkflowEdge] = []
        self._variables: dict[str, Any] = {}
        self._tags: list[str] = []

        # Undo/redo stacks
        self._undo_stack: list[dict[str, Any]] = []
        self._redo_stack: list[dict[str, Any]] = []

        # Auto-positioning
        self._next_x = 100
        self._next_y = 100

    def name(self, name: str) -> WorkflowBuilder:
        """Set workflow name."""
        self._save_state()
        self._name = name
        return self

    def description(self, description: str) -> WorkflowBuilder:
        """Set workflow description."""
        self._save_state()
        self._description = description
        return self

    def add_trigger(
        self,
        trigger_type: NodeType,
        name: str,
        config: dict[str, Any] | None = None,
        position: tuple[float, float] | None = None,
    ) -> str:
        """Add a trigger node."""
        self._save_state()

        node_id = str(uuid.uuid4())
        pos = Position(x=position[0], y=position[1]) if position else self._get_next_position()

        node = TriggerNode(
            id=node_id,
            type=trigger_type,
            name=name,
            position=pos,
            config=NodeConfig(inputs=config or {}),
        )
        self._nodes.append(node)
        return node_id

    def add_action(
        self,
        action_type: NodeType,
        name: str,
        config: dict[str, Any] | None = None,
        position: tuple[float, float] | None = None,
    ) -> str:
        """Add an action node."""
        self._save_state()

        node_id = str(uuid.uuid4())
        pos = Position(x=position[0], y=position[1]) if position else self._get_next_position()

        node = ActionNode(
            id=node_id,
            type=action_type,
            name=name,
            position=pos,
            config=NodeConfig(inputs=config or {}),
        )
        self._nodes.append(node)
        return node_id

    def add_condition(
        self,
        name: str,
        conditions: list[dict[str, Any]],
        position: tuple[float, float] | None = None,
    ) -> str:
        """Add a condition node."""
        self._save_state()

        node_id = str(uuid.uuid4())
        pos = Position(x=position[0], y=position[1]) if position else self._get_next_position()

        node = ConditionNode(
            id=node_id,
            type=NodeType.CONDITION,
            name=name,
            position=pos,
            conditions=conditions,
        )
        self._nodes.append(node)
        return node_id

    def connect(
        self,
        source_id: str,
        target_id: str,
        source_port: str = "output",
        target_port: str = "input",
        label: str = "",
        condition: str | None = None,
    ) -> str:
        """Connect two nodes."""
        self._save_state()

        edge_id = str(uuid.uuid4())
        edge = WorkflowEdge(
            id=edge_id,
            source_node_id=source_id,
            source_port=source_port,
            target_node_id=target_id,
            target_port=target_port,
            label=label,
            condition=condition,
        )
        self._edges.append(edge)
        return edge_id

    def remove_node(self, node_id: str) -> WorkflowBuilder:
        """Remove a node and its edges."""
        self._save_state()
        self._nodes = [n for n in self._nodes if n.id != node_id]
        self._edges = [
            e for e in self._edges if e.source_node_id != node_id and e.target_node_id != node_id
        ]
        return self

    def remove_edge(self, edge_id: str) -> WorkflowBuilder:
        """Remove an edge."""
        self._save_state()
        self._edges = [e for e in self._edges if e.id != edge_id]
        return self

    def move_node(self, node_id: str, x: float, y: float) -> WorkflowBuilder:
        """Move a node to a new position."""
        self._save_state()
        for node in self._nodes:
            if node.id == node_id:
                node.position = Position(x=x, y=y)
                break
        return self

    def update_node_config(
        self,
        node_id: str,
        config: dict[str, Any],
    ) -> WorkflowBuilder:
        """Update node configuration."""
        self._save_state()
        for node in self._nodes:
            if node.id == node_id:
                node.config.inputs.update(config)
                break
        return self

    def set_variable(self, name: str, value: Any) -> WorkflowBuilder:
        """Set a workflow variable."""
        self._save_state()
        self._variables[name] = value
        return self

    def add_tag(self, tag: str) -> WorkflowBuilder:
        """Add a tag."""
        self._save_state()
        if tag not in self._tags:
            self._tags.append(tag)
        return self

    def undo(self) -> WorkflowBuilder:
        """Undo last action."""
        if self._undo_stack:
            # Save current state to redo
            self._redo_stack.append(self._get_current_state())
            # Restore previous state
            state = self._undo_stack.pop()
            self._restore_state(state)
        return self

    def redo(self) -> WorkflowBuilder:
        """Redo last undone action."""
        if self._redo_stack:
            # Save current state to undo
            self._undo_stack.append(self._get_current_state())
            # Restore redo state
            state = self._redo_stack.pop()
            self._restore_state(state)
        return self

    def duplicate_node(self, node_id: str) -> str | None:
        """Duplicate a node."""
        self._save_state()

        for node in self._nodes:
            if node.id == node_id:
                new_id = str(uuid.uuid4())
                new_node = WorkflowNode(
                    id=new_id,
                    type=node.type,
                    name=f"{node.name} (copy)",
                    position=Position(
                        x=node.position.x + 50,
                        y=node.position.y + 50,
                    ),
                    config=NodeConfig(
                        inputs=node.config.inputs.copy(),
                        outputs=node.config.outputs.copy(),
                        settings=node.config.settings.copy(),
                    ),
                    description=node.description,
                    color=node.color,
                    icon=node.icon,
                )
                self._nodes.append(new_node)
                return new_id
        return None

    def auto_layout(self) -> WorkflowBuilder:
        """Auto-arrange nodes in a logical layout."""
        self._save_state()

        # Simple left-to-right layout based on dependencies
        # Find trigger nodes (no incoming edges)
        triggers = [n for n in self._nodes if n.type.value.startswith("trigger_")]

        # BFS to arrange nodes
        visited = set()
        y_spacing = 150
        x_spacing = 250

        def layout_from(start_nodes: list[WorkflowNode], start_x: float) -> None:
            current_level = start_nodes
            x = start_x

            while current_level:
                y = 100
                next_level = []

                for node in current_level:
                    if node.id in visited:
                        continue
                    visited.add(node.id)

                    node.position = Position(x=x, y=y)
                    y += y_spacing

                    # Find connected nodes
                    for edge in self._edges:
                        if edge.source_node_id == node.id:
                            target = self._get_node(edge.target_node_id)
                            if target and target.id not in visited:
                                next_level.append(target)

                current_level = next_level
                x += x_spacing

        layout_from(triggers, 100)

        return self

    def build(self) -> Workflow:
        """Build the workflow."""
        return Workflow(
            id=self._id,
            name=self._name,
            description=self._description,
            nodes=self._nodes.copy(),
            edges=self._edges.copy(),
            variables=self._variables.copy(),
            tags=self._tags.copy(),
        )

    def _get_node(self, node_id: str) -> WorkflowNode | None:
        """Get node by ID."""
        for node in self._nodes:
            if node.id == node_id:
                return node
        return None

    def _get_next_position(self) -> Position:
        """Get next auto-position for a new node."""
        pos = Position(x=self._next_x, y=self._next_y)
        self._next_y += 100
        if self._next_y > 500:
            self._next_y = 100
            self._next_x += 200
        return pos

    def _save_state(self) -> None:
        """Save current state for undo."""
        self._undo_stack.append(self._get_current_state())
        self._redo_stack.clear()  # Clear redo stack on new action

    def _get_current_state(self) -> dict[str, Any]:
        """Get current state as dictionary."""
        return {
            "name": self._name,
            "description": self._description,
            "nodes": [n.to_dict() for n in self._nodes],
            "edges": [e.to_dict() for e in self._edges],
            "variables": self._variables.copy(),
            "tags": self._tags.copy(),
        }

    def _restore_state(self, state: dict[str, Any]) -> None:
        """Restore state from dictionary."""
        self._name = state["name"]
        self._description = state["description"]
        self._nodes = [WorkflowNode.from_dict(n) for n in state["nodes"]]
        self._edges = [WorkflowEdge.from_dict(e) for e in state["edges"]]
        self._variables = state["variables"]
        self._tags = state["tags"]


# Node type registry with metadata
NODE_REGISTRY: dict[NodeType, dict[str, Any]] = {
    NodeType.TRIGGER_TICKET_CREATED: {
        "category": "trigger",
        "name": "Ticket Created",
        "description": "Triggered when a new ticket is created",
        "icon": "plus-circle",
        "color": "#10b981",
        "inputs": [],
        "outputs": ["ticket"],
        "config_schema": {
            "project_key": {"type": "string", "label": "Project Key"},
            "issue_types": {"type": "array", "label": "Issue Types"},
        },
    },
    NodeType.TRIGGER_TICKET_UPDATED: {
        "category": "trigger",
        "name": "Ticket Updated",
        "description": "Triggered when a ticket is updated",
        "icon": "edit",
        "color": "#10b981",
        "inputs": [],
        "outputs": ["ticket", "changes"],
        "config_schema": {
            "fields": {"type": "array", "label": "Watch Fields"},
        },
    },
    NodeType.ACTION_CREATE_PR: {
        "category": "action",
        "name": "Create Pull Request",
        "description": "Create a pull request from ticket",
        "icon": "git-pull-request",
        "color": "#3b82f6",
        "inputs": ["ticket"],
        "outputs": ["pr"],
        "config_schema": {
            "repository": {"type": "string", "label": "Repository"},
            "base_branch": {"type": "string", "label": "Base Branch", "default": "main"},
        },
    },
    NodeType.ACTION_UPDATE_TICKET: {
        "category": "action",
        "name": "Update Ticket",
        "description": "Update ticket fields",
        "icon": "edit-2",
        "color": "#3b82f6",
        "inputs": ["ticket"],
        "outputs": ["ticket"],
        "config_schema": {
            "fields": {"type": "object", "label": "Fields to Update"},
        },
    },
    NodeType.ACTION_AI_ANALYZE: {
        "category": "action",
        "name": "AI Analysis",
        "description": "Analyze content with AI",
        "icon": "brain",
        "color": "#8b5cf6",
        "inputs": ["content"],
        "outputs": ["analysis"],
        "config_schema": {
            "prompt": {"type": "string", "label": "Analysis Prompt"},
            "model": {"type": "string", "label": "AI Model", "default": "gpt-4"},
        },
    },
    NodeType.CONDITION: {
        "category": "flow",
        "name": "Condition",
        "description": "Branch based on conditions",
        "icon": "git-branch",
        "color": "#f59e0b",
        "inputs": ["input"],
        "outputs": ["true", "false"],
        "config_schema": {
            "condition": {"type": "expression", "label": "Condition"},
        },
    },
}


def get_available_nodes() -> list[dict[str, Any]]:
    """Get list of available nodes with metadata."""
    return [{"type": node_type.value, **metadata} for node_type, metadata in NODE_REGISTRY.items()]
