"""Notification helpers for worker tasks."""

from typing import Any
from uuid import UUID

import httpx
import structlog
from sqlalchemy import select

from jiraflow.core.models import OrganizationModel

logger = structlog.get_logger()


async def notify_check_failure(
    *,
    session: Any,
    organization_id: UUID,
    task_id: str,
    jira_key: str,
    pr_number: int,
    pr_url: str | None,
    check_name: str | None,
) -> None:
    """Notify configured channels (Slack/Teams) that a CI check failed."""

    result = await session.execute(
        select(OrganizationModel).where(OrganizationModel.id == organization_id)
    )
    org = result.scalar_one_or_none()

    if not org:
        logger.warning("notify_check_failure_org_not_found", organization_id=str(organization_id))
        return

    settings = org.settings or {}

    slack_config = settings.get("slack", {})
    slack_token = slack_config.get("access_token")
    notification_channel = settings.get("notification_channel") or slack_config.get(
        "default_channel"
    )

    if slack_token and notification_channel:
        await _send_slack_check_failure_notification(
            token=slack_token,
            channel=notification_channel,
            task_id=task_id,
            jira_key=jira_key,
            pr_number=pr_number,
            pr_url=pr_url,
            check_name=check_name,
        )

    teams_config = settings.get("teams", {})
    teams_webhook_url = teams_config.get("webhook_url")

    if teams_webhook_url:
        await _send_teams_check_failure_notification(
            webhook_url=teams_webhook_url,
            task_id=task_id,
            jira_key=jira_key,
            pr_number=pr_number,
            pr_url=pr_url,
            check_name=check_name,
        )


async def _send_slack_check_failure_notification(
    *,
    token: str,
    channel: str,
    task_id: str,
    jira_key: str,
    pr_number: int,
    pr_url: str | None,
    check_name: str | None,
) -> None:
    pr_link = f"<{pr_url}|PR #{pr_number}>" if pr_url else f"PR #{pr_number}"
    check_info = f" (`{check_name}`)" if check_name else ""

    message_blocks = [
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f":x: *CI Check Failed*{check_info}\n\n"
                f"*Ticket:* {jira_key}\n"
                f"*Pull Request:* {pr_link}\n"
                f"*Task ID:* `{task_id}`",
            },
        },
        {
            "type": "actions",
            "elements": [
                {
                    "type": "button",
                    "text": {"type": "plain_text", "text": "View PR"},
                    "url": pr_url or "#",
                    "action_id": "view_pr",
                },
                {
                    "type": "button",
                    "text": {"type": "plain_text", "text": "Retry"},
                    "action_id": f"retry_task_{task_id}",
                    "style": "primary",
                },
            ],
        },
    ]

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://slack.com/api/chat.postMessage",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "channel": channel,
                    "text": f"CI Check Failed for {jira_key} - {pr_link}",
                    "blocks": message_blocks,
                },
            )
            data = response.json()

            if data.get("ok"):
                logger.info(
                    "slack_check_failure_notification_sent",
                    channel=channel,
                    jira_key=jira_key,
                    pr_number=pr_number,
                )
            else:
                logger.error(
                    "slack_check_failure_notification_failed",
                    error=data.get("error"),
                    channel=channel,
                )
    except Exception as e:
        logger.error("slack_notification_error", error=str(e), jira_key=jira_key)


async def _send_teams_check_failure_notification(
    *,
    webhook_url: str,
    task_id: str,
    jira_key: str,
    pr_number: int,
    pr_url: str | None,
    check_name: str | None,
) -> None:
    check_info = f" ({check_name})" if check_name else ""
    pr_link = pr_url or "#"

    adaptive_card = {
        "@type": "MessageCard",
        "@context": "http://schema.org/extensions",
        "themeColor": "FF0000",
        "summary": f"CI Check Failed for {jira_key}",
        "sections": [
            {
                "activityTitle": f"CI Check Failed{check_info}",
                "facts": [
                    {"name": "Ticket", "value": jira_key},
                    {"name": "Pull Request", "value": f"#{pr_number}"},
                    {"name": "Task ID", "value": task_id},
                ],
                "markdown": True,
            }
        ],
        "potentialAction": [
            {
                "@type": "OpenUri",
                "name": "View PR",
                "targets": [{"os": "default", "uri": pr_link}],
            }
        ],
    }

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(webhook_url, json=adaptive_card)

            if response.status_code == 200:
                logger.info(
                    "teams_check_failure_notification_sent",
                    jira_key=jira_key,
                    pr_number=pr_number,
                )
            else:
                logger.error(
                    "teams_check_failure_notification_failed",
                    status_code=response.status_code,
                    response_text=response.text[:200],
                )
    except Exception as e:
        logger.error("teams_notification_error", error=str(e), jira_key=jira_key)
