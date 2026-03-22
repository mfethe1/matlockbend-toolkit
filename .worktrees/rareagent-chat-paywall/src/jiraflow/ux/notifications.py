"""
Notifications and alerts system.
"""

import asyncio
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any
from uuid import uuid4

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()


class NotificationType(str, Enum):
    """Types of notifications."""

    INFO = "info"
    SUCCESS = "success"
    WARNING = "warning"
    ERROR = "error"
    ALERT = "alert"


class NotificationPriority(str, Enum):
    """Notification priority levels."""

    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class NotificationChannel(str, Enum):
    """Notification delivery channels."""

    IN_APP = "in_app"
    EMAIL = "email"
    PUSH = "push"
    SLACK = "slack"
    WEBHOOK = "webhook"
    SMS = "sms"


class NotificationAction(BaseModel):
    """An action button for a notification."""

    id: str
    label: str
    url: str | None = None
    callback_id: str | None = None
    style: str = "default"  # default, primary, danger


class Notification(BaseModel):
    """A notification message."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    type: NotificationType = NotificationType.INFO
    priority: NotificationPriority = NotificationPriority.NORMAL
    title: str
    message: str
    user_id: str | None = None
    org_id: str | None = None
    channels: list[NotificationChannel] = Field(
        default_factory=lambda: [NotificationChannel.IN_APP]
    )
    actions: list[NotificationAction] = Field(default_factory=list)
    icon: str | None = None
    image_url: str | None = None
    link: str | None = None
    category: str = "general"
    tags: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime | None = None
    read_at: datetime | None = None
    dismissed_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class NotificationTemplate(BaseModel):
    """Template for generating notifications."""

    id: str
    name: str
    type: NotificationType
    title_template: str
    message_template: str
    channels: list[NotificationChannel] = Field(
        default_factory=lambda: [NotificationChannel.IN_APP]
    )
    category: str = "general"


class NotificationPreferences(BaseModel):
    """User notification preferences."""

    user_id: str
    enabled: bool = True
    channels: dict[str, bool] = Field(
        default_factory=lambda: {
            "in_app": True,
            "email": True,
            "push": True,
            "slack": False,
        }
    )
    categories: dict[str, bool] = Field(default_factory=dict)  # Category -> enabled
    quiet_hours: tuple[int, int] | None = None  # Start/end hour
    min_priority: NotificationPriority = NotificationPriority.LOW


class NotificationManager:
    """
    Notification management system.

    Features:
    - Multi-channel delivery (in-app, email, push, Slack, webhook)
    - Priority and categorization
    - Templates
    - User preferences
    - Rate limiting
    - Notification history
    """

    def __init__(self, max_rate_per_minute: int = 60):
        self.max_rate_per_minute = max_rate_per_minute

        self._notifications: dict[str, Notification] = {}
        self._by_user: dict[str, list[str]] = {}
        self._templates: dict[str, NotificationTemplate] = {}
        self._preferences: dict[str, NotificationPreferences] = {}
        self._handlers: dict[NotificationChannel, Callable] = {}
        self._action_callbacks: dict[str, Callable] = {}
        self._rate_limiter: dict[str, list[datetime]] = {}

    def register_handler(
        self,
        channel: NotificationChannel,
        handler: Callable,
    ) -> None:
        """Register a delivery handler for a channel."""
        self._handlers[channel] = handler

    def register_action_callback(
        self,
        callback_id: str,
        callback: Callable,
    ) -> None:
        """Register callback for notification action."""
        self._action_callbacks[callback_id] = callback

    def register_template(self, template: NotificationTemplate) -> None:
        """Register a notification template."""
        self._templates[template.id] = template

    def set_preferences(self, preferences: NotificationPreferences) -> None:
        """Set user notification preferences."""
        self._preferences[preferences.user_id] = preferences

    def get_preferences(self, user_id: str) -> NotificationPreferences:
        """Get user notification preferences."""
        if user_id not in self._preferences:
            self._preferences[user_id] = NotificationPreferences(user_id=user_id)
        return self._preferences[user_id]

    def _check_rate_limit(self, user_id: str) -> bool:
        """Check if user has exceeded rate limit."""
        now = datetime.now(UTC)
        cutoff = now - timedelta(minutes=1)

        if user_id not in self._rate_limiter:
            self._rate_limiter[user_id] = []

        # Clean old entries
        self._rate_limiter[user_id] = [t for t in self._rate_limiter[user_id] if t > cutoff]

        return len(self._rate_limiter[user_id]) < self.max_rate_per_minute

    def _check_quiet_hours(self, user_id: str) -> bool:
        """Check if current time is in quiet hours."""
        prefs = self.get_preferences(user_id)

        if not prefs.quiet_hours:
            return False

        start, end = prefs.quiet_hours
        current_hour = datetime.now(UTC).hour

        if start <= end:
            return start <= current_hour < end
        else:
            return current_hour >= start or current_hour < end

    def _should_deliver(
        self,
        notification: Notification,
        channel: NotificationChannel,
        user_id: str,
    ) -> bool:
        """Check if notification should be delivered."""
        prefs = self.get_preferences(user_id)

        # Check if enabled
        if not prefs.enabled:
            return False

        # Check channel preference
        if not prefs.channels.get(channel.value, True):
            return False

        # Check category preference
        if notification.category in prefs.categories:
            if not prefs.categories[notification.category]:
                return False

        # Check priority
        priority_order = [
            NotificationPriority.LOW,
            NotificationPriority.NORMAL,
            NotificationPriority.HIGH,
            NotificationPriority.URGENT,
        ]
        if priority_order.index(notification.priority) < priority_order.index(prefs.min_priority):
            return False

        # Check quiet hours (except urgent)
        if notification.priority != NotificationPriority.URGENT:
            if self._check_quiet_hours(user_id):
                return channel == NotificationChannel.IN_APP

        return True

    async def send(self, notification: Notification) -> bool:
        """
        Send a notification.

        Returns True if delivered to at least one channel.
        """
        user_id = notification.user_id or "system"

        # Check rate limit
        if not self._check_rate_limit(user_id):
            logger.warning(
                "notification_rate_limited",
                user_id=user_id,
            )
            return False

        # Record for rate limiting
        self._rate_limiter.setdefault(user_id, []).append(datetime.now(UTC))

        # Store notification
        self._notifications[notification.id] = notification
        self._by_user.setdefault(user_id, []).append(notification.id)

        # Deliver to channels
        delivered = False

        for channel in notification.channels:
            if not self._should_deliver(notification, channel, user_id):
                continue

            handler = self._handlers.get(channel)
            if handler:
                try:
                    if asyncio.iscoroutinefunction(handler):
                        await handler(notification)
                    else:
                        handler(notification)

                    delivered = True

                    logger.info(
                        "notification_delivered",
                        notification_id=notification.id,
                        channel=channel.value,
                        user_id=user_id,
                    )

                except Exception as e:
                    logger.error(
                        "notification_delivery_failed",
                        notification_id=notification.id,
                        channel=channel.value,
                        error=str(e),
                    )

        return delivered

    async def send_from_template(
        self,
        template_id: str,
        user_id: str,
        context: dict[str, Any],
        **kwargs,
    ) -> Notification | None:
        """Send notification using a template."""
        template = self._templates.get(template_id)
        if not template:
            return None

        # Render template
        title = template.title_template.format(**context)
        message = template.message_template.format(**context)

        notification = Notification(
            type=template.type,
            title=title,
            message=message,
            user_id=user_id,
            channels=template.channels,
            category=template.category,
            **kwargs,
        )

        await self.send(notification)
        return notification

    def get_notifications(
        self,
        user_id: str,
        unread_only: bool = False,
        category: str | None = None,
        limit: int = 50,
    ) -> list[Notification]:
        """Get notifications for a user."""
        notification_ids = self._by_user.get(user_id, [])

        notifications = []
        for nid in reversed(notification_ids):
            notif = self._notifications.get(nid)
            if not notif:
                continue

            if unread_only and notif.read_at:
                continue

            if category and notif.category != category:
                continue

            # Check expiration
            if notif.expires_at and notif.expires_at < datetime.now(UTC):
                continue

            notifications.append(notif)

            if len(notifications) >= limit:
                break

        return notifications

    def mark_read(self, notification_id: str) -> None:
        """Mark notification as read."""
        notif = self._notifications.get(notification_id)
        if notif and not notif.read_at:
            notif.read_at = datetime.now(UTC)

    def mark_all_read(self, user_id: str) -> int:
        """Mark all notifications as read for a user."""
        count = 0
        for nid in self._by_user.get(user_id, []):
            notif = self._notifications.get(nid)
            if notif and not notif.read_at:
                notif.read_at = datetime.now(UTC)
                count += 1
        return count

    def dismiss(self, notification_id: str) -> None:
        """Dismiss a notification."""
        notif = self._notifications.get(notification_id)
        if notif:
            notif.dismissed_at = datetime.now(UTC)

    async def handle_action(
        self,
        notification_id: str,
        action_id: str,
    ) -> Any:
        """Handle notification action click."""
        notif = self._notifications.get(notification_id)
        if not notif:
            return None

        action = next((a for a in notif.actions if a.id == action_id), None)
        if not action:
            return None

        if action.callback_id and action.callback_id in self._action_callbacks:
            callback = self._action_callbacks[action.callback_id]
            if asyncio.iscoroutinefunction(callback):
                return await callback(notif, action)
            return callback(notif, action)

        return action.url

    def get_unread_count(self, user_id: str) -> int:
        """Get count of unread notifications."""
        return sum(
            1
            for nid in self._by_user.get(user_id, [])
            if self._notifications.get(nid) and not self._notifications[nid].read_at
        )

    def cleanup_expired(self) -> int:
        """Remove expired notifications."""
        now = datetime.now(UTC)
        removed = 0

        for nid, notif in list(self._notifications.items()):
            if notif.expires_at and notif.expires_at < now:
                del self._notifications[nid]
                removed += 1

                # Remove from user list
                if notif.user_id and notif.user_id in self._by_user:
                    self._by_user[notif.user_id] = [
                        id for id in self._by_user[notif.user_id] if id != nid
                    ]

        return removed


# Global notification manager
notification_manager = NotificationManager()

# Register default templates
notification_manager.register_template(
    NotificationTemplate(
        id="ticket_assigned",
        name="Ticket Assigned",
        type=NotificationType.INFO,
        title_template="Ticket Assigned: {ticket_key}",
        message_template="You have been assigned to ticket {ticket_key}: {ticket_summary}",
        channels=[NotificationChannel.IN_APP, NotificationChannel.EMAIL],
        category="tickets",
    )
)

notification_manager.register_template(
    NotificationTemplate(
        id="triage_complete",
        name="Triage Complete",
        type=NotificationType.SUCCESS,
        title_template="Triage Complete: {ticket_key}",
        message_template="Ticket {ticket_key} has been triaged with score {score}",
        channels=[NotificationChannel.IN_APP],
        category="triage",
    )
)

notification_manager.register_template(
    NotificationTemplate(
        id="pr_created",
        name="PR Created",
        type=NotificationType.SUCCESS,
        title_template="Pull Request Created",
        message_template="PR #{pr_number} has been created for ticket {ticket_key}",
        channels=[NotificationChannel.IN_APP, NotificationChannel.SLACK],
        category="integrations",
    )
)

notification_manager.register_template(
    NotificationTemplate(
        id="system_alert",
        name="System Alert",
        type=NotificationType.ALERT,
        title_template="{alert_title}",
        message_template="{alert_message}",
        channels=[NotificationChannel.IN_APP, NotificationChannel.EMAIL, NotificationChannel.PUSH],
        category="system",
    )
)
