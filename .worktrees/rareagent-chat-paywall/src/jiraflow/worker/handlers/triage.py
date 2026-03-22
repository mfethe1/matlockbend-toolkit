"""
Triage Task Handler

Handles ticket triage operations using the AI triage engine.
"""

import time
from typing import Any

import structlog

from jiraflow.worker.base import TaskHandler
from jiraflow.worker.types import (
    ErrorCode,
    TaskError,
    TaskStatus,
    TriageData,
    TriageResult,
)
from jiraflow.worker.utils import UUIDValidationError, validate_uuid

logger = structlog.get_logger()


class TriageTaskHandler(TaskHandler):
    """
    Handler for ticket triage operations.

    Analyzes tickets using AI to determine:
    - Complexity and risk level
    - Automation readiness
    - Recommended actions
    - Code locations likely affected
    """

    task_type = "run_triage"

    async def execute(self, ctx: dict[str, Any], **kwargs: Any) -> dict[str, Any]:
        """
        Execute triage analysis on a ticket.

        Args:
            ctx: Task context
            **kwargs: Must include:
                - ticket_id: UUID of the ticket to triage
                - organization_id: UUID of the organization

        Returns:
            TriageResult as dict with status, data, and error information
        """
        start_time = time.time()

        # Validate required parameters
        ticket_id = kwargs.get("ticket_id")
        organization_id = kwargs.get("organization_id")

        if not ticket_id:
            return self._error_response(
                TaskError(
                    code=ErrorCode.MISSING_REQUIRED_FIELD,
                    message="ticket_id is required",
                    details={"field": "ticket_id"},
                ),
                start_time,
            )

        if not organization_id:
            return self._error_response(
                TaskError(
                    code=ErrorCode.MISSING_REQUIRED_FIELD,
                    message="organization_id is required",
                    details={"field": "organization_id"},
                ),
                start_time,
            )

        # Validate UUID formats
        try:
            ticket_uuid = validate_uuid(ticket_id, "ticket_id")
            org_uuid = validate_uuid(organization_id, "organization_id")
        except UUIDValidationError as e:
            return self._error_response(
                TaskError.invalid_uuid(e.field_name, e.value),
                start_time,
            )

        try:
            # Import here to avoid circular imports and allow mocking
            from sqlalchemy import select

            from jiraflow.billing.models import PlanType
            from jiraflow.billing.usage import UsageType, get_usage_tracker
            from jiraflow.core.database import db
            from jiraflow.core.models import OrganizationModel, TicketModel
            from jiraflow.triage.engine import TicketInput, TriageEngine

            async with db.session() as session:
                # Fetch ticket from database
                result = await session.execute(
                    select(TicketModel).where(TicketModel.id == ticket_uuid)
                )
                ticket = result.scalar_one_or_none()

                if not ticket:
                    return self._error_response(
                        TaskError.not_found("Ticket", str(ticket_uuid)),
                        start_time,
                    )

                # Enforce billing limit before running triage
                org_result = await session.execute(
                    select(OrganizationModel).where(OrganizationModel.id == org_uuid)
                )
                org = org_result.scalar_one_or_none()
                plan_type = PlanType.FREE
                if org and getattr(org, "plan", None):
                    try:
                        plan_type = PlanType(str(org.plan).lower())
                    except ValueError:
                        plan_type = PlanType.FREE

                tracker = get_usage_tracker(session)
                limit_result = await tracker.check_limit(
                    organization_id=org_uuid,
                    usage_type=UsageType.TICKETS,
                    plan_type=plan_type,
                    requested_quantity=1,
                )
                if not limit_result.allowed:
                    return self._error_response(
                        TaskError(
                            code=ErrorCode.RESOURCE_EXHAUSTED,
                            message="Monthly ticket triage limit exceeded",
                            details={
                                "usage_type": UsageType.TICKETS.value,
                                "current_usage": limit_result.current_usage,
                                "limit": limit_result.limit,
                                "plan": plan_type.value,
                            },
                            retryable=False,
                        ),
                        start_time,
                    )

                # Prepare ticket input for triage engine
                ticket_input = TicketInput(
                    ticket_id=ticket.jira_key,
                    project_key=ticket.project_key,
                    title=ticket.summary,
                    description=ticket.description or "",
                    issue_type=ticket.issue_type,
                    priority=ticket.priority,
                    labels=getattr(ticket, "labels", []) or [],
                    components=getattr(ticket, "components", []) or [],
                )

                # Run triage analysis
                engine = TriageEngine()
                triage_result = await engine.triage(
                    ticket=ticket_input,
                    organization_id=org_uuid,
                )

                # Record usage
                await get_usage_tracker(session).record_usage(
                    organization_id=org_uuid,
                    usage_type=UsageType.TICKETS,
                    quantity=1,
                    metadata={"ticket_id": str(ticket_uuid), "source": "worker"},
                )

                # Build response data
                data = TriageData(
                    ticket_id=str(ticket_uuid),
                    organization_id=str(org_uuid),
                    overall_score=triage_result.overall_score,
                    recommendation=triage_result.recommendation.value,
                    confidence=triage_result.confidence,
                    risk_level=triage_result.risk_level.value,
                    automation_ready=triage_result.automation_ready,
                    automation_blockers=triage_result.automation_blockers,
                    category=triage_result.analysis.category.value
                    if triage_result.analysis
                    else None,
                    complexity=triage_result.analysis.complexity.value
                    if triage_result.analysis
                    else None,
                    next_steps=triage_result.next_steps,
                    code_locations=[
                        loc.model_dump()
                        for loc in (
                            triage_result.analysis.code_locations if triage_result.analysis else []
                        )
                    ],
                    similar_tickets=[
                        st.model_dump() for st in (triage_result.similar_tickets or [])
                    ],
                )

                duration_ms = int((time.time() - start_time) * 1000)

                logger.info(
                    "triage_completed",
                    ticket_id=str(ticket_uuid),
                    score=data.overall_score,
                    recommendation=data.recommendation,
                    duration_ms=duration_ms,
                )

                return TriageResult(
                    status=TaskStatus.SUCCESS,
                    data=data,
                    duration_ms=duration_ms,
                    next_steps=self._get_next_steps(data),
                ).model_dump()

        except Exception as e:
            logger.exception(
                "triage_failed",
                ticket_id=ticket_id,
                error=str(e),
            )
            return self._error_response(
                TaskError(
                    code=ErrorCode.TRIAGE_FAILED,
                    message=f"Triage analysis failed: {str(e)}",
                    details={"ticket_id": ticket_id},
                    retryable=True,
                ),
                start_time,
            )

    def _error_response(self, error: TaskError, start_time: float) -> dict[str, Any]:
        """Create a standardized error response."""
        duration_ms = int((time.time() - start_time) * 1000)

        return TriageResult(
            status=TaskStatus.ERROR,
            error=error,
            duration_ms=duration_ms,
            next_steps=self._get_recovery_steps(error),
            retry_guidance={
                "can_retry": error.retryable,
                "message": "Retry allowed" if error.retryable else "Manual intervention required",
            },
        ).model_dump()

    def _get_next_steps(self, data: TriageData) -> list[str]:
        """Generate next steps based on triage results."""
        steps = []

        if data.automation_ready:
            steps.append("Ticket is ready for autonomous agent processing")
            if data.overall_score >= 80:
                steps.append("High confidence - can proceed with minimal review")
            else:
                steps.append("Consider quick human review before automation")
        else:
            steps.append("Manual review recommended")
            if data.automation_blockers:
                steps.append(f"Address blockers: {', '.join(data.automation_blockers[:3])}")

        if data.risk_level in ("high", "critical"):
            steps.append("Requires senior engineer review due to risk level")

        return steps

    def _get_recovery_steps(self, error: TaskError) -> list[str]:
        """Generate recovery steps based on error type."""
        recovery_map = {
            ErrorCode.NOT_FOUND: [
                "Verify the ticket ID exists in the database",
                "Check if the ticket was deleted",
            ],
            ErrorCode.INVALID_UUID: [
                "Ensure the ID is a valid UUID format (e.g., 123e4567-e89b-12d3-a456-426614174000)",
            ],
            ErrorCode.MISSING_REQUIRED_FIELD: [
                "Provide all required fields: ticket_id, organization_id",
            ],
            ErrorCode.TRIAGE_FAILED: [
                "Check AI service availability",
                "Retry the operation",
                "Contact support if issue persists",
            ],
        }

        return recovery_map.get(error.code, ["Contact support if the issue persists"])
