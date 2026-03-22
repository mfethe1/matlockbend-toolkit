"""
Job scheduling and cron management.
"""

import asyncio
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any, TypeVar

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()

T = TypeVar("T")


class JobStatus(str, Enum):
    """Status of a scheduled job."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PAUSED = "paused"


class JobPriority(int, Enum):
    """Job priority levels."""

    LOW = 1
    NORMAL = 5
    HIGH = 10
    CRITICAL = 20


class CronExpression:
    """
    Parse and evaluate cron expressions.

    Format: minute hour day_of_month month day_of_week

    Examples:
        "0 * * * *"     - Every hour
        "0 0 * * *"     - Every day at midnight
        "*/15 * * * *"  - Every 15 minutes
        "0 9 * * 1-5"   - 9 AM on weekdays
    """

    def __init__(self, expression: str):
        self.expression = expression
        parts = expression.split()

        if len(parts) != 5:
            raise ValueError(f"Invalid cron expression: {expression}")

        self.minute = self._parse_field(parts[0], 0, 59)
        self.hour = self._parse_field(parts[1], 0, 23)
        self.day = self._parse_field(parts[2], 1, 31)
        self.month = self._parse_field(parts[3], 1, 12)
        self.weekday = self._parse_field(parts[4], 0, 6)

    def _parse_field(self, field: str, min_val: int, max_val: int) -> set[int]:
        """Parse a single cron field."""
        values = set()

        for part in field.split(","):
            if part == "*":
                values.update(range(min_val, max_val + 1))
            elif "/" in part:
                # Step values like */15 or 0-30/5
                base, step = part.split("/")
                step = int(step)
                if base == "*":
                    start, end = min_val, max_val
                elif "-" in base:
                    start, end = map(int, base.split("-"))
                else:
                    start = int(base)
                    end = max_val
                values.update(range(start, end + 1, step))
            elif "-" in part:
                # Range like 1-5
                start, end = map(int, part.split("-"))
                values.update(range(start, end + 1))
            else:
                values.add(int(part))

        return values

    def matches(self, dt: datetime) -> bool:
        """Check if a datetime matches this cron expression."""
        return (
            dt.minute in self.minute
            and dt.hour in self.hour
            and dt.day in self.day
            and dt.month in self.month
            and dt.weekday() in self.weekday
        )

    def next_run(self, after: datetime | None = None) -> datetime:
        """Calculate the next run time after a given datetime."""
        if after is None:
            after = datetime.now(UTC)

        # Start from the next minute
        dt = after.replace(second=0, microsecond=0) + timedelta(minutes=1)

        # Search for next matching time (limit to 2 years)
        max_iterations = 365 * 24 * 60 * 2
        for _ in range(max_iterations):
            if self.matches(dt):
                return dt
            dt += timedelta(minutes=1)

        raise ValueError(f"Could not find next run time for: {self.expression}")


class ScheduledJob(BaseModel):
    """A scheduled job."""

    id: str
    name: str
    description: str = ""
    cron: str | None = None  # Cron expression
    interval_seconds: int | None = None  # Alternative to cron
    status: JobStatus = JobStatus.PENDING
    priority: JobPriority = JobPriority.NORMAL
    enabled: bool = True
    last_run: datetime | None = None
    next_run: datetime | None = None
    last_duration_ms: float = 0
    last_result: str | None = None
    last_error: str | None = None
    run_count: int = 0
    failure_count: int = 0
    timeout_seconds: int = 3600
    max_retries: int = 3
    retry_delay_seconds: int = 60
    metadata: dict[str, Any] = Field(default_factory=dict)


class JobExecution(BaseModel):
    """Record of a job execution."""

    id: str
    job_id: str
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None
    status: JobStatus = JobStatus.RUNNING
    duration_ms: float = 0
    result: Any = None
    error: str | None = None
    retry_count: int = 0


class JobScheduler:
    """
    Job scheduling and execution system.

    Features:
    - Cron expression support
    - Interval-based scheduling
    - Priority queuing
    - Retry with backoff
    - Concurrent execution control
    - Job history tracking
    """

    def __init__(
        self,
        max_concurrent: int = 10,
        check_interval: float = 60.0,
    ):
        self.max_concurrent = max_concurrent
        self.check_interval = check_interval

        self._jobs: dict[str, ScheduledJob] = {}
        self._handlers: dict[str, Callable] = {}
        self._executions: list[JobExecution] = []
        self._running: set[str] = set()
        self._scheduler_task: asyncio.Task | None = None
        self._stop_event = asyncio.Event()

    def register(
        self,
        job_id: str,
        handler: Callable,
        name: str | None = None,
        cron: str | None = None,
        interval_seconds: int | None = None,
        priority: JobPriority = JobPriority.NORMAL,
        **kwargs,
    ) -> ScheduledJob:
        """Register a scheduled job."""
        if not cron and not interval_seconds:
            raise ValueError("Must specify either cron or interval_seconds")

        job = ScheduledJob(
            id=job_id,
            name=name or job_id,
            cron=cron,
            interval_seconds=interval_seconds,
            priority=priority,
            **kwargs,
        )

        # Calculate next run
        if cron:
            cron_expr = CronExpression(cron)
            job.next_run = cron_expr.next_run()
        elif interval_seconds:
            job.next_run = datetime.now(UTC) + timedelta(seconds=interval_seconds)

        self._jobs[job_id] = job
        self._handlers[job_id] = handler

        logger.info(
            "job_registered",
            job_id=job_id,
            name=job.name,
            cron=cron,
            interval_seconds=interval_seconds,
            next_run=job.next_run.isoformat() if job.next_run else None,
        )

        return job

    def unregister(self, job_id: str) -> None:
        """Unregister a job."""
        self._jobs.pop(job_id, None)
        self._handlers.pop(job_id, None)

    def pause(self, job_id: str) -> None:
        """Pause a job."""
        if job_id in self._jobs:
            self._jobs[job_id].status = JobStatus.PAUSED
            self._jobs[job_id].enabled = False

    def resume(self, job_id: str) -> None:
        """Resume a paused job."""
        if job_id in self._jobs:
            self._jobs[job_id].status = JobStatus.PENDING
            self._jobs[job_id].enabled = True
            self._update_next_run(job_id)

    def _update_next_run(self, job_id: str) -> None:
        """Update the next run time for a job."""
        job = self._jobs.get(job_id)
        if not job:
            return

        if job.cron:
            cron_expr = CronExpression(job.cron)
            job.next_run = cron_expr.next_run()
        elif job.interval_seconds:
            job.next_run = datetime.now(UTC) + timedelta(seconds=job.interval_seconds)

    async def _execute_job(self, job_id: str) -> JobExecution:
        """Execute a single job."""
        job = self._jobs[job_id]
        handler = self._handlers[job_id]

        execution = JobExecution(
            id=f"{job_id}_{datetime.now(UTC).strftime('%Y%m%d_%H%M%S')}",
            job_id=job_id,
        )

        job.status = JobStatus.RUNNING
        self._running.add(job_id)

        logger.info(
            "job_started",
            job_id=job_id,
            execution_id=execution.id,
        )

        import time

        start_time = time.time()

        try:
            # Execute with timeout
            if asyncio.iscoroutinefunction(handler):
                result = await asyncio.wait_for(
                    handler(),
                    timeout=job.timeout_seconds,
                )
            else:
                result = await asyncio.wait_for(
                    asyncio.get_event_loop().run_in_executor(None, handler),
                    timeout=job.timeout_seconds,
                )

            execution.status = JobStatus.COMPLETED
            execution.result = result
            job.last_result = str(result) if result else "Success"
            job.run_count += 1

        except TimeoutError:
            execution.status = JobStatus.FAILED
            execution.error = f"Job timed out after {job.timeout_seconds}s"
            job.last_error = execution.error
            job.failure_count += 1

        except Exception as e:
            execution.status = JobStatus.FAILED
            execution.error = str(e)
            job.last_error = str(e)
            job.failure_count += 1

            logger.error(
                "job_failed",
                job_id=job_id,
                error=str(e),
            )

        finally:
            execution.completed_at = datetime.now(UTC)
            execution.duration_ms = (time.time() - start_time) * 1000

            job.last_run = execution.started_at
            job.last_duration_ms = execution.duration_ms
            job.status = JobStatus.PENDING if job.enabled else JobStatus.PAUSED

            self._running.discard(job_id)
            self._update_next_run(job_id)
            self._executions.append(execution)

            # Keep only last 1000 executions
            if len(self._executions) > 1000:
                self._executions = self._executions[-1000:]

        logger.info(
            "job_completed",
            job_id=job_id,
            status=execution.status.value,
            duration_ms=execution.duration_ms,
        )

        return execution

    async def run_now(self, job_id: str) -> JobExecution:
        """Immediately run a job regardless of schedule."""
        if job_id not in self._jobs:
            raise ValueError(f"Unknown job: {job_id}")

        if job_id in self._running:
            raise ValueError(f"Job already running: {job_id}")

        return await self._execute_job(job_id)

    async def _scheduler_loop(self) -> None:
        """Main scheduler loop."""
        logger.info("scheduler_started")

        while not self._stop_event.is_set():
            now = datetime.now(UTC)

            # Get jobs due to run
            due_jobs = []
            for job_id, job in self._jobs.items():
                if (
                    job.enabled
                    and job.status == JobStatus.PENDING
                    and job.next_run
                    and job.next_run <= now
                    and job_id not in self._running
                ):
                    due_jobs.append((job.priority.value, job_id))

            # Sort by priority (higher first)
            due_jobs.sort(reverse=True)

            # Execute jobs up to max_concurrent
            available_slots = self.max_concurrent - len(self._running)
            for _, job_id in due_jobs[:available_slots]:
                asyncio.create_task(self._execute_job(job_id))

            # Wait for next check
            try:
                await asyncio.wait_for(
                    self._stop_event.wait(),
                    timeout=self.check_interval,
                )
                break  # Stop event was set
            except TimeoutError:
                pass  # Continue checking

        logger.info("scheduler_stopped")

    async def start(self) -> None:
        """Start the scheduler."""
        if self._scheduler_task is not None:
            return

        self._stop_event.clear()
        self._scheduler_task = asyncio.create_task(self._scheduler_loop())

    async def stop(self) -> None:
        """Stop the scheduler."""
        self._stop_event.set()

        if self._scheduler_task:
            await self._scheduler_task
            self._scheduler_task = None

    def get_job(self, job_id: str) -> ScheduledJob | None:
        """Get a job by ID."""
        return self._jobs.get(job_id)

    def list_jobs(self) -> list[ScheduledJob]:
        """List all registered jobs."""
        return list(self._jobs.values())

    def get_executions(
        self,
        job_id: str | None = None,
        limit: int = 100,
    ) -> list[JobExecution]:
        """Get job execution history."""
        executions = self._executions

        if job_id:
            executions = [e for e in executions if e.job_id == job_id]

        return executions[-limit:]

    def get_stats(self) -> dict[str, Any]:
        """Get scheduler statistics."""
        total_jobs = len(self._jobs)
        enabled_jobs = sum(1 for j in self._jobs.values() if j.enabled)
        running_jobs = len(self._running)

        total_runs = sum(j.run_count for j in self._jobs.values())
        total_failures = sum(j.failure_count for j in self._jobs.values())

        return {
            "total_jobs": total_jobs,
            "enabled_jobs": enabled_jobs,
            "running_jobs": running_jobs,
            "total_runs": total_runs,
            "total_failures": total_failures,
            "failure_rate": total_failures / total_runs if total_runs > 0 else 0,
            "recent_executions": len(self._executions),
        }


def scheduled(
    cron: str | None = None,
    interval_seconds: int | None = None,
    name: str | None = None,
    priority: JobPriority = JobPriority.NORMAL,
):
    """
    Decorator to register a function as a scheduled job.

    Usage:
        @scheduled(cron="0 * * * *")  # Every hour
        async def hourly_task():
            ...

        @scheduled(interval_seconds=300)  # Every 5 minutes
        async def periodic_task():
            ...
    """

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        job_id = func.__name__
        job_name = name or func.__name__

        # Register with global scheduler
        job_scheduler.register(
            job_id=job_id,
            handler=func,
            name=job_name,
            cron=cron,
            interval_seconds=interval_seconds,
            priority=priority,
        )

        return func

    return decorator


# Global job scheduler
job_scheduler = JobScheduler()
