# SPDX-License-Identifier: MIT
"""Tests for workflow builder and execution."""


from jiraflow.nocode.workflow import (
    ActionNode,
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


class TestWorkflowBuilder:
    """Tests for WorkflowBuilder."""

    def test_create_empty_workflow(self):
        """Test creating an empty workflow."""
        builder = WorkflowBuilder()
        builder.name("Test Workflow")
        builder.description("A test workflow")

        workflow = builder.build()

        assert workflow.name == "Test Workflow"
        assert workflow.description == "A test workflow"
        assert len(workflow.nodes) == 0
        assert len(workflow.edges) == 0

    def test_add_trigger_node(self):
        """Test adding a trigger node."""
        builder = WorkflowBuilder()
        trigger_id = builder.add_trigger(
            NodeType.TRIGGER_TICKET_CREATED,
            "Ticket Created",
            config={"project_key": "TEST"},
        )

        workflow = builder.build()

        assert len(workflow.nodes) == 1
        assert workflow.nodes[0].id == trigger_id
        assert workflow.nodes[0].type == NodeType.TRIGGER_TICKET_CREATED
        assert workflow.nodes[0].name == "Ticket Created"

    def test_add_action_node(self):
        """Test adding an action node."""
        builder = WorkflowBuilder()
        action_id = builder.add_action(
            NodeType.ACTION_CREATE_PR,
            "Create PR",
            config={"repository": "org/repo"},
        )

        workflow = builder.build()

        assert len(workflow.nodes) == 1
        assert workflow.nodes[0].type == NodeType.ACTION_CREATE_PR

    def test_add_condition_node(self):
        """Test adding a condition node."""
        builder = WorkflowBuilder()
        condition_id = builder.add_condition(
            "Check Priority",
            conditions=[{"field": "priority", "operator": "equals", "value": "High"}],
        )

        workflow = builder.build()

        assert len(workflow.nodes) == 1
        assert workflow.nodes[0].type == NodeType.CONDITION

    def test_connect_nodes(self):
        """Test connecting nodes with edges."""
        builder = WorkflowBuilder()
        trigger_id = builder.add_trigger(NodeType.TRIGGER_TICKET_CREATED, "Trigger")
        action_id = builder.add_action(NodeType.ACTION_CREATE_PR, "Action")
        edge_id = builder.connect(trigger_id, action_id)

        workflow = builder.build()

        assert len(workflow.edges) == 1
        assert workflow.edges[0].source_node_id == trigger_id
        assert workflow.edges[0].target_node_id == action_id

    def test_remove_node(self):
        """Test removing a node."""
        builder = WorkflowBuilder()
        trigger_id = builder.add_trigger(NodeType.TRIGGER_TICKET_CREATED, "Trigger")
        action_id = builder.add_action(NodeType.ACTION_CREATE_PR, "Action")
        builder.connect(trigger_id, action_id)

        builder.remove_node(action_id)
        workflow = builder.build()

        assert len(workflow.nodes) == 1
        assert len(workflow.edges) == 0  # Edge should be removed too

    def test_undo_redo(self):
        """Test undo/redo functionality."""
        builder = WorkflowBuilder()
        builder.name("Original")
        builder.name("Changed")

        builder.undo()
        workflow = builder.build()
        assert workflow.name == "Original"

        builder.redo()
        workflow = builder.build()
        assert workflow.name == "Changed"

    def test_duplicate_node(self):
        """Test duplicating a node."""
        builder = WorkflowBuilder()
        original_id = builder.add_action(
            NodeType.ACTION_CREATE_PR,
            "Original",
            config={"repo": "test"},
        )

        duplicate_id = builder.duplicate_node(original_id)
        workflow = builder.build()

        assert len(workflow.nodes) == 2
        assert duplicate_id != original_id
        assert "(copy)" in workflow.nodes[1].name

    def test_set_variable(self):
        """Test setting workflow variables."""
        builder = WorkflowBuilder()
        builder.set_variable("api_key", "secret123")
        builder.set_variable("timeout", 30)

        workflow = builder.build()

        assert workflow.variables["api_key"] == "secret123"
        assert workflow.variables["timeout"] == 30

    def test_auto_layout(self):
        """Test auto-layout functionality."""
        builder = WorkflowBuilder()
        t1 = builder.add_trigger(NodeType.TRIGGER_TICKET_CREATED, "T1")
        a1 = builder.add_action(NodeType.ACTION_CREATE_PR, "A1")
        a2 = builder.add_action(NodeType.ACTION_UPDATE_TICKET, "A2")
        builder.connect(t1, a1)
        builder.connect(a1, a2)

        builder.auto_layout()
        workflow = builder.build()

        # Nodes should have different positions
        positions = [(n.position.x, n.position.y) for n in workflow.nodes]
        assert len(set(positions)) == len(positions)  # All unique


class TestWorkflow:
    """Tests for Workflow model."""

    def test_validate_no_trigger(self):
        """Test validation fails without trigger."""
        workflow = Workflow(
            id="test",
            name="Test",
            description="",
            nodes=[
                ActionNode(
                    id="a1",
                    type=NodeType.ACTION_CREATE_PR,
                    name="Action",
                    position=Position(x=0, y=0),
                )
            ],
            edges=[],
        )

        errors = workflow.validate()
        assert any("trigger" in e.lower() for e in errors)

    def test_validate_invalid_edge(self):
        """Test validation fails with invalid edge references."""
        workflow = Workflow(
            id="test",
            name="Test",
            description="",
            nodes=[
                TriggerNode(
                    id="t1",
                    type=NodeType.TRIGGER_TICKET_CREATED,
                    name="Trigger",
                    position=Position(x=0, y=0),
                )
            ],
            edges=[
                WorkflowEdge(
                    id="e1",
                    source_node_id="t1",
                    source_port="output",
                    target_node_id="nonexistent",
                    target_port="input",
                )
            ],
        )

        errors = workflow.validate()
        assert any("nonexistent" in e for e in errors)

    def test_get_trigger_nodes(self):
        """Test getting trigger nodes."""
        workflow = Workflow(
            id="test",
            name="Test",
            description="",
            nodes=[
                TriggerNode(
                    id="t1",
                    type=NodeType.TRIGGER_TICKET_CREATED,
                    name="Trigger 1",
                    position=Position(x=0, y=0),
                ),
                TriggerNode(
                    id="t2",
                    type=NodeType.TRIGGER_WEBHOOK,
                    name="Trigger 2",
                    position=Position(x=0, y=100),
                ),
                ActionNode(
                    id="a1",
                    type=NodeType.ACTION_CREATE_PR,
                    name="Action",
                    position=Position(x=200, y=0),
                ),
            ],
            edges=[],
        )

        triggers = workflow.get_trigger_nodes()
        assert len(triggers) == 2

    def test_to_dict_and_from_dict(self):
        """Test serialization round-trip."""
        original = Workflow(
            id="test-123",
            name="Test Workflow",
            description="A test",
            nodes=[
                TriggerNode(
                    id="t1",
                    type=NodeType.TRIGGER_TICKET_CREATED,
                    name="Trigger",
                    position=Position(x=100, y=100),
                )
            ],
            edges=[],
            tags=["test", "automation"],
            variables={"key": "value"},
        )

        data = original.to_dict()
        restored = Workflow.from_dict(data)

        assert restored.id == original.id
        assert restored.name == original.name
        assert len(restored.nodes) == len(original.nodes)
        assert restored.tags == original.tags
        assert restored.variables == original.variables


class TestNodeTypes:
    """Tests for node types."""

    def test_get_available_nodes(self):
        """Test getting available node types."""
        nodes = get_available_nodes()

        assert len(nodes) > 0
        assert all("type" in n for n in nodes)
        assert all("category" in n for n in nodes)

    def test_node_config_to_dict(self):
        """Test NodeConfig serialization."""
        config = NodeConfig(
            inputs={"key": "value"},
            outputs={"result": "output"},
            settings={"timeout": 30},
        )

        node = WorkflowNode(
            id="n1",
            type=NodeType.ACTION_CREATE_PR,
            name="Test",
            position=Position(x=0, y=0),
            config=config,
        )

        data = node.to_dict()
        assert data["config"]["inputs"]["key"] == "value"
        assert data["config"]["settings"]["timeout"] == 30
