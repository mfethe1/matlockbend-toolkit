"""
User notification preferences and delivery management.
"""

from datetime import UTC, datetime
from enum import Enum
from typing import Any
from uuid import UUID

import structlog
from fastapi import APIRouter
from pydantic import BaseModel, EmailStr, Field

logger = structlog.get_logger()
router = APIRouter(prefix="/notifications", tags=["Notifications"])


class NotificationChannel(str, Enum):
    """Available notification channels."""

    EMAIL = "email"
    SLACK = "slack"
    WEBHOOK = "webhook"
    IN_APP = "in_app"


class NotificationCategory(str, Enum):
    """Notification categories for filtering."""

    TRIAGE = "triage"  # Triage results and recommendations
    AGENT = "agent"  # Agent task updates
    SECURITY = "security"  # Security alerts
    BILLING = "billing"  # Subscription and billing
    SYSTEM = "system"  # System announcements
    DIGEST = "digest"  # Daily/weekly summaries


class NotificationPriority(str, Enum):
    """Notification priority levels."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class ChannelConfig(BaseModel):
    """Configuration for a notification channel."""

    enabled: bool = True
    categories: list[NotificationCategory] = Field(
        default_factory=lambda: list(NotificationCategory)
    )
    min_priority: NotificationPriority = NotificationPriority.LOW


class EmailConfig(ChannelConfig):
    """Email notification configuration."""

    address: EmailStr | None = None
    digest_frequency: str = Field(default="daily", pattern="^(immediate|daily|weekly|never)$")


class SlackConfig(ChannelConfig):
    """Slack notification configuration."""

    webhook_url: str | None = None
    channel: str | None = None
    mention_on_urgent: bool = True


class WebhookConfig(ChannelConfig):
    """Webhook notification configuration."""

    url: str | None = None
    secret: str | None = None
    include_payload: bool = True


class InAppConfig(ChannelConfig):
    """In-app notification configuration."""

    show_desktop: bool = True
    play_sound: bool = False


HHMM_24H_PATTERN = r"^([01]\d|2[0-3]):[0-5]\d$"


class NotificationPreferences(BaseModel):
    """Complete notification preferences for a user."""

    user_id: UUID
    email: EmailConfig = Field(default_factory=EmailConfig)
    slack: SlackConfig = Field(default_factory=SlackConfig)
    webhook: WebhookConfig = Field(default_factory=WebhookConfig)
    in_app: InAppConfig = Field(default_factory=InAppConfig)
    quiet_hours_start: str | None = Field(
        default=None,
        description="Start of quiet hours (HH:MM in user's timezone)",
        pattern=HHMM_24H_PATTERN,
    )
    quiet_hours_end: str | None = Field(
        default=None,
        description="End of quiet hours (HH:MM in user's timezone)",
        pattern=HHMM_24H_PATTERN,
    )
    timezone: str = Field(default="UTC")
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class Notification(BaseModel):
    """A single notification."""

    id: UUID
    user_id: UUID
    category: NotificationCategory
    priority: NotificationPriority
    title: str
    message: str
    data: dict[str, Any] = Field(default_factory=dict)
    read: bool = False
    created_at: datetime
    read_at: datetime | None = None
    action_url: str | None = None


class NotificationList(BaseModel):
    """List of notifications with metadata."""

    notifications: list[Notification]
    unread_count: int
    total_count: int


class UpdatePreferencesRequest(BaseModel):
    """Request to update notification preferences."""

    email: EmailConfig | None = None
    slack: SlackConfig | None = None
    webhook: WebhookConfig | None = None
    in_app: InAppConfig | None = None
    quiet_hours_start: str | None = None
    quiet_hours_end: str | None = None
    timezone: str | None = None


class TestNotificationRequest(BaseModel):
    """Request to send a test notification."""

    channel: NotificationChannel
    category: NotificationCategory = NotificationCategory.SYSTEM


@router.get("/preferences", response_model=NotificationPreferences)
async def get_notification_preferences() -> NotificationPreferences:
    """
    Get current user's notification preferences.

    Returns all notification channel configurations and settings.
    """
    # TODO: Get from database based on authenticated user
    return NotificationPreferences(
        user_id=UUID("00000000-0000-0000-0000-000000000000"),
    )


@router.put("/preferences", response_model=NotificationPreferences)
async def update_notification_preferences(
    request: UpdatePreferencesRequest,
) -> NotificationPreferences:
    """
    Update notification preferences.

    Only updates the fields provided in the request.
    """
    logger.info(
        "notification_preferences_updated",
        channels=[k for k, v in request.model_dump().items() if v is not None],
    )

    # TODO: Update in database
    return NotificationPreferences(
        user_id=UUID("00000000-0000-0000-0000-000000000000"),
        email=request.email or EmailConfig(),
        slack=request.slack or SlackConfig(),
        webhook=request.webhook or WebhookConfig(),
        in_app=request.in_app or InAppConfig(),
        quiet_hours_start=request.quiet_hours_start,
        quiet_hours_end=request.quiet_hours_end,
        timezone=request.timezone or "UTC",
    )


@router.post("/test", response_model=dict[str, Any])
async def send_test_notification(
    request: TestNotificationRequest,
) -> dict[str, Any]:
    """
    Send a test notification to verify channel configuration.

    Useful for testing Slack webhooks, email delivery, etc.
    """
    logger.info(
        "test_notification_sent",
        channel=request.channel.value,
        category=request.category.value,
    )

    return {
        "status": "sent",
        "channel": request.channel.value,
        "message": f"Test notification sent to {request.channel.value}",
    }


@router.get("", response_model=NotificationList)
async def list_notifications(
    unread_only: bool = False,
    category: NotificationCategory | None = None,
    limit: int = 50,
    offset: int = 0,
) -> NotificationList:
    """
    List user notifications.

    Supports filtering by read status and category.
    Ordered by creation date (newest first).
    """
    # TODO: Get from database
    return NotificationList(
        notifications=[],
        unread_count=0,
        total_count=0,
    )


@router.get("/unread-count", response_model=dict[str, int])
async def get_unread_count() -> dict[str, int]:
    """
    Get count of unread notifications.

    Lightweight endpoint for polling/badges.
    """
    # TODO: Get from database
    return {"unread_count": 0}


@router.post("/{notification_id}/read", response_model=Notification)
async def mark_notification_read(notification_id: UUID) -> Notification:
    """
    Mark a notification as read.
    """
    logger.info("notification_marked_read", notification_id=str(notification_id))

    # TODO: Update in database
    return Notification(
        id=notification_id,
        user_id=UUID("00000000-0000-0000-0000-000000000000"),
        category=NotificationCategory.SYSTEM,
        priority=NotificationPriority.LOW,
        title="Notification",
        message="",
        read=True,
        created_at=datetime.now(UTC),
        read_at=datetime.now(UTC),
    )


@router.post("/read-all", response_model=dict[str, int])
async def mark_all_read() -> dict[str, int]:
    """
    Mark all notifications as read.
    """
    logger.info("all_notifications_marked_read")

    # TODO: Update in database
    return {"marked_read": 0}


@router.delete("/{notification_id}")
async def delete_notification(notification_id: UUID) -> dict[str, str]:
    """
    Delete a notification.
    """
    logger.info("notification_deleted", notification_id=str(notification_id))

    return {"status": "deleted"}


@router.delete("")
async def clear_notifications(
    category: NotificationCategory | None = None,
    read_only: bool = True,
) -> dict[str, int]:
    """
    Clear notifications.

    By default only clears read notifications.
    Optionally filter by category.
    """
    logger.info(
        "notifications_cleared",
        category=category.value if category else "all",
        read_only=read_only,
    )

    return {"deleted": 0}


@router.get("/categories", response_model=list[dict[str, str]])
async def list_notification_categories() -> list[dict[str, str]]:
    """
    List available notification categories with descriptions.
    """
    return [
        {
            "id": NotificationCategory.TRIAGE.value,
            "name": "Triage Results",
            "description": "AI triage analysis results and recommendations",
        },
        {
            "id": NotificationCategory.AGENT.value,
            "name": "Agent Updates",
            "description": "Claude Code agent task progress and completions",
        },
        {
            "id": NotificationCategory.SECURITY.value,
            "name": "Security Alerts",
            "description": "Security-related notifications and warnings",
        },
        {
            "id": NotificationCategory.BILLING.value,
            "name": "Billing",
            "description": "Subscription, invoices, and payment updates",
        },
        {
            "id": NotificationCategory.SYSTEM.value,
            "name": "System",
            "description": "Platform announcements and maintenance notices",
        },
        {
            "id": NotificationCategory.DIGEST.value,
            "name": "Digest",
            "description": "Daily and weekly activity summaries",
        },
    ]
