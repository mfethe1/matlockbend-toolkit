# SPDX-License-Identifier: MIT
"""Tests for workflow simulator."""

from datetime import UTC, datetime

import pytest

from jiraflow.nocode.simulator import (
    MockConfig,
    SimulationMode,
    SimulationPresets,
    SimulationResult,
    SimulationStep,
    StepStatus,
    WorkflowSimulator,
)


class TestSimulationStep:
    """Tests for SimulationStep."""

    def test_create_step(self):
        """Test creating a simulation step."""
        step = SimulationStep(
            id="step-1",
            node_id="node-1",
            node_name="Create PR",
            node_type="action_create_pr",
        )

        assert step.id == "step-1"
        assert step.status == StepStatus.PENDING
        assert step.mocked is False

    def test_step_to_dict(self):
        """Test step serialization."""
        step = SimulationStep(
            id="step-1",
            node_id="node-1",
            node_name="Test Step",
            node_type="action_test",
            status=StepStatus.COMPLETED,
            started_at=datetime.now(UTC),
            completed_at=datetime.now(UTC),
            duration_ms=100,
            input_data={"key": "value"},
            output_data={"result": "success"},
        )

        data = step.to_dict()

        assert data["id"] == "step-1"
        assert data["status"] == "completed"
        assert data["durationMs"] == 100


class TestSimulationResult:
    """Tests for SimulationResult."""

    def test_create_result(self):
        """Test creating a simulation result."""
        result = SimulationResult(
            id="sim-1",
            workflow_id="wf-1",
            workflow_name="Test Workflow",
            started_at=datetime.now(UTC),
        )

        assert result.id == "sim-1"
        assert result.success is False
        assert result.total_steps == 0

    def test_add_step(self):
        """Test adding steps to result."""
        result = SimulationResult(
            id="sim-1",
            workflow_id="wf-1",
            workflow_name="Test",
            started_at=datetime.now(UTC),
        )

        step = SimulationStep(
            id="s1",
            node_id="n1",
            node_name="Step 1",
            node_type="action",
        )
        result.add_step(step)

        assert result.total_steps == 1
        assert len(result.steps) == 1

    def test_update_summary(self):
        """Test updating summary counts."""
        result = SimulationResult(
            id="sim-1",
            workflow_id="wf-1",
            workflow_name="Test",
            started_at=datetime.now(UTC),
        )

        result.steps = [
            SimulationStep(
                id="s1", node_id="n1", node_name="", node_type="", status=StepStatus.COMPLETED
            ),
            SimulationStep(
                id="s2", node_id="n2", node_name="", node_type="", status=StepStatus.COMPLETED
            ),
            SimulationStep(
                id="s3", node_id="n3", node_name="", node_type="", status=StepStatus.FAILED
            ),
            SimulationStep(
                id="s4", node_id="n4", node_name="", node_type="", status=StepStatus.SKIPPED
            ),
        ]

        result.update_summary()

        assert result.completed_steps == 2
        assert result.failed_steps == 1
        assert result.skipped_steps == 1

    def test_result_to_dict(self):
        """Test result serialization."""
        result = SimulationResult(
            id="sim-1",
            workflow_id="wf-1",
            workflow_name="Test Workflow",
            started_at=datetime.now(UTC),
            completed_at=datetime.now(UTC),
            success=True,
            trigger_data={"ticket": {"key": "TEST-1"}},
        )

        data = result.to_dict()

        assert data["id"] == "sim-1"
        assert data["success"] is True
        assert data["triggerData"]["ticket"]["key"] == "TEST-1"


class TestWorkflowSimulator:
    """Tests for WorkflowSimulator."""

    def test_create_simulator(self):
        """Test creating a simulator."""
        simulator = WorkflowSimulator()

        assert simulator is not None

    def test_set_mock(self):
        """Test setting a mock response."""
        simulator = WorkflowSimulator()

        simulator.set_mock(
            "node-1",
            {"result": "mocked"},
            delay_ms=100,
        )

        # Verify mock was set (internal state)
        assert "node-1" in simulator._mocks

    def test_clear_mocks(self):
        """Test clearing all mocks."""
        simulator = WorkflowSimulator()
        simulator.set_mock("node-1", {})
        simulator.set_mock("node-2", {})

        simulator.clear_mocks()

        assert len(simulator._mocks) == 0

    def test_add_breakpoint(self):
        """Test adding a breakpoint."""
        simulator = WorkflowSimulator()

        simulator.add_breakpoint("node-1")

        assert "node-1" in simulator._breakpoints

    def test_remove_breakpoint(self):
        """Test removing a breakpoint."""
        simulator = WorkflowSimulator()
        simulator.add_breakpoint("node-1")

        simulator.remove_breakpoint("node-1")

        assert "node-1" not in simulator._breakpoints

    def test_clear_breakpoints(self):
        """Test clearing all breakpoints."""
        simulator = WorkflowSimulator()
        simulator.add_breakpoint("node-1")
        simulator.add_breakpoint("node-2")

        simulator.clear_breakpoints()

        assert len(simulator._breakpoints) == 0

    @pytest.mark.asyncio
    async def test_simulate_simple_workflow(self):
        """Test simulating a simple workflow."""
        simulator = WorkflowSimulator()

        workflow = {
            "id": "wf-1",
            "name": "Simple Workflow",
            "nodes": [
                {"id": "t1", "type": "trigger_ticket_created", "name": "Trigger"},
                {"id": "a1", "type": "action_create_pr", "name": "Create PR"},
            ],
            "edges": [
                {"source": "t1", "target": "a1"},
            ],
        }

        result = await simulator.simulate(
            workflow,
            trigger_data={"ticket": {"key": "TEST-1"}},
        )

        assert result is not None
        assert result.workflow_id == "wf-1"
        assert len(result.steps) == 2
        assert result.success is True

    @pytest.mark.asyncio
    async def test_simulate_with_mock(self):
        """Test simulation with mocked node."""
        simulator = WorkflowSimulator()

        simulator.set_mock("a1", {"pr_number": 999, "custom": True})

        workflow = {
            "id": "wf-1",
            "name": "Mocked Workflow",
            "nodes": [
                {"id": "t1", "type": "trigger_ticket_created", "name": "Trigger"},
                {"id": "a1", "type": "action_create_pr", "name": "Create PR"},
            ],
            "edges": [
                {"source": "t1", "target": "a1"},
            ],
        }

        result = await simulator.simulate(workflow, trigger_data={})

        # Find the mocked step
        mocked_step = next(s for s in result.steps if s.node_id == "a1")
        assert mocked_step.mocked is True
        assert mocked_step.output_data["pr_number"] == 999
        assert mocked_step.output_data["custom"] is True

    @pytest.mark.asyncio
    async def test_simulate_with_failure_mock(self):
        """Test simulation with simulated failure."""
        simulator = WorkflowSimulator()

        simulator.set_mock(
            "a1",
            {},
            should_fail=True,
            error_message="Simulated API error",
        )

        workflow = {
            "id": "wf-1",
            "name": "Failing Workflow",
            "nodes": [
                {"id": "t1", "type": "trigger_ticket_created", "name": "Trigger"},
                {"id": "a1", "type": "action_create_pr", "name": "Create PR"},
            ],
            "edges": [
                {"source": "t1", "target": "a1"},
            ],
        }

        result = await simulator.simulate(workflow, trigger_data={})

        assert result.success is False
        assert result.failed_steps > 0

    @pytest.mark.asyncio
    async def test_simulate_dry_run(self):
        """Test dry run simulation."""
        simulator = WorkflowSimulator()

        workflow = {
            "id": "wf-1",
            "name": "Dry Run Workflow",
            "nodes": [
                {"id": "t1", "type": "trigger_ticket_created", "name": "Trigger"},
                {"id": "a1", "type": "action_create_pr", "name": "Create PR"},
            ],
            "edges": [
                {"source": "t1", "target": "a1"},
            ],
        }

        result = await simulator.simulate(
            workflow,
            trigger_data={},
            mode=SimulationMode.DRY_RUN,
        )

        assert result.success is True
        # All steps should be completed in dry run
        assert all(s.status == StepStatus.COMPLETED for s in result.steps)
        # Dry run flag should be set
        assert all(s.output_data.get("_dry_run") for s in result.steps)

    @pytest.mark.asyncio
    async def test_simulate_with_variables(self):
        """Test simulation with initial variables."""
        simulator = WorkflowSimulator()

        workflow = {
            "id": "wf-1",
            "name": "Variables Workflow",
            "nodes": [
                {"id": "t1", "type": "trigger_manual", "name": "Manual"},
            ],
            "edges": [],
        }

        result = await simulator.simulate(
            workflow,
            trigger_data={},
            variables={"api_key": "test-key", "timeout": 30},
        )

        assert result.variables["api_key"] == "test-key"
        assert result.variables["timeout"] == 30

    @pytest.mark.asyncio
    async def test_step_callback(self):
        """Test step callback is called."""
        simulator = WorkflowSimulator()
        steps_received = []

        def on_step(step):
            steps_received.append(step)

        simulator.on_step(on_step)

        workflow = {
            "id": "wf-1",
            "name": "Callback Workflow",
            "nodes": [
                {"id": "t1", "type": "trigger_manual", "name": "Trigger"},
                {"id": "a1", "type": "action_test", "name": "Action"},
            ],
            "edges": [
                {"source": "t1", "target": "a1"},
            ],
        }

        await simulator.simulate(workflow, trigger_data={})

        assert len(steps_received) == 2

    def test_get_history(self):
        """Test getting simulation history."""
        simulator = WorkflowSimulator()

        # Manually add some history
        simulator._history = [
            SimulationResult(
                id="r1",
                workflow_id="wf-1",
                workflow_name="W1",
                started_at=datetime.now(UTC),
            ),
            SimulationResult(
                id="r2",
                workflow_id="wf-2",
                workflow_name="W2",
                started_at=datetime.now(UTC),
            ),
            SimulationResult(
                id="r3",
                workflow_id="wf-1",
                workflow_name="W1",
                started_at=datetime.now(UTC),
            ),
        ]

        all_history = simulator.get_history()
        wf1_history = simulator.get_history(workflow_id="wf-1")

        assert len(all_history) == 3
        assert len(wf1_history) == 2

    def test_get_history_limit(self):
        """Test history limit."""
        simulator = WorkflowSimulator()

        # Add more than default limit
        for i in range(15):
            simulator._history.append(
                SimulationResult(
                    id=f"r{i}",
                    workflow_id="wf",
                    workflow_name="W",
                    started_at=datetime.now(UTC),
                )
            )

        history = simulator.get_history(limit=5)

        assert len(history) == 5

    def test_clear_history(self):
        """Test clearing history."""
        simulator = WorkflowSimulator()
        simulator._history = [
            SimulationResult(
                id="r1", workflow_id="wf", workflow_name="W", started_at=datetime.now(UTC)
            )
        ]

        simulator.clear_history()

        assert len(simulator._history) == 0

    def test_resume(self):
        """Test resuming paused simulation."""
        simulator = WorkflowSimulator()
        simulator._paused = True

        simulator.resume()

        assert simulator._paused is False


class TestSimulationPresets:
    """Tests for SimulationPresets."""

    def test_ticket_created_preset(self):
        """Test ticket created preset data."""
        data = SimulationPresets.ticket_created()

        assert "ticket" in data
        assert data["ticket"]["key"] == "TEST-123"
        assert "project" in data
        assert "user" in data

    def test_ticket_updated_preset(self):
        """Test ticket updated preset data."""
        data = SimulationPresets.ticket_updated()

        assert "ticket" in data
        assert "changes" in data
        assert "status" in data["changes"]

    def test_ticket_updated_with_custom_changes(self):
        """Test ticket updated with custom changes."""
        custom_changes = {"assignee": {"from": None, "to": "user@example.com"}}
        data = SimulationPresets.ticket_updated(changes=custom_changes)

        assert data["changes"]["assignee"]["to"] == "user@example.com"

    def test_pr_opened_preset(self):
        """Test PR opened preset data."""
        data = SimulationPresets.pr_opened()

        assert "pull_request" in data
        assert data["pull_request"]["number"] == 456
        assert "repository" in data

    def test_scheduled_preset(self):
        """Test scheduled trigger preset data."""
        data = SimulationPresets.scheduled()

        assert "trigger_time" in data
        assert "schedule" in data
        assert "timezone" in data


class TestStepStatus:
    """Tests for StepStatus enum."""

    def test_status_values(self):
        """Test all status values exist."""
        expected = ["PENDING", "RUNNING", "COMPLETED", "FAILED", "SKIPPED"]
        for status in expected:
            assert hasattr(StepStatus, status)


class TestSimulationMode:
    """Tests for SimulationMode enum."""

    def test_mode_values(self):
        """Test all mode values exist."""
        expected = ["FULL", "STEP_BY_STEP", "DRY_RUN", "REPLAY"]
        for mode in expected:
            assert hasattr(SimulationMode, mode)


class TestMockConfig:
    """Tests for MockConfig."""

    def test_create_mock_config(self):
        """Test creating a mock configuration."""
        mock = MockConfig(
            node_id="n1",
            response={"result": "mocked"},
            delay_ms=500,
            should_fail=False,
        )

        assert mock.node_id == "n1"
        assert mock.delay_ms == 500
        assert mock.should_fail is False

    def test_create_failure_mock(self):
        """Test creating a failure mock."""
        mock = MockConfig(
            node_id="n1",
            response={},
            should_fail=True,
            error_message="Connection timeout",
        )

        assert mock.should_fail is True
        assert mock.error_message == "Connection timeout"
