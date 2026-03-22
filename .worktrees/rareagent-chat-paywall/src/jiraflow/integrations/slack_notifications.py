"""Slack notification helpers for organization-level events."""

from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from jiraflow.core.config import settings
from jiraflow.core.models import OrganizationModel
from jiraflow.integrations.notifications import NotificationMessage, SlackProvider


async def _get_slack_config(session: AsyncSession, organization_id: UUID) -> dict[str, Any] | None:
    result = await session.execute(
        select(OrganizationModel).where(OrganizationModel.id == organization_id)
    )
    org = result.scalar_one_or_none()
    if not org:
        return None

    settings = org.settings or {}
    notifications = settings.get("notifications", {})
    slack_config = notifications.get("slack") or {}

    if not slack_config:
        return None

    if not slack_config.get("webhook_url") and not slack_config.get("bot_token"):
        return None

    return slack_config


async def send_slack_notification(
    session: AsyncSession,
    organization_id: UUID,
    message: NotificationMessage,
) -> bool:
    if not settings.feature_slack_notifications:
        return False

    slack_config = await _get_slack_config(session, organization_id)
    if not slack_config:
        return False

    provider = SlackProvider(slack_config)
    try:
        return await provider.send(message)
    finally:
        await provider.close()
