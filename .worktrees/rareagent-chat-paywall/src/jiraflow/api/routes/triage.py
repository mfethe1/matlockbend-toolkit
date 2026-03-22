"""
AI Triage Endpoints
Ticket analysis, scoring, and routing recommendations.
"""

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from jiraflow.auth.dependencies import AuthContext, require_permission
from jiraflow.auth.models import Permission
from jiraflow.billing.limits import CheckLimit
from jiraflow.billing.usage import UsageType, get_usage_tracker
from jiraflow.core.database import get_session
from jiraflow.core.models import OrganizationModel, TicketModel, TriageFeedbackModel
from jiraflow.triage.engine import TicketInput, TriageEngine
from jiraflow.triage.models import (
    ComplexityLevel,
    RiskLevel,
    TicketCategory,
    TriageConfig,
    TriageRecommendation,
)

router = APIRouter()


# Request/Response Models


class TriageRequest(BaseModel):
    """Manual triage request for a ticket."""

    ticket_id: str
    project_key: str
    title: str
    description: str
    issue_type: str = "Task"
    priority: str | None = None
    labels: list[str] = Field(default_factory=list)
    components: list[str] = Field(default_factory=list)
    comments: list[dict[str, Any]] = Field(default_factory=list)


class TriageResponse(BaseModel):
    """Triage result response."""

    id: str
    ticket_id: str
    overall_score: int
    recommendation: TriageRecommendation
    confidence: float
    risk_level: RiskLevel

    # Analysis summary
    category: TicketCategory
    complexity: ComplexityLevel
    problem_summary: str

    # Automation
    automation_ready: bool
    automation_blockers: list[str]

    # Next steps
    next_steps: list[str]
    questions_for_requester: list[str]

    # Metadata
    processing_time_ms: int
    created_at: str


class BatchTriageRequest(BaseModel):
    """Batch triage request."""

    tickets: list[TriageRequest]


class BatchTriageResponse(BaseModel):
    """Batch triage response."""

    results: list[TriageResponse]
    total: int
    successful: int
    failed: int


class TriageConfigResponse(BaseModel):
    """Triage configuration response."""

    # Weights
    weight_description_quality: float
    weight_acceptance_criteria: float
    weight_code_localization: float
    weight_complexity: float
    weight_historical: float

    # Thresholds
    auto_threshold: int
    review_threshold: int
    assist_threshold: int

    # Risk tolerance
    max_auto_risk: RiskLevel
    max_review_risk: RiskLevel

    # Complexity limits
    max_auto_complexity: ComplexityLevel
    max_review_complexity: ComplexityLevel

    # Categories
    excluded_categories: list[TicketCategory]
    require_review_categories: list[TicketCategory]


class TriageConfigUpdateRequest(BaseModel):
    """Triage configuration update request."""

    weight_description_quality: float | None = None
    weight_acceptance_criteria: float | None = None
    weight_code_localization: float | None = None
    weight_complexity: float | None = None
    weight_historical: float | None = None

    auto_threshold: int | None = None
    review_threshold: int | None = None
    assist_threshold: int | None = None

    max_auto_risk: RiskLevel | None = None
    max_review_risk: RiskLevel | None = None

    max_auto_complexity: ComplexityLevel | None = None
    max_review_complexity: ComplexityLevel | None = None

    excluded_categories: list[TicketCategory] | None = None
    require_review_categories: list[TicketCategory] | None = None


# Endpoints


@router.post("/analyze", response_model=TriageResponse)
async def analyze_ticket(
    request: TriageRequest,
    ctx: AuthContext = Depends(require_permission(Permission.TICKET_TRIAGE)),
    session: AsyncSession = Depends(get_session),
    _limit: None = Depends(CheckLimit(UsageType.TICKETS, quantity=1)),
) -> TriageResponse:
    """
    Analyze a ticket and get triage recommendation.

    Returns scoring breakdown and automation readiness.
    """
    if not ctx.organization:
        raise ValueError("Organization context required")

    # Create engine with org config
    engine = TriageEngine()

    # Convert to TicketInput
    ticket_input = TicketInput(
        ticket_id=request.ticket_id,
        project_key=request.project_key,
        title=request.title,
        description=request.description,
        issue_type=request.issue_type,
        priority=request.priority,
        labels=request.labels,
        components=request.components,
        comments=request.comments,
    )

    # Run triage
    result = await engine.triage(
        ticket=ticket_input,
        organization_id=ctx.organization.id,
    )

    # Record usage
    await get_usage_tracker(session).record_usage(
        organization_id=ctx.organization.id,
        usage_type=UsageType.TICKETS,
        quantity=1,
        metadata={"ticket_id": result.ticket_id, "source": "api"},
    )

    return TriageResponse(
        id=str(result.id),
        ticket_id=result.ticket_id,
        overall_score=result.overall_score,
        recommendation=result.recommendation,
        confidence=result.confidence,
        risk_level=result.risk_level,
        category=result.analysis.category,
        complexity=result.analysis.complexity,
        problem_summary=result.analysis.problem_summary,
        automation_ready=result.automation_ready,
        automation_blockers=result.automation_blockers,
        next_steps=result.next_steps,
        questions_for_requester=result.questions_for_requester,
        processing_time_ms=result.processing_time_ms,
        created_at=result.created_at.isoformat(),
    )


@router.post("/analyze/batch", response_model=BatchTriageResponse)
async def analyze_tickets_batch(
    request: BatchTriageRequest,
    ctx: AuthContext = Depends(require_permission(Permission.TICKET_TRIAGE)),
    session: AsyncSession = Depends(get_session),
    _limit: None = Depends(CheckLimit(UsageType.TICKETS, quantity=1)),
) -> BatchTriageResponse:
    """
    Analyze multiple tickets in batch.

    More efficient for processing backlogs.
    """
    if not ctx.organization:
        raise ValueError("Organization context required")

    engine = TriageEngine()
    results = []
    failed = 0

    for ticket_request in request.tickets:
        try:
            ticket_input = TicketInput(
                ticket_id=ticket_request.ticket_id,
                project_key=ticket_request.project_key,
                title=ticket_request.title,
                description=ticket_request.description,
                issue_type=ticket_request.issue_type,
                priority=ticket_request.priority,
                labels=ticket_request.labels,
                components=ticket_request.components,
            )

            result = await engine.triage(
                ticket=ticket_input,
                organization_id=ctx.organization.id,
            )

            # Record usage per ticket
            await get_usage_tracker(session).record_usage(
                organization_id=ctx.organization.id,
                usage_type=UsageType.TICKETS,
                quantity=1,
                metadata={"ticket_id": result.ticket_id, "source": "api_batch"},
            )

            results.append(
                TriageResponse(
                    id=str(result.id),
                    ticket_id=result.ticket_id,
                    overall_score=result.overall_score,
                    recommendation=result.recommendation,
                    confidence=result.confidence,
                    risk_level=result.risk_level,
                    category=result.analysis.category,
                    complexity=result.analysis.complexity,
                    problem_summary=result.analysis.problem_summary,
                    automation_ready=result.automation_ready,
                    automation_blockers=result.automation_blockers,
                    next_steps=result.next_steps,
                    questions_for_requester=result.questions_for_requester,
                    processing_time_ms=result.processing_time_ms,
                    created_at=result.created_at.isoformat(),
                )
            )
        except Exception:
            failed += 1

    return BatchTriageResponse(
        results=results,
        total=len(request.tickets),
        successful=len(results),
        failed=failed,
    )


# Configuration


def _get_triage_config_from_settings(settings: dict) -> TriageConfigResponse:
    defaults = TriageConfig()
    triage_config = settings.get("triage_config", {})

    return TriageConfigResponse(
        weight_description_quality=triage_config.get(
            "weight_description_quality", defaults.weight_description_quality
        ),
        weight_acceptance_criteria=triage_config.get(
            "weight_acceptance_criteria", defaults.weight_acceptance_criteria
        ),
        weight_code_localization=triage_config.get(
            "weight_code_localization", defaults.weight_code_localization
        ),
        weight_complexity=triage_config.get("weight_complexity", defaults.weight_complexity),
        weight_historical=triage_config.get("weight_historical", defaults.weight_historical),
        auto_threshold=triage_config.get("auto_threshold", defaults.auto_threshold),
        review_threshold=triage_config.get("review_threshold", defaults.review_threshold),
        assist_threshold=triage_config.get("assist_threshold", defaults.assist_threshold),
        max_auto_risk=triage_config.get("max_auto_risk", defaults.max_auto_risk),
        max_review_risk=triage_config.get("max_review_risk", defaults.max_review_risk),
        max_auto_complexity=triage_config.get("max_auto_complexity", defaults.max_auto_complexity),
        max_review_complexity=triage_config.get(
            "max_review_complexity", defaults.max_review_complexity
        ),
        excluded_categories=triage_config.get("excluded_categories", defaults.excluded_categories),
        require_review_categories=triage_config.get(
            "require_review_categories", defaults.require_review_categories
        ),
    )


@router.get("/config", response_model=TriageConfigResponse)
async def get_triage_config(
    ctx: AuthContext = Depends(require_permission(Permission.SETTINGS_READ)),
    session: AsyncSession = Depends(get_session),
) -> TriageConfigResponse:
    """
    Get organization triage configuration.
    """
    if not ctx.organization:
        raise HTTPException(status_code=400, detail="Organization context required")

    result = await session.execute(
        select(OrganizationModel).where(OrganizationModel.id == ctx.organization.id)
    )
    org = result.scalar_one_or_none()

    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    return _get_triage_config_from_settings(org.settings or {})


def _validate_triage_weights(request: "TriageConfigUpdateRequest") -> None:
    """Validate that triage weights sum to 1.0 when all 5 are provided."""
    weights = []
    if request.weight_description_quality is not None:
        weights.append(request.weight_description_quality)
    if request.weight_acceptance_criteria is not None:
        weights.append(request.weight_acceptance_criteria)
    if request.weight_code_localization is not None:
        weights.append(request.weight_code_localization)
    if request.weight_complexity is not None:
        weights.append(request.weight_complexity)
    if request.weight_historical is not None:
        weights.append(request.weight_historical)

    if len(weights) == 5:
        weight_sum = sum(weights)
        if abs(weight_sum - 1.0) > 0.001:
            raise HTTPException(
                status_code=400,
                detail=f"Weights must sum to 1.0 (current sum: {weight_sum:.3f})",
            )


def _apply_config_field_updates(
    triage_config: dict[str, Any],
    request: "TriageConfigUpdateRequest",
) -> dict[str, Any]:
    """Apply field updates from request to triage config dict."""
    update_fields = [
        "weight_description_quality",
        "weight_acceptance_criteria",
        "weight_code_localization",
        "weight_complexity",
        "weight_historical",
        "auto_threshold",
        "review_threshold",
        "assist_threshold",
        "max_auto_risk",
        "max_review_risk",
        "max_auto_complexity",
        "max_review_complexity",
        "excluded_categories",
        "require_review_categories",
    ]

    for field in update_fields:
        value = getattr(request, field)
        if value is not None:
            if hasattr(value, "value"):
                triage_config[field] = value.value
            elif isinstance(value, list):
                triage_config[field] = [v.value if hasattr(v, "value") else v for v in value]
            else:
                triage_config[field] = value

    return triage_config


@router.patch("/config", response_model=TriageConfigResponse)
async def update_triage_config(
    request: TriageConfigUpdateRequest,
    ctx: AuthContext = Depends(require_permission(Permission.SETTINGS_UPDATE)),
    session: AsyncSession = Depends(get_session),
) -> TriageConfigResponse:
    """
    Update organization triage configuration.
    """
    if not ctx.organization:
        raise HTTPException(status_code=400, detail="Organization context required")

    _validate_triage_weights(request)

    result = await session.execute(
        select(OrganizationModel).where(OrganizationModel.id == ctx.organization.id)
    )
    org = result.scalar_one_or_none()

    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    settings = org.settings or {}
    triage_config = settings.get("triage_config", {})
    triage_config = _apply_config_field_updates(triage_config, request)

    settings["triage_config"] = triage_config
    org.settings = settings
    await session.commit()

    return _get_triage_config_from_settings(settings)


@router.get("/{triage_id}", response_model=dict[str, Any])
async def get_triage_result(
    triage_id: UUID,
    ctx: AuthContext = Depends(require_permission(Permission.TICKET_READ)),
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    """
    Get detailed triage result including score breakdown.
    """
    if not ctx.organization:
        raise HTTPException(status_code=400, detail="Organization context required")

    result = await session.execute(
        select(TicketModel)
        .where(TicketModel.organization_id == ctx.organization.id)
        .where(TicketModel.triage_result.isnot(None))
    )
    tickets = result.scalars().all()

    for ticket in tickets:
        triage_result = ticket.triage_result
        if triage_result and triage_result.get("id") == str(triage_id):
            return {
                "id": str(triage_id),
                "ticket_id": ticket.jira_key,
                "overall_score": ticket.triage_score,
                "score_breakdown": triage_result.get("score_breakdown", []),
                "recommendation": ticket.triage_recommendation,
                "confidence": triage_result.get("confidence"),
                "risk_level": ticket.triage_risk_level,
                "analysis": {
                    "category": ticket.triage_category,
                    "complexity": ticket.triage_complexity,
                    "problem_summary": triage_result.get("problem_summary"),
                    "technologies": triage_result.get("technologies", []),
                    "code_locations": triage_result.get("code_locations", []),
                },
                "automation_ready": ticket.automation_ready,
                "automation_blockers": ticket.automation_blockers,
                "next_steps": triage_result.get("next_steps", []),
                "questions_for_requester": triage_result.get("questions_for_requester", []),
                "processing_time_ms": triage_result.get("processing_time_ms"),
                "created_at": ticket.triaged_at.isoformat() if ticket.triaged_at else None,
                "feedback": triage_result.get("feedback"),
            }

    raise HTTPException(status_code=404, detail="Triage result not found")


class FeedbackRequest(BaseModel):
    recommendation_accurate: bool
    complexity_accurate: bool
    actual_time_hours: float | None = None
    comments: str | None = None


@router.post("/{triage_id}/feedback")
async def submit_triage_feedback(
    triage_id: UUID,
    request: FeedbackRequest,
    ctx: AuthContext = Depends(require_permission(Permission.TICKET_TRIAGE)),
    session: AsyncSession = Depends(get_session),
) -> dict[str, str]:
    """
    Submit feedback on triage accuracy.

    Used to improve triage models over time.
    """
    if not ctx.organization:
        raise HTTPException(status_code=400, detail="Organization context required")

    ticket_result = await session.execute(
        select(TicketModel)
        .where(TicketModel.organization_id == ctx.organization.id)
        .where(TicketModel.triage_result.isnot(None))
    )
    tickets = ticket_result.scalars().all()

    ticket_for_triage = None
    for ticket in tickets:
        if ticket.triage_result and ticket.triage_result.get("id") == str(triage_id):
            ticket_for_triage = ticket
            break

    if not ticket_for_triage:
        raise HTTPException(status_code=404, detail="Triage result not found")

    existing = await session.execute(
        select(TriageFeedbackModel)
        .where(TriageFeedbackModel.ticket_id == ticket_for_triage.id)
        .where(TriageFeedbackModel.triage_id == str(triage_id))
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Feedback already submitted for this triage")

    feedback = TriageFeedbackModel(
        organization_id=ctx.organization.id,
        ticket_id=ticket_for_triage.id,
        user_id=ctx.user.id if ctx.user else None,
        triage_id=str(triage_id),
        recommendation_accurate=request.recommendation_accurate,
        complexity_accurate=request.complexity_accurate,
        actual_time_hours=request.actual_time_hours,
        comments=request.comments,
    )
    session.add(feedback)

    triage_result = ticket_for_triage.triage_result or {}
    triage_result["feedback"] = {
        "recommendation_accurate": request.recommendation_accurate,
        "complexity_accurate": request.complexity_accurate,
        "actual_time_hours": request.actual_time_hours,
        "submitted_at": datetime.now(UTC).isoformat(),
    }
    ticket_for_triage.triage_result = triage_result

    await session.commit()

    return {"message": "Feedback recorded"}


# Stats


@router.get("/stats")
async def get_triage_stats(
    days: int = 30,
    ctx: AuthContext = Depends(require_permission(Permission.TICKET_READ)),
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    """
    Get triage statistics and trends.
    """
    if not ctx.organization:
        raise HTTPException(status_code=400, detail="Organization context required")

    org_id = ctx.organization.id
    start_date = datetime.now(UTC) - timedelta(days=days)
    base_filters = [
        TicketModel.organization_id == org_id,
        TicketModel.triaged_at >= start_date,
        TicketModel.triaged_at.isnot(None),
    ]

    total_result = await session.execute(select(func.count(TicketModel.id)).where(*base_filters))
    total_triaged = total_result.scalar() or 0

    recommendation_result = await session.execute(
        select(TicketModel.triage_recommendation, func.count(TicketModel.id))
        .where(*base_filters)
        .where(TicketModel.triage_recommendation.isnot(None))
        .group_by(TicketModel.triage_recommendation)
    )
    by_recommendation = {row[0]: row[1] for row in recommendation_result.all()}
    for rec_type in ["auto", "review", "assist", "manual"]:
        by_recommendation.setdefault(rec_type, 0)

    category_result = await session.execute(
        select(TicketModel.triage_category, func.count(TicketModel.id))
        .where(*base_filters)
        .where(TicketModel.triage_category.isnot(None))
        .group_by(TicketModel.triage_category)
    )
    by_category = {row[0]: row[1] for row in category_result.all()}

    avg_result = await session.execute(
        select(func.avg(TicketModel.triage_score))
        .where(*base_filters)
        .where(TicketModel.triage_score.isnot(None))
    )
    average_score = avg_result.scalar()
    average_score = round(average_score) if average_score else 0

    automation_ready_result = await session.execute(
        select(func.count(TicketModel.id))
        .where(*base_filters)
        .where(TicketModel.automation_ready)
    )
    automation_ready_count = automation_ready_result.scalar() or 0
    automation_rate = round(automation_ready_count / total_triaged, 2) if total_triaged > 0 else 0.0

    feedback_result = await session.execute(
        select(TicketModel.triage_result)
        .where(*base_filters)
        .where(TicketModel.triage_result.isnot(None))
    )
    triage_results = feedback_result.scalars().all()

    total_feedback = 0
    recommendation_accurate = 0
    complexity_accurate = 0

    for result in triage_results:
        if result and isinstance(result, dict) and "feedback" in result:
            feedback = result["feedback"]
            total_feedback += 1
            if feedback.get("recommendation_accurate"):
                recommendation_accurate += 1
            if feedback.get("complexity_accurate"):
                complexity_accurate += 1

    return {
        "period_days": days,
        "total_triaged": total_triaged,
        "by_recommendation": by_recommendation,
        "by_category": by_category,
        "average_score": average_score,
        "automation_rate": automation_rate,
        "accuracy_feedback": {
            "total_feedback": total_feedback,
            "recommendation_accurate": recommendation_accurate,
            "complexity_accurate": complexity_accurate,
        },
    }
