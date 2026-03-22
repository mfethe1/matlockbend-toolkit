"""Slack-related worker tasks."""

import re
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import structlog
from sqlalchemy import select

from jiraflow.core.database import db
from jiraflow.core.models import AgentTaskModel


async def process_slack_mention(
    ctx: dict[str, Any],
    channel: str,
    user: str,
    text: str,
    thread_ts: str,
    team_id: str,
) -> dict[str, Any]:
    logger = structlog.get_logger()

    logger.info(
        "processing_slack_mention",
        channel=channel,
        user=user,
        thread_ts=thread_ts,
    )

    text_lower = text.lower()

    if "status" in text_lower:
        return await _handle_slack_status_request(channel, thread_ts, team_id)
    if "help" in text_lower:
        return await _handle_slack_help_request(channel, thread_ts, team_id)
    if "triage" in text_lower:
        ticket_key = _extract_ticket_key(text)
        if ticket_key:
            return await _handle_slack_triage_request(channel, thread_ts, team_id, ticket_key)

    return {"status": "processed", "action": "acknowledged"}


async def _handle_slack_status_request(
    channel: str, thread_ts: str, team_id: str
) -> dict[str, Any]:
    return {"status": "success", "action": "status_sent", "channel": channel}


async def _handle_slack_help_request(channel: str, thread_ts: str, team_id: str) -> dict[str, Any]:
    return {"status": "success", "action": "help_sent", "channel": channel}


async def _handle_slack_triage_request(
    channel: str, thread_ts: str, team_id: str, ticket_key: str
) -> dict[str, Any]:
    logger = structlog.get_logger()
    logger.info("slack_triage_requested", ticket_key=ticket_key, channel=channel)

    return {"status": "success", "action": "triage_queued", "ticket_key": ticket_key}


def _extract_ticket_key(text: str) -> str | None:
    match = re.search(r"[A-Z][A-Z0-9]+-\d+", text.upper())
    return match.group(0) if match else None


async def process_slack_approval(
    ctx: dict[str, Any],
    task_id: str,
    approved: bool,
    user_id: str,
    channel: str,
) -> dict[str, Any]:
    logger = structlog.get_logger()

    logger.info(
        "processing_slack_approval",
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
                "event": "slack_approval",
                "approved": approved,
                "user_id": user_id,
                "channel": channel,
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
        logger.error("slack_approval_failed", task_id=task_id, error=str(e))
        return {"status": "error", "error": str(e)}
