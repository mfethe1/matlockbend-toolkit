import json
from pathlib import Path

import pytest

from jiraflow.maintenance.memu_health_workflow import (
    MemUHealthAndRepairWorkflow,
    MemUHealthWorkflowState,
    WorkflowStatus,
    WorkflowStep,
)


@pytest.mark.asyncio
async def test_workflow_succeeds_when_memu_health_is_ok(tmp_path: Path):
    events: list[dict] = []

    async def healthy(*, attempt: int, state: MemUHealthWorkflowState) -> bool:
        events.append({"type": "health", "attempt": attempt})
        return True

    async def repair(*, attempt: int, state: MemUHealthWorkflowState) -> bool:
        events.append({"type": "repair", "attempt": attempt})
        raise AssertionError("repair should not run when healthy")

    workflow = MemUHealthAndRepairWorkflow(
        run_id="wf-healthy",
        health_check=healthy,
        repair=repair,
        state_dir=tmp_path,
        on_event=lambda e: events.append(e),
    )

    state = await workflow.run()

    assert state.status == WorkflowStatus.SUCCEEDED
    assert state.repaired is False
    assert state.step == WorkflowStep.HEALTH_CHECK
    assert any(event["event"] == "workflow_started" for event in state.history)
    assert any(event["event"] == "workflow_succeeded" for event in state.history)
    assert all(item.get("type") != "repair" for item in events)


@pytest.mark.asyncio
async def test_workflow_runs_repair_then_verifies(tmp_path: Path):
    history: list[tuple[str, int]] = []

    async def health_check(*, attempt: int, state: MemUHealthWorkflowState):
        # fail on first health check, succeed on verify
        history.append(("health", attempt))
        if len(history) == 1:
            return {"ok": False, "message": "vector index missing"}
        return True

    async def repair(*, attempt: int, state: MemUHealthWorkflowState):
        history.append(("repair", attempt))
        return True

    workflow = MemUHealthAndRepairWorkflow(
        run_id="wf-repair",
        health_check=health_check,
        repair=repair,
        state_dir=tmp_path,
        max_attempts=3,
        retry_delays_seconds=[0],
        on_event=lambda e: None,
    )

    state = await workflow.run()

    assert state.status == WorkflowStatus.SUCCEEDED
    assert state.repaired is True
    assert history == [("health", 1), ("repair", 1), ("health", 1)]
    assert state.attempt == 1


@pytest.mark.asyncio
async def test_workflow_resume_from_partial_verify_step(tmp_path: Path):
    # Simulate crash after repair with saved state at VERIFY phase.
    partial = MemUHealthWorkflowState(
        run_id="wf-resume-verify",
        status=WorkflowStatus.RUNNING,
        step=WorkflowStep.VERIFY,
        attempt=1,
        max_attempts=2,
        history=[{"event": "repair_completed", "status": "succeeded", "step": "repair"}],
    )

    state_path = Path(tmp_path)
    state_path.mkdir(exist_ok=True)
    (state_path / "wf-resume-verify.json").write_text(json.dumps(partial.to_dict()), encoding="utf-8")

    observed: list[tuple[str, int]] = []

    async def health_check(*, attempt: int, state: MemUHealthWorkflowState):
        observed.append(("health", attempt))
        return True

    async def repair(*, attempt: int, state: MemUHealthWorkflowState):
        observed.append(("repair", attempt))
        return True

    workflow = MemUHealthAndRepairWorkflow(
        run_id="wf-resume-verify",
        health_check=health_check,
        repair=repair,
        state_dir=tmp_path,
        on_event=lambda e: None,
    )

    state = await workflow.run()

    assert state.status == WorkflowStatus.SUCCEEDED
    assert state.repaired is True
    assert observed == [("health", 1)]
    assert any(item["event"] == "workflow_resumed" for item in state.history)


@pytest.mark.asyncio
async def test_workflow_escalates_after_max_repair_failures_and_persists_state(tmp_path: Path):
    events: list[dict] = []
    calls = 0

    async def health_check(*, attempt: int, state: MemUHealthWorkflowState):
        return False

    async def always_failing_repair(*, attempt: int, state: MemUHealthWorkflowState):
        nonlocal calls
        calls += 1
        events.append({"event": "repair", "attempt": attempt})
        return {"ok": False, "message": "repair no-op"}

    workflow = MemUHealthAndRepairWorkflow(
        run_id="wf-escalate",
        health_check=health_check,
        repair=always_failing_repair,
        state_dir=tmp_path,
        max_attempts=1,
        on_event=lambda e: None,
    )

    first_state = await workflow.run()

    assert first_state.status == WorkflowStatus.WAITING
    assert calls == 1
    assert first_state.last_error == "repair no-op"

    # Move retry window into the past and run again, should escalate on second failure.
    first_state.next_retry_at = None
    (Path(tmp_path) / "wf-escalate.json").write_text(
        json.dumps(first_state.to_dict()),
        encoding="utf-8",
    )

    second_state = await workflow.run()

    assert second_state.status == WorkflowStatus.ESCALATED
    assert calls == 2
    assert second_state.last_error == "max repair failures"
    assert any(item["event"] == "workflow_escalated" for item in second_state.history)

    # Should remain escalated on replay
    state_again = await workflow.run()
    assert state_again.status == WorkflowStatus.ESCALATED
