"""
Ticket Management Endpoints
View, filter, and manage tickets from connected Jira instances.
"""

from datetime import UTC, datetime
from enum import Enum
from typing import Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from jiraflow.auth.dependencies import AuthContext, require_permission
from jiraflow.auth.models import Permission
from jiraflow.core.database import get_session
from jiraflow.core.models import TicketModel

router = APIRouter()


class TicketStatus(str, Enum):
    """Internal ticket processing status."""

    PENDING = "pending"
    TRIAGING = "triaging"
    QUEUED = "queued"
    IN_PROGRESS = "in_progress"
    PR_CREATED = "pr_created"
    REVIEW = "review"
    MERGED = "merged"
    CLOSED = "closed"
    FAILED = "failed"
    SKIPPED = "skipped"


class TicketResponse(BaseModel):
    """Ticket response."""

    id: str
    external_id: str  # Jira issue key
    source: str  # Integration ID
    title: str
    description: str | None = None
    status: str
    jira_status: str | None = None
    priority: str | None = None
    labels: list[str] = Field(default_factory=list)

    # Triage
    triage_score: int | None = None
    triage_recommendation: str | None = None

    # Assignment
    assignee: str | None = None
    reporter: str | None = None

    # Agent run
    agent_run_id: str | None = None
    pr_url: str | None = None

    # Timestamps
    created_at: datetime
    updated_at: datetime
    synced_at: datetime | None = None


class TicketListResponse(BaseModel):
    """Paginated ticket list response."""

    tickets: list[TicketResponse]
    total: int
    page: int
    page_size: int
    has_more: bool


class TicketDetailResponse(TicketResponse):
    """Detailed ticket response with full context."""

    description_full: str | None = None
    comments: list[dict[str, Any]] = Field(default_factory=list)
    attachments: list[dict[str, Any]] = Field(default_factory=list)
    history: list[dict[str, Any]] = Field(default_factory=list)
    triage_details: dict[str, Any] | None = None


class TicketCreateRequest(BaseModel):
    """Request to create a new ticket."""

    title: str
    description: str | None = None
    priority: str = "medium"  # low, medium, high, critical
    source: str = "manual"  # manual, github, jira
    github_repo: str | None = None  # For GitHub issues
    issue_type: str = "task"  # task, bug, feature, improvement
    labels: list[str] = Field(default_factory=list)
    target_files: list[str] = Field(default_factory=list)  # Files to analyze/modify
    auto_triage: bool = True  # Whether to auto-triage the ticket


class DispatchRequest(BaseModel):
    """Dispatch ticket to AI agent request."""

    force: bool = False  # Skip triage check
    priority: Literal["low", "normal", "medium", "high", "critical"] = "normal"
    task_type: Literal[
        "fix_bug",
        "implement_feature",
        "refactor",
        "write_tests",
        "analyze",
        "documentation",
    ] = "fix_bug"
    agent_config: dict[str, Any] | None = None
    github_token: str | None = None  # Optional GitHub PAT for testing
    repository_url: str | None = None  # Override repository URL


class DispatchResponse(BaseModel):
    """Dispatch response."""

    run_id: str
    ticket_id: str
    status: str
    queued_at: str
    estimated_start: str | None = None


# Endpoints


@router.get("", response_model=TicketListResponse)
async def list_tickets(
    org_id: UUID | None = None,
    status: TicketStatus | None = None,
    project: str | None = None,
    search: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    sort_by: str = "updated_at",
    sort_order: str = "desc",
    ctx: AuthContext = Depends(require_permission(Permission.TICKET_READ)),
    session: AsyncSession = Depends(get_session),
) -> TicketListResponse:
    """
    List tickets with filtering and pagination.
    """
    # Use org_id from param or context
    effective_org_id = org_id or ctx.org_id
    if not effective_org_id:
        raise HTTPException(status_code=400, detail="Organization ID required")

    # Build query
    query = select(TicketModel).where(TicketModel.organization_id == effective_org_id)

    if status:
        query = query.where(TicketModel.status == status.value)

    if project:
        query = query.where(TicketModel.project_key == project)

    if search:
        # Simple search on summary or key
        query = query.where(
            (TicketModel.summary.ilike(f"%{search}%")) | (TicketModel.jira_key.ilike(f"%{search}%"))
        )

    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await session.execute(count_query)
    total = total_result.scalar_one()

    # Pagination
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)

    # Sorting
    if sort_order == "desc":
        query = query.order_by(getattr(TicketModel, sort_by).desc())
    else:
        query = query.order_by(getattr(TicketModel, sort_by).asc())

    result = await session.execute(query)
    tickets = result.scalars().all()

    return TicketListResponse(
        tickets=[
            TicketResponse(
                id=str(t.id),
                external_id=t.jira_key,
                source="jira",  # Simplified
                title=t.summary,
                description=t.description,
                status=t.status or "pending",
                priority=t.priority,
                triage_score=t.triage_score,
                triage_recommendation=t.triage_recommendation,
                created_at=t.created_at,
                updated_at=t.updated_at,
            )
            for t in tickets
        ],
        total=total,
        page=page,
        page_size=page_size,
        has_more=(offset + len(tickets)) < total,
    )


@router.get("/{ticket_id}", response_model=TicketDetailResponse)
async def get_ticket(
    ticket_id: UUID,
    ctx: AuthContext = Depends(require_permission(Permission.TICKET_READ)),
    session: AsyncSession = Depends(get_session),
) -> TicketDetailResponse:
    """
    Get full ticket details including history.
    """
    result = await session.execute(select(TicketModel).where(TicketModel.id == ticket_id))
    ticket = result.scalars().first()

    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    return TicketDetailResponse(
        id=str(ticket.id),
        external_id=ticket.jira_key,
        source="jira",
        title=ticket.summary,
        description=ticket.description,
        description_full=ticket.description,  # Assuming description is full
        status=ticket.status or "pending",
        priority=ticket.priority,
        triage_score=ticket.triage_score,
        triage_recommendation=ticket.triage_recommendation,
        triage_details=ticket.triage_result,
        created_at=ticket.created_at,
        updated_at=ticket.updated_at,
        synced_at=ticket.jira_updated_at,  # Approximate sync time
    )


@router.post("", response_model=TicketResponse)
async def create_ticket(
    request: TicketCreateRequest,
    org_id: UUID | None = None,
    ctx: AuthContext = Depends(require_permission(Permission.TICKET_READ)),
    session: AsyncSession = Depends(get_session),
) -> TicketResponse:
    """
    Create a new ticket manually or from GitHub.
    """
    from uuid import uuid4

    # Use org_id from param or context
    effective_org_id = org_id or ctx.org_id
    if not effective_org_id:
        raise HTTPException(status_code=400, detail="Organization ID required")

    # Generate a ticket key
    # For manual tickets, use a simple counter-based key
    # In production, this would query the last ticket number
    ticket_key = f"MANUAL-{uuid4().hex[:6].upper()}"
    project_key = "MANUAL"

    if request.source == "github" and request.github_repo:
        # Extract project key from repo name
        parts = request.github_repo.split("/")
        if len(parts) >= 2:
            project_key = parts[-1].upper()[:10]
            ticket_key = f"GH-{uuid4().hex[:6].upper()}"

    # Create the ticket in database (let model defaults handle timestamps)
    ticket = TicketModel(
        id=uuid4(),
        organization_id=effective_org_id,
        jira_key=ticket_key,
        jira_id=None,
        project_key=project_key,
        summary=request.title,
        description=request.description,
        issue_type=request.issue_type,
        status="pending",
        priority=request.priority,
        triage_score=None,
        triage_recommendation=None,
        automation_ready=False,
    )

    session.add(ticket)
    await session.commit()
    await session.refresh(ticket)

    return TicketResponse(
        id=str(ticket.id),
        external_id=ticket.jira_key,
        source=request.source,
        title=ticket.summary,
        description=ticket.description,
        status=ticket.status or "pending",
        priority=ticket.priority,
        labels=request.labels,
        created_at=ticket.created_at,
        updated_at=ticket.updated_at,
    )


@router.post("/{ticket_id}/sync")
async def sync_ticket(
    ticket_id: UUID,
    ctx: AuthContext = Depends(require_permission(Permission.TICKET_READ)),
) -> TicketDetailResponse:
    """
    Force sync ticket from Jira.
    """
    # TODO: Fetch latest from Jira
    # TODO: Update local record
    now = datetime.now(UTC)

    return TicketDetailResponse(
        id=str(ticket_id),
        external_id="PROJ-123",
        source="integration-id",
        title="Example Ticket",
        status=TicketStatus.PENDING.value,
        created_at=now,
        updated_at=now,
        synced_at=now,
    )


@router.post("/{ticket_id}/dispatch", response_model=DispatchResponse)
async def dispatch_ticket(
    ticket_id: UUID,
    request: DispatchRequest,
    ctx: AuthContext = Depends(require_permission(Permission.TICKET_DISPATCH)),
    session: AsyncSession = Depends(get_session),
) -> DispatchResponse:
    """
    Dispatch ticket to AI agent for processing.

    This creates an AgentTask and submits it to the orchestrator queue.
    The agent will analyze the ticket, make code changes, and create a PR.
    """
    from jiraflow.agents.orchestrator import orchestrator
    from jiraflow.agents.task import AgentTask, TaskPriority, TaskType

    # Fetch the ticket
    result = await session.execute(select(TicketModel).where(TicketModel.id == ticket_id))
    ticket = result.scalars().first()

    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")

    # Check triage score unless force is set
    if not request.force and ticket.triage_score is not None:
        if ticket.triage_score < 50:
            raise HTTPException(
                status_code=400,
                detail=f"Ticket triage score ({ticket.triage_score}) is below threshold. Use force=true to override.",
            )

    # Map priority
    priority_map = {
        "low": TaskPriority.LOW,
        "normal": TaskPriority.MEDIUM,
        "medium": TaskPriority.MEDIUM,
        "high": TaskPriority.HIGH,
        "critical": TaskPriority.CRITICAL,
    }
    task_priority = priority_map[request.priority]

    # Map task type
    task_type_map = {
        "fix_bug": TaskType.FIX_BUG,
        "implement_feature": TaskType.IMPLEMENT_FEATURE,
        "refactor": TaskType.REFACTOR,
        "write_tests": TaskType.WRITE_TESTS,
        "analyze": TaskType.ANALYZE,
        "documentation": TaskType.DOCUMENTATION,
    }
    task_type = task_type_map[request.task_type]

    # Build context for the agent
    context: dict[str, Any] = {
        "ticket_priority": ticket.priority,
        "issue_type": ticket.issue_type,
    }

    # Add triage results if available
    if ticket.triage_result:
        context["triage_result"] = ticket.triage_result
        if ticket.triage_result.get("suggested_approach"):
            context["suggested_approach"] = ticket.triage_result["suggested_approach"]

    # Add GitHub token if provided (for testing without GitHub App)
    if request.github_token:
        context["github_token"] = request.github_token

    # Determine repository URL
    repository_url = request.repository_url
    if not repository_url:
        # Try to get from organization's GitHub integration
        # For now, use a placeholder that requires configuration
        repository_url = "https://github.com/owner/repo"  # Must be configured

    # Create the agent task
    task = AgentTask(
        organization_id=ticket.organization_id,
        ticket_id=ticket.jira_key,
        task_type=task_type,
        priority=task_priority,
        title=ticket.summary,
        description=ticket.description or "",
        instructions=f"Analyze and resolve this {ticket.issue_type}: {ticket.summary}",
        context=context,
        repository_url=repository_url,
        created_by=ctx.user_id,
    )

    # Submit to orchestrator
    try:
        submitted_task = await orchestrator.submit_task(task)

        # Update ticket status
        ticket.status = "in_progress"
        await session.commit()

        return DispatchResponse(
            run_id=str(submitted_task.id),
            ticket_id=str(ticket_id),
            status="queued",
            queued_at=datetime.now(UTC).isoformat(),
        )
    except RuntimeError as e:
        raise HTTPException(status_code=429, detail=str(e))


@router.post("/{ticket_id}/skip")
async def skip_ticket(
    ticket_id: UUID,
    reason: str,
    ctx: AuthContext = Depends(require_permission(Permission.TICKET_DISPATCH)),
) -> dict[str, str]:
    """
    Skip ticket from automation.
    """
    # TODO: Mark ticket as skipped with reason

    return {"message": "Ticket skipped", "reason": reason}


@router.post("/{ticket_id}/approve")
async def approve_ticket_changes(
    ticket_id: UUID,
    ctx: AuthContext = Depends(require_permission(Permission.TICKET_APPROVE)),
) -> dict[str, str]:
    """
    Approve AI-generated changes for a ticket.

    Used in human-review workflow.
    """
    # TODO: Approve changes
    # TODO: Merge PR if applicable

    return {"message": "Changes approved"}


@router.post("/{ticket_id}/reject")
async def reject_ticket_changes(
    ticket_id: UUID,
    reason: str,
    ctx: AuthContext = Depends(require_permission(Permission.TICKET_APPROVE)),
) -> dict[str, str]:
    """
    Reject AI-generated changes for a ticket.
    """
    # TODO: Close PR
    # TODO: Update ticket status

    return {"message": "Changes rejected", "reason": reason}


# Agent Runs


@router.get("/{ticket_id}/runs")
async def list_ticket_runs(
    ticket_id: UUID,
    ctx: AuthContext = Depends(require_permission(Permission.RUN_READ)),
) -> list[dict[str, Any]]:
    """
    List all agent runs for a ticket.
    """
    # TODO: Fetch runs

    return []


@router.get("/{ticket_id}/runs/{run_id}")
async def get_run_details(
    ticket_id: UUID,
    run_id: UUID,
    ctx: AuthContext = Depends(require_permission(Permission.RUN_READ)),
) -> dict[str, Any]:
    """
    Get detailed run information including logs.
    """
    # TODO: Fetch run with logs

    return {
        "id": str(run_id),
        "ticket_id": str(ticket_id),
        "status": "completed",
        "started_at": datetime.now(UTC).isoformat(),
        "completed_at": datetime.now(UTC).isoformat(),
        "logs": [],
        "artifacts": [],
    }


@router.get("/{ticket_id}/runs/{run_id}/logs")
async def get_run_logs(
    ticket_id: UUID,
    run_id: UUID,
    ctx: AuthContext = Depends(require_permission(Permission.RUN_READ)),
) -> dict[str, Any]:
    """
    Get streaming logs for an agent run.
    """
    # TODO: Fetch logs (or stream)

    return {
        "logs": [],
        "is_complete": True,
    }


@router.post("/{ticket_id}/runs/{run_id}/cancel")
async def cancel_run(
    ticket_id: UUID,
    run_id: UUID,
    ctx: AuthContext = Depends(require_permission(Permission.RUN_CANCEL)),
) -> dict[str, str]:
    """
    Cancel a running agent execution.
    """
    # TODO: Cancel run

    return {"message": "Run cancelled"}


@router.post("/{ticket_id}/runs/{run_id}/retry")
async def retry_run(
    ticket_id: UUID,
    run_id: UUID,
    ctx: AuthContext = Depends(require_permission(Permission.RUN_RETRY)),
) -> DispatchResponse:
    """
    Retry a failed agent run.
    """
    # TODO: Create new run based on previous

    return DispatchResponse(
        run_id="new-run-id",
        ticket_id=str(ticket_id),
        status="queued",
        queued_at=datetime.now(UTC).isoformat(),
    )
