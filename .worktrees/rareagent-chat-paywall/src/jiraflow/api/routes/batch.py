"""
Batch processing API routes.
Endpoints for bulk ticket operations and backlog clearing.
"""

from datetime import datetime
from typing import Any

import structlog
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from jiraflow.auth.dependencies import get_current_user, require_permission
from jiraflow.batch import (
    BatchJobConfig,
    BatchProcessor,
    BatchProgress,
    BatchStatus,
    BatchTriageProcessor,
)

logger = structlog.get_logger()

router = APIRouter(prefix="/batch", tags=["Batch Operations"])


class BatchTriageRequest(BaseModel):
    """Request to start batch triage."""

    dry_run: bool = Field(default=False, description="Preview without processing")
    limit: int = Field(default=1000, ge=1, le=10000, description="Maximum tickets")
    concurrency: int = Field(default=5, ge=1, le=20, description="Parallel workers")
    filters: dict[str, Any] = Field(default_factory=dict, description="Filter criteria")
    priority_filter: list[str] | None = Field(default=None, description="Filter by priority")


class BatchTriageResponse(BaseModel):
    """Response from batch triage start."""

    job_id: str
    status: BatchStatus
    total_items: int
    message: str


class BatchJobStatusResponse(BaseModel):
    """Batch job status response."""

    job_id: str
    status: BatchStatus
    total_items: int
    processed_items: int
    successful_items: int
    failed_items: int
    skipped_items: int
    progress_percent: float
    started_at: datetime | None
    completed_at: datetime | None
    errors: list[dict[str, Any]]


# Store for active batch jobs
_batch_jobs: dict[str, BatchProgress] = {}


@router.post("/triage", response_model=BatchTriageResponse)
async def start_batch_triage(
    request: BatchTriageRequest,
    background_tasks: BackgroundTasks,
    user=Depends(get_current_user),
):
    """
    Start batch triage for backlog tickets.

    Processes unprocessed tickets through AI triage in batches.
    Returns immediately with job ID for status polling.

    **Permissions required:** `batch:triage`
    """
    await require_permission(user, "batch:triage")

    config = BatchJobConfig(
        concurrency=request.concurrency,
        dry_run=request.dry_run,
        filters=request.filters,
    )

    if request.priority_filter:
        config.filters["priority"] = {"$in": request.priority_filter}

    processor = BatchTriageProcessor(config=config)

    # Start processing in background
    async def run_batch():
        async for progress in processor.triage_backlog(
            organization_id=user.organization_id,
            filters=config.filters,
        ):
            _batch_jobs[progress.job_id] = progress

            if progress.status in (BatchStatus.COMPLETED, BatchStatus.FAILED):
                logger.info(
                    "batch_triage_complete",
                    job_id=progress.job_id,
                    status=progress.status,
                    processed=progress.processed_items,
                )

    background_tasks.add_task(run_batch)

    # Create initial progress
    initial_progress = BatchProgress(
        job_id="pending",
        status=BatchStatus.PENDING,
        total_items=0,
    )

    return BatchTriageResponse(
        job_id=initial_progress.job_id,
        status=initial_progress.status,
        total_items=initial_progress.total_items,
        message="Batch triage job started. Poll /batch/jobs/{job_id} for status.",
    )


@router.get("/jobs", response_model=list[BatchJobStatusResponse])
async def list_batch_jobs(
    status: BatchStatus | None = Query(None, description="Filter by status"),
    limit: int = Query(20, ge=1, le=100),
    user=Depends(get_current_user),
):
    """
    List batch jobs for the organization.

    Returns recent batch jobs with their current status.
    """
    jobs = list(_batch_jobs.values())

    if status:
        jobs = [j for j in jobs if j.status == status]

    jobs = sorted(jobs, key=lambda j: j.started_at or datetime.min, reverse=True)
    jobs = jobs[:limit]

    return [
        BatchJobStatusResponse(
            job_id=j.job_id,
            status=j.status,
            total_items=j.total_items,
            processed_items=j.processed_items,
            successful_items=j.successful_items,
            failed_items=j.failed_items,
            skipped_items=j.skipped_items,
            progress_percent=j.progress_percent,
            started_at=j.started_at,
            completed_at=j.completed_at,
            errors=j.errors[:10],  # Limit errors returned
        )
        for j in jobs
    ]


@router.get("/jobs/{job_id}", response_model=BatchJobStatusResponse)
async def get_batch_job_status(
    job_id: str,
    user=Depends(get_current_user),
):
    """
    Get status of a specific batch job.

    Use this endpoint to poll for job progress.
    """
    progress = _batch_jobs.get(job_id)

    if not progress:
        raise HTTPException(status_code=404, detail="Job not found")

    return BatchJobStatusResponse(
        job_id=progress.job_id,
        status=progress.status,
        total_items=progress.total_items,
        processed_items=progress.processed_items,
        successful_items=progress.successful_items,
        failed_items=progress.failed_items,
        skipped_items=progress.skipped_items,
        progress_percent=progress.progress_percent,
        started_at=progress.started_at,
        completed_at=progress.completed_at,
        errors=progress.errors,
    )


@router.post("/jobs/{job_id}/pause")
async def pause_batch_job(
    job_id: str,
    user=Depends(get_current_user),
):
    """Pause a running batch job."""
    processor = BatchProcessor()
    success = await processor.pause_job(job_id)

    if not success:
        raise HTTPException(status_code=404, detail="Job not found or cannot be paused")

    return {"message": "Job paused", "job_id": job_id}


@router.post("/jobs/{job_id}/resume")
async def resume_batch_job(
    job_id: str,
    user=Depends(get_current_user),
):
    """Resume a paused batch job."""
    processor = BatchProcessor()
    success = await processor.resume_job(job_id)

    if not success:
        raise HTTPException(status_code=404, detail="Job not found or cannot be resumed")

    return {"message": "Job resumed", "job_id": job_id}


@router.post("/jobs/{job_id}/cancel")
async def cancel_batch_job(
    job_id: str,
    user=Depends(get_current_user),
):
    """Cancel a running batch job."""
    processor = BatchProcessor()
    success = await processor.cancel_job(job_id)

    if not success:
        raise HTTPException(status_code=404, detail="Job not found or cannot be cancelled")

    return {"message": "Job cancelled", "job_id": job_id}
