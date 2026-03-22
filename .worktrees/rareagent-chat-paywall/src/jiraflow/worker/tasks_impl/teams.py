"""Microsoft Teams-related worker tasks."""

import re
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import structlog
from sqlalchemy import select

from jiraflow.core.database import db
from jiraflow.core.models import AgentTaskModel


async def process_teams_mention(
    ctx: dict[str, Any],
    conversation_id: str,
    from_id: str,
    from_name: str | None,
    text: str,
    service_url: str,
    channel_id: str | None,
    tenant_id: str | None,
) -> dict[str, Any]:
    logger = structlog.get_logger()

    logger.info(
        "processing_teams_mention",
        conversation_id=conversation_id,
        from_id=from_id,
        tenant_id=tenant_id,
    )

    text_lower = text.lower()

    if "status" in text_lower:
        return await _handle_teams_status_request(conversation_id, service_url)
    if "help" in text_lower:
        return await _handle_teams_help_request(conversation_id, service_url)
    if "triage" in text_lower:
        ticket_key = _extract_ticket_key(text)
        if ticket_key:
            return await _handle_teams_triage_request(conversation_id, service_url, ticket_key)

    return {"status": "processed", "action": "acknowledged"}


async def _handle_teams_status_request(conversation_id: str, service_url: str) -> dict[str, Any]:
    return {"status": "success", "action": "status_sent", "conversation_id": conversation_id}


async def _handle_teams_help_request(conversation_id: str, service_url: str) -> dict[str, Any]:
    return {"status": "success", "action": "help_sent", "conversation_id": conversation_id}


async def _handle_teams_triage_request(
    conversation_id: str, service_url: str, ticket_key: str
) -> dict[str, Any]:
    logger = structlog.get_logger()
    logger.info("teams_triage_requested", ticket_key=ticket_key, conversation_id=conversation_id)

    return {"status": "success", "action": "triage_queued", "ticket_key": ticket_key}


def _extract_ticket_key(text: str) -> str | None:
    match = re.search(r"[A-Z][A-Z0-9]+-\d+", text.upper())
    return match.group(0) if match else None


async def process_teams_approval(
    ctx: dict[str, Any],
    task_id: str,
    approved: bool,
    user_id: str,
    conversation_id: str,
) -> dict[str, Any]:
    logger = structlog.get_logger()

    logger.info(
        "processing_teams_approval",
        task_id=task_id,
        approved=approved,
        user_id=user_id,
    )

    try:
        async with db.session() as session:
            result = await session.execute(
                select(AgentTaskModel).where(AgentTaskModel.id == UUID(task_id))
            )
            agent_task = result.scalar_one_or_none()

            if not agent_task:
                logger.warning("approval_task_not_found", task_id=task_id)
                return {"status": "error", "error": "Task not found"}

            approval_log = {
                "event": "teams_approval",
                "approved": approved,
                "user_id": user_id,
                "conversation_id": conversation_id,
                "timestamp": datetime.now(UTC).isoformat(),
            }

            task_logs = agent_task.logs or []
            task_logs.append(approval_log)
            agent_task.logs = task_logs

            if approved:
                if agent_task.status == "pending_approval":
                    agent_task.status = "approved"
                    logger.info("task_approved", task_id=task_id, jira_key=agent_task.jira_key)
            else:
                agent_task.status = "rejected"
                logger.info("task_rejected", task_id=task_id, jira_key=agent_task.jira_key)

            await session.commit()

            return {
                "status": "success",
                "task_id": task_id,
                "approved": approved,
                "new_status": agent_task.status,
            }

    except Exception as e:
        logger.error("teams_approval_failed", task_id=task_id, error=str(e))
        return {"status": "error", "error": str(e)}
