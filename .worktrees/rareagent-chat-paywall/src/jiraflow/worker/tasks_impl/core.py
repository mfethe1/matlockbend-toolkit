"""
Core task definitions and worker framework integration.
"""

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import structlog
from sqlalchemy import delete

from jiraflow.core.database import db
from jiraflow.core.models import RevokedTokenModel
from jiraflow.worker.dispatcher import dispatcher
from jiraflow.worker.types import TaskResult

# Explicitly export built-in TimeoutError for consumers
TimeoutError = TimeoutError

class RetryableError(Exception):
    """Exception that indicates the operation should be retried."""
    pass

async def process_ticket(
    ctx: dict[str, Any],
    ticket_id: str,
    organization_id: UUID,
    action: str = "analyze",
    auto_dispatch: bool = True,
    **kwargs: Any,
) -> TaskResult:
    """
    Full ticket processing pipeline.
    Delegates to the registered ProcessTicketHandler.
    """
    return await dispatcher.dispatch(
        ctx,
        "process_ticket",
        ticket_id=ticket_id,
        organization_id=organization_id,
        action=action,
        auto_dispatch=auto_dispatch,
        **kwargs,
    )

async def run_triage(
    ctx: dict[str, Any],
    ticket_id: str,
    organization_id: UUID,
) -> TaskResult:
    """
    Standalone triage analysis.
    Delegates to the registered TriageTaskHandler.
    """
    return await dispatcher.dispatch(
        ctx, "run_triage", ticket_id=ticket_id, organization_id=organization_id
    )

async def sync_jira_project(
    ctx: dict[str, Any],
    organization_id: UUID,
) -> TaskResult:
    """
    Sync Jira project.
    """
    return await dispatcher.dispatch(ctx, "sync_jira_project", organization_id=organization_id)

async def cleanup_expired_revoked_tokens(ctx: dict[str, Any]) -> dict[str, Any]:
    logger = structlog.get_logger()

    try:
        async with db.session() as session:
            now = datetime.now(UTC)

            result = await session.execute(
                delete(RevokedTokenModel).where(RevokedTokenModel.expires_at < now)
            )

            deleted_count = result.rowcount
            await session.commit()

            logger.info("expired_revoked_tokens_cleaned", deleted_count=deleted_count)

            return {
                "status": "success",
                "deleted_count": deleted_count,
                "cleaned_at": now.isoformat(),
            }

    except Exception as e:
        logger.error("cleanup_expired_tokens_failed", error=str(e))
        return {"status": "error", "error": str(e)}
