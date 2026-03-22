"""Durable memU health-and-repair workflow.

This module introduces a restart-safe workflow runtime used to recover from memU
failures with retry, exponential backoff, escalation, and crash-safe resume.
"""

from __future__ import annotations

import asyncio
import json
import os
from collections.abc import Awaitable, Callable
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from pathlib import Path
from typing import Any, Protocol

import structlog

logger = structlog.get_logger()


class WorkflowStatus(StrEnum):
    """Workflow lifecycle status."""

    RUNNING = "running"
    WAITING = "waiting"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    ESCALATED = "escalated"


class WorkflowStep(StrEnum):
    """Workflow state machine steps."""

    HEALTH_CHECK = "health_check"
    REPAIR = "repair"
    VERIFY = "verify"


class _StepResult:
    """Internal normalized step result."""

    def __init__(self, ok: bool, message: str = ""):
        self.ok = ok
        self.message = message

    @classmethod
    def from_callable_result(cls, value: object) -> _StepResult:
        if isinstance(value, bool):
            return cls(ok=value)
        if isinstance(value, dict):
            ok = bool(value.get("ok", False))
            return cls(ok=ok, message=value.get("message", "") or "")
        if value is None:
            return cls(ok=False, message="empty result")
        return cls(ok=bool(value), message="")


class _BoolOrDictFunc(Protocol):
    async def __call__(self, *, attempt: int, state: MemUHealthWorkflowState) -> bool | dict[str, Any]:
        ...


EventSink = Callable[[dict[str, Any]], Any | Awaitable[None]]


@dataclass
class MemUHealthWorkflowState:
    """Persisted state for crash-safe resume."""

    run_id: str
    status: WorkflowStatus = WorkflowStatus.RUNNING
    step: WorkflowStep = WorkflowStep.HEALTH_CHECK
    attempt: int = 1
    max_attempts: int = 3
    consecutive_failures: int = 0
    repaired: bool = False
    started_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())
    next_retry_at: str | None = None
    next_retry_in_seconds: int | None = None
    last_error: str | None = None
    history: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["status"] = self.status.value
        payload["step"] = self.step.value
        return payload

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> MemUHealthWorkflowState:
        return cls(
            run_id=data["run_id"],
            status=WorkflowStatus(data.get("status", WorkflowStatus.RUNNING.value)),
            step=WorkflowStep(data.get("step", WorkflowStep.HEALTH_CHECK.value)),
            attempt=int(data.get("attempt", 1)),
            max_attempts=int(data.get("max_attempts", 3)),
            consecutive_failures=int(data.get("consecutive_failures", 0)),
            repaired=bool(data.get("repaired", False)),
            started_at=data.get("started_at", datetime.now(UTC).isoformat()),
            updated_at=data.get("updated_at", datetime.now(UTC).isoformat()),
            next_retry_at=data.get("next_retry_at"),
            next_retry_in_seconds=data.get("next_retry_in_seconds"),
            last_error=data.get("last_error"),
            history=data.get("history", []),
        )


class JetStreamEmitter:
    """Optional JetStream producer.

    If nats-py is unavailable or env vars aren't set, this becomes a no-op.
    """

    def __init__(self) -> None:
        self.url = os.getenv("JETSTREAM_URL")
        self.subject = os.getenv("JETSTREAM_SUBJECT", "memu.workflow.events")

    async def emit(self, payload: dict[str, Any]) -> None:
        if not self.url:
            return

        try:
            import nats
        except Exception as exc:
            logger.warning("jetstream_not_available", reason=str(exc))
            return

        try:
            nc = await nats.connect(self.url)
            js = nc.jetstream()
            await js.publish(self.subject, json.dumps(payload).encode("utf-8"))
            await nc.drain()
        except Exception as exc:  # pragma: no cover - best-effort integration path
            logger.warning("jetstream_publish_failed", reason=str(exc), subject=self.subject)


class MemUHealthAndRepairWorkflow:
    """Run a durable memU health-and-repair workflow with retries and resume."""

    def __init__(
        self,
        run_id: str,
        *,
        health_check: _BoolOrDictFunc,
        repair: _BoolOrDictFunc,
        state_dir: str | Path,
        retry_delays_seconds: list[int] | None = None,
        max_attempts: int = 3,
        on_event: EventSink | None = None,
        publish_to_jetstream: bool = False,
    ):
        self.run_id = run_id
        self.health_check = health_check
        self.repair = repair
        self.max_attempts = max_attempts
        self.retry_delays_seconds = retry_delays_seconds or [5, 30, 120]
        self.state_path = Path(state_dir)
        self.state_path.mkdir(parents=True, exist_ok=True)
        self.on_event = on_event
        self._js_emitter = JetStreamEmitter() if publish_to_jetstream else None

    @property
    def state_file(self) -> Path:
        return self.state_path / f"{self.run_id}.json"

    async def _emit(self, event: str, state: MemUHealthWorkflowState, **payload: Any) -> None:
        body = {
            "workflow": "memu_health_and_repair",
            "run_id": self.run_id,
            "event": event,
            "status": state.status.value,
            "step": state.step.value,
            "attempt": state.attempt,
            "timestamp": datetime.now(UTC).isoformat(),
            **payload,
        }
        state.history.append(body)

        if self.on_event:
            result = self.on_event(body)
            if asyncio.iscoroutine(result):
                await result

        if self._js_emitter:
            await self._js_emitter.emit(body)

    def _now(self) -> datetime:
        return datetime.now(UTC)

    def _parse_time(self, value: str | None) -> datetime | None:
        if not value:
            return None
        return datetime.fromisoformat(value)

    def _persist(self, state: MemUHealthWorkflowState) -> None:
        state.updated_at = self._now().isoformat()
        self.state_file.write_text(json.dumps(state.to_dict()), encoding="utf-8")

    def _load(self) -> MemUHealthWorkflowState | None:
        if not self.state_file.exists():
            return None
        data = json.loads(self.state_file.read_text(encoding="utf-8"))
        return MemUHealthWorkflowState.from_dict(data)

    async def _run_health_check(self, state: MemUHealthWorkflowState) -> _StepResult:
        try:
            result = await self.health_check(attempt=state.attempt, state=state)
            return _StepResult.from_callable_result(result)
        except Exception as exc:
            return _StepResult(False, str(exc))

    async def _run_repair(self, state: MemUHealthWorkflowState) -> _StepResult:
        try:
            result = await self.repair(attempt=state.attempt, state=state)
            return _StepResult.from_callable_result(result)
        except Exception as exc:
            return _StepResult(False, str(exc))

    def _next_backoff_seconds(self, state: MemUHealthWorkflowState) -> int:
        index = max(0, state.consecutive_failures)
        if index >= len(self.retry_delays_seconds):
            index = len(self.retry_delays_seconds) - 1
        return self.retry_delays_seconds[index]

    def _set_backoff(self, state: MemUHealthWorkflowState, reason: str) -> MemUHealthWorkflowState:
        state.consecutive_failures += 1
        state.last_error = reason

        if state.consecutive_failures > state.max_attempts:
            state.status = WorkflowStatus.ESCALATED
            state.next_retry_at = None
            state.next_retry_in_seconds = None
            state.step = WorkflowStep.HEALTH_CHECK
            return state

        delay = self._next_backoff_seconds(state)
        state.next_retry_in_seconds = delay
        state.next_retry_at = (
            self._now() + timedelta(seconds=delay)
        ).isoformat()
        state.status = WorkflowStatus.WAITING
        state.step = WorkflowStep.HEALTH_CHECK
        if state.attempt < state.max_attempts:
            state.attempt += 1
        return state

    async def _persist_state_with_event(self, state: MemUHealthWorkflowState, event: str) -> None:
        """Persist state and emit one event describing why it persisted."""
        self._persist(state)
        await self._emit(event, state)

    async def _escalate(self, state: MemUHealthWorkflowState, reason: str) -> MemUHealthWorkflowState:
        state.status = WorkflowStatus.ESCALATED
        state.last_error = reason
        state.next_retry_at = None
        state.next_retry_in_seconds = None
        state.step = WorkflowStep.HEALTH_CHECK
        self._persist(state)
        await self._emit("workflow_escalated", state, reason=reason)
        return state

    async def run(self) -> MemUHealthWorkflowState:
        state = self._load() or MemUHealthWorkflowState(run_id=self.run_id, max_attempts=self.max_attempts)

        if state.status in (WorkflowStatus.SUCCEEDED, WorkflowStatus.FAILED, WorkflowStatus.ESCALATED):
            return state

        started_event = "workflow_resumed" if state.history else "workflow_started"
        await self._emit(started_event, state)

        while state.status in (WorkflowStatus.RUNNING, WorkflowStatus.WAITING):
            if state.status == WorkflowStatus.WAITING and state.next_retry_at:
                retry_time = self._parse_time(state.next_retry_at)
                if retry_time and self._now() < retry_time:
                    self._persist(state)
                    return state
                state.status = WorkflowStatus.RUNNING

            if state.step == WorkflowStep.HEALTH_CHECK:
                await self._emit("health_check_started", state)
                res = await self._run_health_check(state)
                await self._emit("health_check_completed", state, ok=res.ok, message=res.message)

                if res.ok:
                    state.status = WorkflowStatus.SUCCEEDED
                    state.repaired = state.repaired or (state.consecutive_failures > 0)
                    state.last_error = None
                    state.next_retry_at = None
                    state.next_retry_in_seconds = None
                    await self._emit("workflow_succeeded", state, repaired=state.repaired)
                    self._persist(state)
                    return state

                state.step = WorkflowStep.REPAIR
                self._persist(state)

            if state.step == WorkflowStep.REPAIR:
                await self._emit("repair_started", state)
                repair_result = await self._run_repair(state)
                await self._emit("repair_completed", state, ok=repair_result.ok, message=repair_result.message)

                if not repair_result.ok:
                    state = self._set_backoff(state, repair_result.message or "repair failed")
                    if state.status == WorkflowStatus.ESCALATED:
                        return await self._escalate(state, "max repair failures")

                    await self._persist_state_with_event(state, "repair_failed")
                    continue

                state.step = WorkflowStep.VERIFY
                self._persist(state)

            if state.step == WorkflowStep.VERIFY:
                await self._emit("verify_started", state)
                verify_result = await self._run_health_check(state)
                await self._emit("verify_completed", state, ok=verify_result.ok, message=verify_result.message)

                if verify_result.ok:
                    state.status = WorkflowStatus.SUCCEEDED
                    state.repaired = True
                    state.consecutive_failures = 0
                    state.last_error = None
                    state.next_retry_at = None
                    state.next_retry_in_seconds = None
                    await self._emit("workflow_succeeded", state, repaired=True)
                    self._persist(state)
                    return state

                state = self._set_backoff(state, verify_result.message or "verification failed")
                if state.status == WorkflowStatus.ESCALATED:
                    return await self._escalate(state, "max verification failures")

                await self._persist_state_with_event(state, "verify_failed")

                continue

        return state
