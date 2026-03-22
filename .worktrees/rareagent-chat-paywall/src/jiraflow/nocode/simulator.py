# SPDX-License-Identifier: MIT
"""
Workflow Simulator

Preview and test workflows before deployment.
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any


class StepStatus(str, Enum):
    """Status of a simulation step."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class SimulationStep:
    """A step in the simulation."""

    id: str
    node_id: str
    node_name: str
    node_type: str

    # Execution
    status: StepStatus = StepStatus.PENDING
    started_at: datetime | None = None
    completed_at: datetime | None = None
    duration_ms: int = 0

    # Data
    input_data: dict[str, Any] = field(default_factory=dict)
    output_data: dict[str, Any] = field(default_factory=dict)

    # Errors
    error: str | None = None
    error_details: dict[str, Any] | None = None

    # Mocking
    mocked: bool = False
    mock_response: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "nodeId": self.node_id,
            "nodeName": self.node_name,
            "nodeType": self.node_type,
            "status": self.status.value,
            "startedAt": self.started_at.isoformat() if self.started_at else None,
            "completedAt": self.completed_at.isoformat() if self.completed_at else None,
            "durationMs": self.duration_ms,
            "inputData": self.input_data,
            "outputData": self.output_data,
            "error": self.error,
            "errorDetails": self.error_details,
            "mocked": self.mocked,
        }


@dataclass
class SimulationResult:
    """Result of a workflow simulation."""

    id: str
    workflow_id: str
    workflow_name: str

    # Execution info
    started_at: datetime
    completed_at: datetime | None = None
    duration_ms: int = 0

    # Steps
    steps: list[SimulationStep] = field(default_factory=list)

    # Summary
    total_steps: int = 0
    completed_steps: int = 0
    failed_steps: int = 0
    skipped_steps: int = 0

    # Status
    success: bool = False
    error: str | None = None

    # Input data used
    trigger_data: dict[str, Any] = field(default_factory=dict)

    # Variables
    variables: dict[str, Any] = field(default_factory=dict)

    def add_step(self, step: SimulationStep) -> None:
        """Add a step to the result."""
        self.steps.append(step)
        self.total_steps += 1

    def update_summary(self) -> None:
        """Update the summary counts."""
        self.completed_steps = sum(1 for s in self.steps if s.status == StepStatus.COMPLETED)
        self.failed_steps = sum(1 for s in self.steps if s.status == StepStatus.FAILED)
        self.skipped_steps = sum(1 for s in self.steps if s.status == StepStatus.SKIPPED)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "workflowId": self.workflow_id,
            "workflowName": self.workflow_name,
            "startedAt": self.started_at.isoformat(),
            "completedAt": self.completed_at.isoformat() if self.completed_at else None,
            "durationMs": self.duration_ms,
            "steps": [s.to_dict() for s in self.steps],
            "totalSteps": self.total_steps,
            "completedSteps": self.completed_steps,
            "failedSteps": self.failed_steps,
            "skippedSteps": self.skipped_steps,
            "success": self.success,
            "error": self.error,
            "triggerData": self.trigger_data,
            "variables": self.variables,
        }


@dataclass
class MockConfig:
    """Configuration for mocking external calls."""

    node_id: str
    response: dict[str, Any]
    delay_ms: int = 0
    should_fail: bool = False
    error_message: str | None = None


class SimulationMode(str, Enum):
    """Simulation execution modes."""

    FULL = "full"  # Execute everything with mocks
    STEP_BY_STEP = "step_by_step"  # Pause after each step
    DRY_RUN = "dry_run"  # Only validate, don't execute
    REPLAY = "replay"  # Replay with recorded data


class WorkflowSimulator:
    """
    Simulate workflow execution for testing and preview.

    Features:
    - Mock external service calls
    - Step-by-step execution
    - Variable inspection
    - Error simulation
    - Execution history
    """

    def __init__(self) -> None:
        self._mocks: dict[str, MockConfig] = {}
        self._breakpoints: set[str] = set()
        self._history: list[SimulationResult] = []
        self._current_result: SimulationResult | None = None
        self._paused = False
        self._step_callback: Callable[[SimulationStep], None] | None = None

    def set_mock(
        self,
        node_id: str,
        response: dict[str, Any],
        delay_ms: int = 0,
        should_fail: bool = False,
        error_message: str | None = None,
    ) -> WorkflowSimulator:
        """Set a mock response for a node."""
        self._mocks[node_id] = MockConfig(
            node_id=node_id,
            response=response,
            delay_ms=delay_ms,
            should_fail=should_fail,
            error_message=error_message,
        )
        return self

    def clear_mocks(self) -> WorkflowSimulator:
        """Clear all mocks."""
        self._mocks.clear()
        return self

    def add_breakpoint(self, node_id: str) -> WorkflowSimulator:
        """Add a breakpoint at a node."""
        self._breakpoints.add(node_id)
        return self

    def remove_breakpoint(self, node_id: str) -> WorkflowSimulator:
        """Remove a breakpoint."""
        self._breakpoints.discard(node_id)
        return self

    def clear_breakpoints(self) -> WorkflowSimulator:
        """Clear all breakpoints."""
        self._breakpoints.clear()
        return self

    def on_step(
        self,
        callback: Callable[[SimulationStep], None],
    ) -> WorkflowSimulator:
        """Set callback for step updates."""
        self._step_callback = callback
        return self

    async def simulate(
        self,
        workflow: dict[str, Any],
        trigger_data: dict[str, Any],
        mode: SimulationMode = SimulationMode.FULL,
        variables: dict[str, Any] | None = None,
    ) -> SimulationResult:
        """
        Simulate workflow execution.

        Args:
            workflow: Workflow definition
            trigger_data: Initial trigger data
            mode: Simulation mode
            variables: Initial variables

        Returns:
            Simulation result
        """
        # Create result
        result = SimulationResult(
            id=str(uuid.uuid4()),
            workflow_id=workflow.get("id", ""),
            workflow_name=workflow.get("name", ""),
            started_at=datetime.now(UTC),
            trigger_data=trigger_data,
            variables=variables or {},
        )
        self._current_result = result

        try:
            # Get execution order
            nodes = workflow.get("nodes", [])
            edges = workflow.get("edges", [])

            # Build execution graph
            execution_order = self._topological_sort(nodes, edges)

            # Execute context
            context = {
                "trigger": trigger_data,
                "variables": variables or {},
                "outputs": {},
            }

            # Execute each node
            for node in execution_order:
                if mode == SimulationMode.DRY_RUN:
                    step = self._create_dry_run_step(node, context)
                else:
                    step = await self._execute_node(node, context)

                result.add_step(step)

                # Notify callback
                if self._step_callback:
                    self._step_callback(step)

                # Check for breakpoint
                if node["id"] in self._breakpoints and mode == SimulationMode.STEP_BY_STEP:
                    self._paused = True
                    while self._paused:
                        await asyncio.sleep(0.1)

                # Stop on failure
                if step.status == StepStatus.FAILED:
                    result.error = step.error
                    break

                # Store output for next nodes
                context["outputs"][node["id"]] = step.output_data

        except Exception as e:
            result.error = str(e)

        finally:
            result.completed_at = datetime.now(UTC)
            result.duration_ms = int(
                (result.completed_at - result.started_at).total_seconds() * 1000
            )
            result.update_summary()
            # Set success based on whether any steps failed
            result.success = result.failed_steps == 0 and result.error is None
            self._history.append(result)
            self._current_result = None

        return result

    def resume(self) -> None:
        """Resume paused simulation."""
        self._paused = False

    def get_history(
        self,
        limit: int = 10,
        workflow_id: str | None = None,
    ) -> list[SimulationResult]:
        """Get simulation history."""
        history = self._history
        if workflow_id:
            history = [h for h in history if h.workflow_id == workflow_id]
        return history[-limit:]

    def clear_history(self) -> None:
        """Clear simulation history."""
        self._history.clear()

    async def _execute_node(
        self,
        node: dict[str, Any],
        context: dict[str, Any],
    ) -> SimulationStep:
        """Execute a single node."""
        step = SimulationStep(
            id=str(uuid.uuid4()),
            node_id=node["id"],
            node_name=node.get("name", ""),
            node_type=node.get("type", ""),
            status=StepStatus.RUNNING,
            started_at=datetime.now(UTC),
        )

        # Resolve input data
        step.input_data = self._resolve_inputs(node, context)

        try:
            # Check for mock
            mock = self._mocks.get(node["id"])
            if mock:
                step.mocked = True

                # Simulate delay
                if mock.delay_ms > 0:
                    await asyncio.sleep(mock.delay_ms / 1000)

                # Check for simulated failure
                if mock.should_fail:
                    raise Exception(mock.error_message or "Simulated failure")

                step.output_data = mock.response
                step.mock_response = mock.response
            else:
                # Execute based on node type
                step.output_data = await self._execute_node_type(
                    node["type"],
                    step.input_data,
                    context,
                )

            step.status = StepStatus.COMPLETED

        except Exception as e:
            step.status = StepStatus.FAILED
            step.error = str(e)
            step.error_details = {"type": type(e).__name__}

        finally:
            step.completed_at = datetime.now(UTC)
            step.duration_ms = int((step.completed_at - step.started_at).total_seconds() * 1000)

        return step

    def _create_dry_run_step(
        self,
        node: dict[str, Any],
        context: dict[str, Any],
    ) -> SimulationStep:
        """Create a dry-run step (validation only)."""
        return SimulationStep(
            id=str(uuid.uuid4()),
            node_id=node["id"],
            node_name=node.get("name", ""),
            node_type=node.get("type", ""),
            status=StepStatus.COMPLETED,
            started_at=datetime.now(UTC),
            completed_at=datetime.now(UTC),
            input_data=self._resolve_inputs(node, context),
            output_data={"_dry_run": True},
        )

    def _resolve_inputs(
        self,
        node: dict[str, Any],
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Resolve node inputs from context."""
        inputs = node.get("config", {}).get("inputs", {})
        resolved = {}

        for key, value in inputs.items():
            if isinstance(value, str):
                # Replace template expressions
                resolved[key] = self._resolve_expression(value, context)
            else:
                resolved[key] = value

        return resolved

    def _resolve_expression(
        self,
        expression: str,
        context: dict[str, Any],
    ) -> Any:
        """Resolve a template expression."""
        import re

        # Match {{path.to.value}} patterns
        pattern = r"\{\{([^}]+)\}\}"

        def replace(match: re.Match[str]) -> str:
            path = match.group(1).strip()
            value = self._get_nested_value(context, path)
            return str(value) if value is not None else ""

        if re.search(pattern, expression):
            return re.sub(pattern, replace, expression)
        return expression

    def _get_nested_value(
        self,
        data: dict[str, Any],
        path: str,
    ) -> Any:
        """Get nested value from dictionary."""
        parts = path.split(".")
        current = data

        for part in parts:
            if isinstance(current, dict):
                current = current.get(part)
            else:
                return None

        return current

    async def _execute_node_type(
        self,
        node_type: str,
        inputs: dict[str, Any],
        context: dict[str, Any],
    ) -> dict[str, Any]:
        """Execute based on node type (simulated)."""
        # Simulate different node types
        if node_type.startswith("trigger_"):
            return {"triggered": True, **context.get("trigger", {})}

        elif node_type == "condition":
            inputs.get("condition", "true")
            # Simple condition evaluation (would need proper expression parser)
            result = True  # Simplified
            return {"result": result}

        elif node_type == "action_create_pr":
            return {
                "pr_number": 123,
                "pr_url": "https://github.com/owner/repo/pull/123",
                "branch": inputs.get("branch", "feature/test"),
            }

        elif node_type == "action_update_ticket":
            return {
                "ticket_key": inputs.get("ticket_key", "TEST-123"),
                "updated_fields": inputs.get("fields", {}),
            }

        elif node_type == "action_ai_analyze":
            return {
                "analysis": {
                    "summary": "AI analysis result",
                    "recommendations": ["Recommendation 1", "Recommendation 2"],
                    "confidence": 0.85,
                },
            }

        elif node_type == "action_send_notification":
            return {
                "sent": True,
                "channel": inputs.get("channel", "#general"),
                "timestamp": datetime.now(UTC).isoformat(),
            }

        else:
            return {"executed": True, "node_type": node_type}

    def _topological_sort(
        self,
        nodes: list[dict[str, Any]],
        edges: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Sort nodes in execution order."""
        # Build adjacency list
        node_map = {n["id"]: n for n in nodes}
        in_degree: dict[str, int] = {n["id"]: 0 for n in nodes}
        adjacency: dict[str, list[str]] = {n["id"]: [] for n in nodes}

        for edge in edges:
            source = edge.get("source")
            target = edge.get("target")
            if source and target:
                adjacency[source].append(target)
                in_degree[target] = in_degree.get(target, 0) + 1

        # Kahn's algorithm
        queue = [n_id for n_id, degree in in_degree.items() if degree == 0]
        result = []

        while queue:
            node_id = queue.pop(0)
            result.append(node_map[node_id])

            for neighbor in adjacency.get(node_id, []):
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        return result


# Simulation presets for common scenarios
class SimulationPresets:
    """Pre-configured simulation scenarios."""

    @staticmethod
    def ticket_created() -> dict[str, Any]:
        """Sample ticket creation trigger data."""
        return {
            "ticket": {
                "key": "TEST-123",
                "summary": "Sample ticket for simulation",
                "description": "This is a simulated ticket",
                "type": "Story",
                "priority": "Medium",
                "status": "To Do",
                "assignee": None,
                "reporter": "user@example.com",
                "labels": ["simulation", "test"],
                "created": datetime.now(UTC).isoformat(),
            },
            "project": {
                "key": "TEST",
                "name": "Test Project",
            },
            "user": {
                "email": "user@example.com",
                "name": "Test User",
            },
        }

    @staticmethod
    def ticket_updated(changes: dict[str, Any] | None = None) -> dict[str, Any]:
        """Sample ticket update trigger data."""
        return {
            "ticket": {
                "key": "TEST-123",
                "summary": "Updated ticket",
                "status": "In Progress",
            },
            "changes": changes
            or {
                "status": {"from": "To Do", "to": "In Progress"},
            },
            "user": {
                "email": "user@example.com",
                "name": "Test User",
            },
        }

    @staticmethod
    def pr_opened() -> dict[str, Any]:
        """Sample PR opened trigger data."""
        return {
            "pull_request": {
                "number": 456,
                "title": "feat: Add new feature",
                "body": "This PR adds a new feature",
                "state": "open",
                "head": {
                    "ref": "feature/new-feature",
                    "sha": "abc123",
                },
                "base": {
                    "ref": "main",
                },
                "user": {
                    "login": "developer",
                },
            },
            "repository": {
                "full_name": "org/repo",
                "default_branch": "main",
            },
        }

    @staticmethod
    def scheduled() -> dict[str, Any]:
        """Sample scheduled trigger data."""
        return {
            "trigger_time": datetime.now(UTC).isoformat(),
            "schedule": "0 9 * * 1-5",
            "timezone": "UTC",
        }
