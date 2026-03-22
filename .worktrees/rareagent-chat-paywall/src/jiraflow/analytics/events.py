"""
Funnel Analytics Tracker
Tracks critical conversion events (Signup -> Activation -> Revenue).
Uses AuditLogModel for persistence to avoid new infrastructure dependencies.
"""

from uuid import UUID

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from jiraflow.core.models import AuditLogModel

logger = structlog.get_logger()

class FunnelEvent:
    """Standardized event names for funnel tracking."""
    SIGNUP = "funnel.signup"
    ORG_CREATED = "funnel.org_created"
    JIRA_CONNECTED = "funnel.jira_connected"
    GITHUB_CONNECTED = "funnel.github_connected"
    FIRST_TRIAGE_RUN = "funnel.first_triage_run"
    FIRST_PR_CREATED = "funnel.first_pr_created"
    SUBSCRIPTION_STARTED = "funnel.subscription_started"

async def track_funnel_event(
    session: AsyncSession,
    organization_id: UUID,
    event: str,
    user_id: UUID | None = None,
    metadata: dict | None = None
) -> None:
    """
    Log a critical funnel event to the audit log.

    Args:
        session: Database session
        organization_id: Organization UUID
        event: Event name (use FunnelEvent constants)
        user_id: Optional User UUID
        metadata: Optional dictionary of extra event properties
    """
    try:
        log = AuditLogModel(
            organization_id=organization_id,
            user_id=user_id,
            event_type=event,
            action="track",
            resource_type="funnel",
            resource_id=str(organization_id),
            extra_data=metadata or {}
        )
        session.add(log)
        # Note: We rely on the caller to commit if they are in a transaction,
        # but for safety in fire-and-forget contexts, we might want to flush.
        # Ideally, this runs within the main transaction.

        logger.info(
            "funnel_event_tracked",
            event=event,
            organization_id=str(organization_id),
            user_id=str(user_id) if user_id else None
        )
    except Exception as e:
        logger.error("failed_to_track_funnel_event", error=str(e))
