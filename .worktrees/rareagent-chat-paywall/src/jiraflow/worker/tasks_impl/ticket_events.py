"""Ticket lifecycle event tasks."""

from typing import Any

import structlog
from sqlalchemy import select

import jiraflow.core.database as database
from jiraflow.core.models import TicketModel
from jiraflow.triage.engine import TicketInput, TriageEngine
from jiraflow.worker.observability import _emit_task_metric
from jiraflow.worker.utils import UUIDValidationError, validate_uuid


async def process_ticket_created(ctx: dict[str, Any], ticket_id: str) -> dict[str, Any]:
    """Process newly created ticket - run triage analysis and persist results."""

    from datetime import datetime

    logger = structlog.get_logger()
    logger.info("Processing ticket created", ticket_id=ticket_id)

    # Validate UUID format early
    try:
        ticket_uuid = validate_uuid(ticket_id, "ticket_id")
    except UUIDValidationError as e:
        logger.error("Invalid ticket_id format", ticket_id=ticket_id, error=str(e))
        return {"status": "error", "reason": "invalid_ticket_id", "message": str(e)}

    try:
        async with database.db.session() as session:
            # Fetch ticket
            result = await session.execute(select(TicketModel).where(TicketModel.id == ticket_uuid))
            ticket = result.scalar_one_or_none()

            if not ticket:
                logger.error("Ticket not found", ticket_id=ticket_id)
                return {"status": "error", "reason": "ticket_not_found"}

            # Prepare ticket input for triage
            ticket_input = TicketInput(
                ticket_id=ticket.jira_key,
                project_key=ticket.project_key,
                title=ticket.summary,
                description=ticket.description or "",
                issue_type=ticket.issue_type,
                priority=ticket.priority,
                labels=[],
                components=[],
            )

            # Run triage
            engine = TriageEngine()
            triage_result = await engine.triage(
                ticket=ticket_input,
                organization_id=ticket.organization_id,
            )

            # Store results
            ticket.triage_score = triage_result.overall_score
            ticket.triage_recommendation = triage_result.recommendation.value
            ticket.triage_category = triage_result.analysis.category.value
            ticket.triage_complexity = triage_result.analysis.complexity.value
            ticket.triage_risk_level = triage_result.risk_level.value
            ticket.automation_ready = triage_result.automation_ready
            ticket.automation_blockers = triage_result.automation_blockers
            ticket.triage_result = triage_result.model_dump(mode="json")
            ticket.triaged_at = datetime.utcnow()

            await session.commit()

            logger.info(
                "Ticket triaged",
                ticket_id=ticket_id,
                score=triage_result.overall_score,
                recommendation=triage_result.recommendation.value,
                category=triage_result.analysis.category.value,
                complexity=triage_result.analysis.complexity.value,
                risk_level=triage_result.risk_level.value,
                automation_ready=triage_result.automation_ready,
            )

            # Queue agent task for high-scoring tickets
            if triage_result.should_auto_dispatch():
                logger.info(
                    "ticket_ready_for_auto_dispatch",
                    ticket_id=ticket_id,
                    score=triage_result.overall_score,
                )

                # Queue the autonomous agent task
                try:
                    from jiraflow.worker.queue import get_pool

                    pool = await get_pool()
                    await pool.enqueue_job(
                        "run_autonomous_agent",
                        ticket_id=str(ticket.id),
                        organization_id=str(ticket.organization_id),
                    )
                    logger.info(
                        "agent_task_queued",
                        ticket_id=ticket_id,
                        job_name="run_autonomous_agent",
                    )

                    _emit_task_metric(
                        "agent_task_queue",
                        "success",
                        ticket_score=triage_result.overall_score,
                    )
                except Exception as e:
                    # Graceful degradation: triage succeeded, agent queueing failed
                    logger.error(
                        "agent_task_queue_failed",
                        ticket_id=ticket_id,
                        error=str(e),
                        exc_info=True,
                    )

                    _emit_task_metric(
                        "agent_task_queue",
                        "failed",
                        error_type=type(e).__name__,
                    )

            return {
                "status": "success",
                "ticket_id": ticket_id,
                "score": triage_result.overall_score,
                "recommendation": triage_result.recommendation.value,
                "automation_ready": triage_result.automation_ready,
            }

    except Exception as e:
        logger.error(
            "Ticket triage failed",
            ticket_id=ticket_id,
            error=str(e),
            exc_info=True,
        )
        return {
            "status": "error",
            "ticket_id": ticket_id,
            "error": str(e),
        }
