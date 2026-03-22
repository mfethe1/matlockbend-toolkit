"""
Batch processing module for bulk ticket operations.
Enables efficient processing of backlog tickets at scale.
"""

import asyncio
from collections.abc import AsyncGenerator, Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import Enum
from typing import Any, TypeVar
from uuid import uuid4

import structlog
from pydantic import BaseModel, Field

from jiraflow.core.cache import cache
from jiraflow.triage.engine import TriageEngine, TriageResult

logger = structlog.get_logger()

T = TypeVar("T")


class BatchStatus(str, Enum):
    """Batch job status."""

    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class BatchJobConfig(BaseModel):
    """Configuration for batch processing job."""

    # Concurrency settings
    concurrency: int = Field(default=5, ge=1, le=50)

    # Rate limiting
    rate_limit_per_minute: int = Field(default=60, ge=1, le=1000)

    # Error handling
    max_errors: int = Field(default=10)
    stop_on_error: bool = Field(default=False)

    # Progress settings
    checkpoint_interval: int = Field(default=100)  # Save progress every N items

    # Filtering
    filters: dict[str, Any] = Field(default_factory=dict)

    # Batch size for DB queries
    batch_size: int = Field(default=100, ge=10, le=1000)

    # Dry run mode
    dry_run: bool = Field(default=False)


class BatchProgress(BaseModel):
    """Progress tracking for batch job."""

    job_id: str
    status: BatchStatus = BatchStatus.PENDING
    total_items: int = 0
    processed_items: int = 0
    successful_items: int = 0
    failed_items: int = 0
    skipped_items: int = 0

    started_at: datetime | None = None
    completed_at: datetime | None = None
    last_checkpoint_at: datetime | None = None

    current_item_id: str | None = None
    errors: list[dict[str, Any]] = Field(default_factory=list)

    @property
    def progress_percent(self) -> float:
        if self.total_items == 0:
            return 0.0
        return (self.processed_items / self.total_items) * 100

    @property
    def elapsed_seconds(self) -> float:
        if not self.started_at:
            return 0.0
        end = self.completed_at or datetime.now(UTC)
        return (end - self.started_at).total_seconds()

    @property
    def items_per_second(self) -> float:
        elapsed = self.elapsed_seconds
        if elapsed == 0:
            return 0.0
        return self.processed_items / elapsed

    @property
    def estimated_remaining_seconds(self) -> float:
        ips = self.items_per_second
        if ips == 0:
            return 0.0
        remaining = self.total_items - self.processed_items
        return remaining / ips


@dataclass
class BatchItem:
    """Individual item in a batch."""

    id: str
    data: dict[str, Any]
    result: Any | None = None
    error: str | None = None
    processed_at: datetime | None = None


class BatchProcessor:
    """
    High-performance batch processor for ticket operations.

    Features:
    - Configurable concurrency
    - Rate limiting
    - Progress checkpointing
    - Error handling with retry
    - Pause/resume support
    - Dry run mode

    Usage:
        processor = BatchProcessor(config)

        async for progress in processor.process_tickets(
            organization_id="org-123",
            operation=triage_ticket
        ):
            print(f"Progress: {progress.progress_percent:.1f}%")
    """

    def __init__(self, config: BatchJobConfig | None = None):
        self.config = config or BatchJobConfig()
        self._jobs: dict[str, BatchProgress] = {}
        self._pause_events: dict[str, asyncio.Event] = {}
        self._cancel_flags: dict[str, bool] = {}
        self._rate_limiter: dict[str, float] = {}

    async def process_tickets(
        self,
        organization_id: str,
        operation: Callable[[str, dict[str, Any]], Any],
        job_id: str | None = None,
    ) -> AsyncGenerator[BatchProgress, None]:
        """
        Process tickets in batch.

        Args:
            organization_id: Organization ID
            operation: Async function to apply to each ticket
            job_id: Optional job ID for resuming

        Yields:
            BatchProgress updates
        """
        job_id = job_id or str(uuid4())

        # Initialize job
        progress = BatchProgress(job_id=job_id)
        self._jobs[job_id] = progress
        self._pause_events[job_id] = asyncio.Event()
        self._pause_events[job_id].set()  # Not paused initially
        self._cancel_flags[job_id] = False

        try:
            # Get total count
            progress.total_items = await self._count_tickets(organization_id, self.config.filters)
            progress.status = BatchStatus.RUNNING
            progress.started_at = datetime.now(UTC)
            yield progress

            # Process in batches
            semaphore = asyncio.Semaphore(self.config.concurrency)
            error_count = 0

            async for batch in self._fetch_tickets(
                organization_id, self.config.filters, self.config.batch_size
            ):
                # Check for cancellation
                if self._cancel_flags.get(job_id):
                    progress.status = BatchStatus.CANCELLED
                    break

                # Wait if paused
                await self._pause_events[job_id].wait()

                # Process batch concurrently
                tasks = []
                for item in batch:
                    tasks.append(self._process_item(item, operation, semaphore, job_id))

                results = await asyncio.gather(*tasks, return_exceptions=True)

                for item, result in zip(batch, results, strict=False):
                    progress.processed_items += 1
                    progress.current_item_id = item.id

                    if isinstance(result, Exception):
                        progress.failed_items += 1
                        error_count += 1
                        progress.errors.append(
                            {
                                "item_id": item.id,
                                "error": str(result),
                                "timestamp": datetime.now(UTC).isoformat(),
                            }
                        )

                        if self.config.stop_on_error:
                            progress.status = BatchStatus.FAILED
                            break

                        if error_count >= self.config.max_errors:
                            logger.warning("batch_max_errors_reached", job_id=job_id)
                            progress.status = BatchStatus.FAILED
                            break
                    elif result is None:
                        progress.skipped_items += 1
                    else:
                        progress.successful_items += 1

                # Checkpoint
                if progress.processed_items % self.config.checkpoint_interval == 0:
                    progress.last_checkpoint_at = datetime.now(UTC)
                    await self._save_checkpoint(progress)
                    yield progress

                if progress.status in (BatchStatus.FAILED, BatchStatus.CANCELLED):
                    break

            # Mark complete
            if progress.status == BatchStatus.RUNNING:
                progress.status = BatchStatus.COMPLETED
            progress.completed_at = datetime.now(UTC)
            await self._save_checkpoint(progress)
            yield progress

        except Exception as e:
            logger.error("batch_processing_error", job_id=job_id, error=str(e))
            progress.status = BatchStatus.FAILED
            progress.errors.append(
                {
                    "error": str(e),
                    "timestamp": datetime.now(UTC).isoformat(),
                }
            )
            yield progress

        finally:
            # Cleanup
            self._pause_events.pop(job_id, None)
            self._cancel_flags.pop(job_id, None)

    async def _process_item(
        self,
        item: BatchItem,
        operation: Callable,
        semaphore: asyncio.Semaphore,
        job_id: str,
    ) -> Any:
        """Process a single item with rate limiting."""
        async with semaphore:
            # Rate limiting
            await self._apply_rate_limit(job_id)

            if self.config.dry_run:
                logger.info("batch_dry_run", item_id=item.id)
                return {"dry_run": True, "item_id": item.id}

            try:
                result = await operation(item.id, item.data)
                item.result = result
                item.processed_at = datetime.now(UTC)
                return result
            except Exception as e:
                item.error = str(e)
                raise

    async def _apply_rate_limit(self, job_id: str) -> None:
        """Apply rate limiting."""
        if self.config.rate_limit_per_minute <= 0:
            return

        interval = 60.0 / self.config.rate_limit_per_minute
        last_call = self._rate_limiter.get(job_id, 0)
        now = asyncio.get_event_loop().time()

        if last_call > 0:
            wait_time = interval - (now - last_call)
            if wait_time > 0:
                await asyncio.sleep(wait_time)

        self._rate_limiter[job_id] = asyncio.get_event_loop().time()

    async def _count_tickets(
        self,
        organization_id: str,
        filters: dict[str, Any],
    ) -> int:
        """Count tickets matching filters."""
        # In production, query database
        # For now, return mock count
        return 100

    async def _fetch_tickets(
        self,
        organization_id: str,
        filters: dict[str, Any],
        batch_size: int,
    ) -> AsyncGenerator[list[BatchItem], None]:
        """Fetch tickets in batches."""
        # In production, paginate through database
        # For now, yield mock batches
        offset = 0
        while offset < 100:
            batch = [
                BatchItem(
                    id=f"TICKET-{offset + i}",
                    data={
                        "summary": f"Test ticket {offset + i}",
                        "description": "Description",
                    },
                )
                for i in range(min(batch_size, 100 - offset))
            ]
            if not batch:
                break
            yield batch
            offset += batch_size

    async def _save_checkpoint(self, progress: BatchProgress) -> None:
        """Save progress checkpoint to cache."""
        await cache.set(
            f"batch:checkpoint:{progress.job_id}",
            progress.model_dump(mode="json"),
            ttl=86400 * 7,  # 7 days
        )

    async def get_job_status(self, job_id: str) -> BatchProgress | None:
        """Get job status."""
        if job_id in self._jobs:
            return self._jobs[job_id]

        # Check cache for checkpoint
        data = await cache.get(f"batch:checkpoint:{job_id}")
        if data:
            return BatchProgress(**data)
        return None

    async def pause_job(self, job_id: str) -> bool:
        """Pause a running job."""
        if job_id not in self._pause_events:
            return False

        self._pause_events[job_id].clear()
        if job_id in self._jobs:
            self._jobs[job_id].status = BatchStatus.PAUSED
        return True

    async def resume_job(self, job_id: str) -> bool:
        """Resume a paused job."""
        if job_id not in self._pause_events:
            return False

        self._pause_events[job_id].set()
        if job_id in self._jobs:
            self._jobs[job_id].status = BatchStatus.RUNNING
        return True

    async def cancel_job(self, job_id: str) -> bool:
        """Cancel a running job."""
        if job_id not in self._cancel_flags:
            return False

        self._cancel_flags[job_id] = True
        # Also resume if paused to allow clean exit
        if job_id in self._pause_events:
            self._pause_events[job_id].set()
        return True


class BatchTriageProcessor:
    """
    Specialized batch processor for AI triage operations.

    Usage:
        processor = BatchTriageProcessor()

        async for progress in processor.triage_backlog("org-123"):
            print(f"Triaged {progress.successful_items} tickets")
    """

    def __init__(
        self,
        config: BatchJobConfig | None = None,
        triage_engine: TriageEngine | None = None,
    ):
        self.config = config or BatchJobConfig(
            concurrency=3,  # Lower for AI operations
            rate_limit_per_minute=30,
        )
        self.processor = BatchProcessor(self.config)
        self.triage_engine = triage_engine

    async def triage_backlog(
        self,
        organization_id: str,
        filters: dict[str, Any] | None = None,
    ) -> AsyncGenerator[BatchProgress, None]:
        """
        Triage all unprocessed tickets in backlog.

        Args:
            organization_id: Organization ID
            filters: Additional filters for ticket selection

        Yields:
            BatchProgress updates
        """
        # Merge filters
        base_filters = {
            "triaged": False,
            "status": ["open", "todo", "backlog"],
        }
        if filters:
            base_filters.update(filters)

        self.config.filters = base_filters

        async def triage_operation(ticket_id: str, data: dict[str, Any]) -> TriageResult | None:
            if not self.triage_engine:
                logger.warning("no_triage_engine")
                return None

            result = await self.triage_engine.triage(
                ticket_id=ticket_id,
                summary=data.get("summary", ""),
                description=data.get("description", ""),
            )

            logger.info(
                "batch_ticket_triaged",
                ticket_id=ticket_id,
                score=result.overall_score,
            )

            return result

        async for progress in self.processor.process_tickets(
            organization_id=organization_id,
            operation=triage_operation,
        ):
            yield progress


class BatchAssignmentProcessor:
    """
    Batch processor for auto-assigning tickets.
    """

    def __init__(self, config: BatchJobConfig | None = None):
        self.config = config or BatchJobConfig(concurrency=10)
        self.processor = BatchProcessor(self.config)

    async def auto_assign_backlog(
        self,
        organization_id: str,
        assignment_rules: dict[str, Any] | None = None,
    ) -> AsyncGenerator[BatchProgress, None]:
        """
        Auto-assign unassigned tickets based on rules.
        """
        self.config.filters = {"assignee": None}

        async def assign_operation(ticket_id: str, data: dict[str, Any]) -> dict[str, Any]:
            # In production, implement assignment logic
            assignee = self._determine_assignee(data, assignment_rules)

            return {
                "ticket_id": ticket_id,
                "assigned_to": assignee,
            }

        async for progress in self.processor.process_tickets(
            organization_id=organization_id,
            operation=assign_operation,
        ):
            yield progress

    def _determine_assignee(
        self,
        ticket_data: dict[str, Any],
        rules: dict[str, Any] | None,
    ) -> str:
        """Determine assignee based on rules."""
        # Simple round-robin or rule-based assignment
        # In production, implement sophisticated routing
        return "auto-assigned-user"
