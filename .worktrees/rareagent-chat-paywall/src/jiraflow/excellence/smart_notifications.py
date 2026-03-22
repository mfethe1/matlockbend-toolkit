"""
Smart Notification Engine.

ML-powered notification prioritization, intelligent batching,
context-aware delivery, and adaptive notification management.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field

# =============================================================================
# Enums
# =============================================================================


class NotificationPriority(str, Enum):
    """Notification priority levels."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    MINIMAL = "minimal"


class NotificationCategory(str, Enum):
    """Notification categories."""

    MENTION = "mention"
    ASSIGNMENT = "assignment"
    STATUS_CHANGE = "status_change"
    COMMENT = "comment"
    REVIEW_REQUEST = "review_request"
    DEADLINE = "deadline"
    ALERT = "alert"
    UPDATE = "update"
    DIGEST = "digest"
    SYSTEM = "system"


class DeliveryChannel(str, Enum):
    """Delivery channels."""

    IN_APP = "in_app"
    EMAIL = "email"
    PUSH = "push"
    SLACK = "slack"
    TEAMS = "teams"
    SMS = "sms"
    WEBHOOK = "webhook"


class DeliveryStatus(str, Enum):
    """Delivery status."""

    PENDING = "pending"
    SCHEDULED = "scheduled"
    DELIVERED = "delivered"
    READ = "read"
    FAILED = "failed"
    SUPPRESSED = "suppressed"


class UserState(str, Enum):
    """User state for context."""

    ACTIVE = "active"
    IDLE = "idle"
    AWAY = "away"
    BUSY = "busy"
    DO_NOT_DISTURB = "do_not_disturb"
    OFFLINE = "offline"


# =============================================================================
# Models
# =============================================================================


class NotificationContent(BaseModel):
    """Notification content."""

    title: str
    body: str
    summary: str = ""
    action_url: str = ""
    action_label: str = ""
    image_url: str = ""
    data: dict[str, Any] = Field(default_factory=dict)


class Notification(BaseModel):
    """Smart notification."""

    notification_id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str
    category: NotificationCategory
    priority: NotificationPriority = NotificationPriority.MEDIUM
    content: NotificationContent
    channels: list[DeliveryChannel] = Field(default_factory=list)
    source_type: str = ""
    source_id: str = ""
    related_entity_type: str = ""
    related_entity_id: str = ""
    urgency_score: float = 50.0  # 0-100
    relevance_score: float = 50.0  # 0-100
    final_score: float = 50.0  # 0-100
    created_at: datetime = Field(default_factory=datetime.utcnow)
    scheduled_for: datetime | None = None
    expires_at: datetime | None = None
    is_batched: bool = False
    batch_id: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)


class DeliveryRecord(BaseModel):
    """Notification delivery record."""

    record_id: str = Field(default_factory=lambda: str(uuid4()))
    notification_id: str
    channel: DeliveryChannel
    status: DeliveryStatus = DeliveryStatus.PENDING
    delivered_at: datetime | None = None
    read_at: datetime | None = None
    failed_reason: str = ""
    retry_count: int = 0
    metadata: dict[str, Any] = Field(default_factory=dict)


class NotificationBatch(BaseModel):
    """Batched notifications."""

    batch_id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str
    notifications: list[str] = Field(default_factory=list)
    category: NotificationCategory | None = None
    scheduled_for: datetime = Field(default_factory=datetime.utcnow)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    is_delivered: bool = False


class UserPreferences(BaseModel):
    """User notification preferences."""

    user_id: str
    enabled_channels: list[DeliveryChannel] = Field(
        default_factory=lambda: [DeliveryChannel.IN_APP, DeliveryChannel.EMAIL]
    )
    quiet_hours_start: int = 22  # 10 PM
    quiet_hours_end: int = 8  # 8 AM
    quiet_hours_enabled: bool = True
    timezone: str = "UTC"
    category_settings: dict[str, dict[str, Any]] = Field(default_factory=dict)
    batch_non_urgent: bool = True
    batch_interval_minutes: int = 15
    minimum_priority: NotificationPriority = NotificationPriority.LOW
    email_digest_frequency: str = "daily"  # immediate, hourly, daily, weekly
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class UserContext(BaseModel):
    """User context for smart delivery."""

    user_id: str
    state: UserState = UserState.ACTIVE
    current_activity: str = ""
    current_document: str = ""
    last_active: datetime = Field(default_factory=datetime.utcnow)
    device_type: str = ""
    is_mobile: bool = False
    local_time: datetime = Field(default_factory=datetime.utcnow)
    unread_count: int = 0
    recent_interaction_rate: float = 0.0  # interactions per hour


class EngagementMetrics(BaseModel):
    """User engagement metrics."""

    user_id: str
    total_sent: int = 0
    total_read: int = 0
    total_clicked: int = 0
    total_dismissed: int = 0
    average_time_to_read: float = 0.0  # seconds
    read_rate: float = 0.0
    click_rate: float = 0.0
    category_engagement: dict[str, float] = Field(default_factory=dict)
    channel_engagement: dict[str, float] = Field(default_factory=dict)
    peak_engagement_hours: list[int] = Field(default_factory=list)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


# =============================================================================
# Priority Calculator
# =============================================================================


@dataclass
class PriorityCalculator:
    """Calculates notification priority scores."""

    category_weights: dict[NotificationCategory, float] = field(
        default_factory=lambda: {
            NotificationCategory.MENTION: 85,
            NotificationCategory.ASSIGNMENT: 80,
            NotificationCategory.DEADLINE: 90,
            NotificationCategory.REVIEW_REQUEST: 75,
            NotificationCategory.ALERT: 95,
            NotificationCategory.COMMENT: 50,
            NotificationCategory.STATUS_CHANGE: 40,
            NotificationCategory.UPDATE: 30,
            NotificationCategory.DIGEST: 20,
            NotificationCategory.SYSTEM: 60,
        }
    )

    def calculate_urgency(
        self,
        notification: Notification,
        context: UserContext | None = None,
    ) -> float:
        """Calculate urgency score."""
        base_score = self.category_weights.get(notification.category, 50)

        # Priority modifier
        priority_modifiers = {
            NotificationPriority.CRITICAL: 1.5,
            NotificationPriority.HIGH: 1.2,
            NotificationPriority.MEDIUM: 1.0,
            NotificationPriority.LOW: 0.7,
            NotificationPriority.MINIMAL: 0.4,
        }
        base_score *= priority_modifiers.get(notification.priority, 1.0)

        # Deadline urgency
        if notification.expires_at:
            hours_until = (
                notification.expires_at - datetime.now(UTC)
            ).total_seconds() / 3600
            if hours_until < 1:
                base_score += 20
            elif hours_until < 4:
                base_score += 10
            elif hours_until < 24:
                base_score += 5

        # Context modifiers
        if context:
            if context.state == UserState.DO_NOT_DISTURB:
                base_score *= 0.5
            elif context.state == UserState.BUSY:
                base_score *= 0.8

            # Reduce score if high unread count
            if context.unread_count > 20:
                base_score *= 0.9

        return min(100, max(0, base_score))

    def calculate_relevance(
        self,
        notification: Notification,
        engagement: EngagementMetrics | None = None,
        context: UserContext | None = None,
    ) -> float:
        """Calculate relevance score."""
        base_score = 50.0

        # Category engagement history
        if engagement:
            category_rate = engagement.category_engagement.get(notification.category.value, 0.5)
            base_score += (category_rate - 0.5) * 40

        # Time of day relevance
        if context and engagement:
            current_hour = context.local_time.hour
            if current_hour in engagement.peak_engagement_hours:
                base_score += 10

        # Recent activity relevance
        if context:
            if notification.related_entity_id == context.current_document:
                base_score += 15

            # Recency of user activity
            hours_inactive = (
                datetime.now(UTC) - context.last_active
            ).total_seconds() / 3600
            if hours_inactive < 0.5:
                base_score += 10
            elif hours_inactive > 24:
                base_score -= 10

        return min(100, max(0, base_score))

    def calculate_final_score(
        self,
        notification: Notification,
        engagement: EngagementMetrics | None = None,
        context: UserContext | None = None,
    ) -> float:
        """Calculate final priority score."""
        urgency = self.calculate_urgency(notification, context)
        relevance = self.calculate_relevance(notification, engagement, context)

        # Weighted combination
        return urgency * 0.6 + relevance * 0.4


# =============================================================================
# Delivery Optimizer
# =============================================================================


@dataclass
class DeliveryOptimizer:
    """Optimizes notification delivery."""

    def select_channels(
        self,
        notification: Notification,
        preferences: UserPreferences,
        context: UserContext,
    ) -> list[DeliveryChannel]:
        """Select optimal delivery channels."""
        channels = []

        # Always include in-app if enabled
        if DeliveryChannel.IN_APP in preferences.enabled_channels:
            channels.append(DeliveryChannel.IN_APP)

        # High priority - use multiple channels
        if notification.priority in (NotificationPriority.CRITICAL, NotificationPriority.HIGH):
            if DeliveryChannel.PUSH in preferences.enabled_channels:
                channels.append(DeliveryChannel.PUSH)

            if notification.priority == NotificationPriority.CRITICAL:
                if DeliveryChannel.SMS in preferences.enabled_channels:
                    channels.append(DeliveryChannel.SMS)
                if DeliveryChannel.EMAIL in preferences.enabled_channels:
                    channels.append(DeliveryChannel.EMAIL)

        # Mobile-aware delivery
        elif context.is_mobile:
            if DeliveryChannel.PUSH in preferences.enabled_channels:
                channels.append(DeliveryChannel.PUSH)
        else:
            if DeliveryChannel.EMAIL in preferences.enabled_channels:
                channels.append(DeliveryChannel.EMAIL)

        return list(set(channels))  # Remove duplicates

    def calculate_optimal_time(
        self,
        notification: Notification,
        preferences: UserPreferences,
        engagement: EngagementMetrics | None = None,
    ) -> datetime:
        """Calculate optimal delivery time."""
        now = datetime.now(UTC)

        # Critical notifications - deliver immediately
        if notification.priority == NotificationPriority.CRITICAL:
            return now

        # Check quiet hours
        if preferences.quiet_hours_enabled:
            current_hour = now.hour
            if (
                preferences.quiet_hours_start <= current_hour
                or current_hour < preferences.quiet_hours_end
            ):
                # Schedule for after quiet hours
                if current_hour >= preferences.quiet_hours_start:
                    next_delivery = now.replace(
                        hour=preferences.quiet_hours_end,
                        minute=0,
                        second=0,
                    ) + timedelta(days=1)
                else:
                    next_delivery = now.replace(
                        hour=preferences.quiet_hours_end,
                        minute=0,
                        second=0,
                    )
                return next_delivery

        # Use engagement data for optimal time
        if engagement and engagement.peak_engagement_hours:
            current_hour = now.hour
            next_peak = None

            # Find next peak hour
            for hour in sorted(engagement.peak_engagement_hours):
                if hour > current_hour:
                    next_peak = hour
                    break

            if next_peak is None and engagement.peak_engagement_hours:
                next_peak = engagement.peak_engagement_hours[0]
                return now.replace(hour=next_peak, minute=0, second=0) + timedelta(days=1)
            elif next_peak:
                return now.replace(hour=next_peak, minute=0, second=0)

        return now

    def should_batch(
        self,
        notification: Notification,
        preferences: UserPreferences,
    ) -> bool:
        """Determine if notification should be batched."""
        # Never batch critical or high priority
        if notification.priority in (NotificationPriority.CRITICAL, NotificationPriority.HIGH):
            return False

        # User preference
        if not preferences.batch_non_urgent:
            return False

        # Batch-friendly categories
        batchable = (
            NotificationCategory.COMMENT,
            NotificationCategory.STATUS_CHANGE,
            NotificationCategory.UPDATE,
        )

        return notification.category in batchable


# =============================================================================
# Notification Manager
# =============================================================================


@dataclass
class NotificationManager:
    """Manages notifications."""

    notifications: dict[str, Notification] = field(default_factory=dict)
    delivery_records: dict[str, list[DeliveryRecord]] = field(default_factory=dict)
    batches: dict[str, NotificationBatch] = field(default_factory=dict)
    user_preferences: dict[str, UserPreferences] = field(default_factory=dict)
    user_contexts: dict[str, UserContext] = field(default_factory=dict)
    engagement_metrics: dict[str, EngagementMetrics] = field(default_factory=dict)
    priority_calculator: PriorityCalculator = field(default_factory=PriorityCalculator)
    delivery_optimizer: DeliveryOptimizer = field(default_factory=DeliveryOptimizer)

    def create_notification(
        self,
        user_id: str,
        category: NotificationCategory,
        content: NotificationContent,
        priority: NotificationPriority = NotificationPriority.MEDIUM,
        **kwargs: Any,
    ) -> Notification:
        """Create a smart notification."""
        notification = Notification(
            user_id=user_id,
            category=category,
            priority=priority,
            content=content,
            **kwargs,
        )

        # Get user data
        preferences = self.user_preferences.get(user_id, UserPreferences(user_id=user_id))
        context = self.user_contexts.get(user_id)
        engagement = self.engagement_metrics.get(user_id)

        # Calculate scores
        notification.urgency_score = self.priority_calculator.calculate_urgency(
            notification, context
        )
        notification.relevance_score = self.priority_calculator.calculate_relevance(
            notification, engagement, context
        )
        notification.final_score = self.priority_calculator.calculate_final_score(
            notification, engagement, context
        )

        # Determine channels
        if context:
            notification.channels = self.delivery_optimizer.select_channels(
                notification, preferences, context
            )
        else:
            notification.channels = preferences.enabled_channels[:2]

        # Schedule delivery
        notification.scheduled_for = self.delivery_optimizer.calculate_optimal_time(
            notification, preferences, engagement
        )

        # Check for batching
        if self.delivery_optimizer.should_batch(notification, preferences):
            notification.is_batched = True
            self._add_to_batch(notification, preferences)

        self.notifications[notification.notification_id] = notification

        return notification

    def _add_to_batch(
        self,
        notification: Notification,
        preferences: UserPreferences,
    ) -> None:
        """Add notification to batch."""
        user_id = notification.user_id

        # Find or create batch
        batch = None
        for b in self.batches.values():
            if b.user_id == user_id and b.category == notification.category and not b.is_delivered:
                batch = b
                break

        if not batch:
            batch = NotificationBatch(
                user_id=user_id,
                category=notification.category,
                scheduled_for=datetime.now(UTC)
                + timedelta(minutes=preferences.batch_interval_minutes),
            )
            self.batches[batch.batch_id] = batch

        batch.notifications.append(notification.notification_id)
        notification.batch_id = batch.batch_id

    def mark_read(self, notification_id: str) -> bool:
        """Mark notification as read."""
        if notification_id not in self.notifications:
            return False

        notification = self.notifications[notification_id]
        user_id = notification.user_id

        # Update delivery records
        if notification_id in self.delivery_records:
            for record in self.delivery_records[notification_id]:
                if record.status == DeliveryStatus.DELIVERED:
                    record.status = DeliveryStatus.READ
                    record.read_at = datetime.now(UTC)

        # Update engagement metrics
        if user_id in self.engagement_metrics:
            metrics = self.engagement_metrics[user_id]
            metrics.total_read += 1
            metrics.read_rate = metrics.total_read / max(1, metrics.total_sent)

        return True

    def get_unread(self, user_id: str, limit: int = 50) -> list[Notification]:
        """Get unread notifications for user."""
        notifications = [n for n in self.notifications.values() if n.user_id == user_id]

        # Filter unread
        unread = []
        for n in notifications:
            records = self.delivery_records.get(n.notification_id, [])
            is_read = any(r.status == DeliveryStatus.READ for r in records)
            if not is_read:
                unread.append(n)

        # Sort by final score
        unread.sort(key=lambda x: x.final_score, reverse=True)

        return unread[:limit]

    def update_context(self, user_id: str, **kwargs: Any) -> None:
        """Update user context."""
        if user_id not in self.user_contexts:
            self.user_contexts[user_id] = UserContext(user_id=user_id)

        context = self.user_contexts[user_id]
        for key, value in kwargs.items():
            if hasattr(context, key):
                setattr(context, key, value)

    def update_preferences(self, user_id: str, **kwargs: Any) -> UserPreferences:
        """Update user preferences."""
        if user_id not in self.user_preferences:
            self.user_preferences[user_id] = UserPreferences(user_id=user_id)

        prefs = self.user_preferences[user_id]
        for key, value in kwargs.items():
            if hasattr(prefs, key):
                setattr(prefs, key, value)

        prefs.updated_at = datetime.now(UTC)
        return prefs

    def get_pending_batches(self) -> list[NotificationBatch]:
        """Get batches ready for delivery."""
        now = datetime.now(UTC)
        return [b for b in self.batches.values() if not b.is_delivered and b.scheduled_for <= now]

    def suppress_similar(
        self,
        user_id: str,
        source_type: str,
        source_id: str,
        window_minutes: int = 5,
    ) -> int:
        """Suppress similar recent notifications."""
        threshold = datetime.now(UTC) - timedelta(minutes=window_minutes)
        suppressed = 0

        for notification in self.notifications.values():
            if (
                notification.user_id == user_id
                and notification.source_type == source_type
                and notification.source_id == source_id
                and notification.created_at > threshold
            ):
                # Mark as suppressed
                if notification.notification_id in self.delivery_records:
                    for record in self.delivery_records[notification.notification_id]:
                        if record.status == DeliveryStatus.PENDING:
                            record.status = DeliveryStatus.SUPPRESSED
                            suppressed += 1

        return suppressed


# =============================================================================
# Analytics Engine
# =============================================================================


@dataclass
class NotificationAnalytics:
    """Analyzes notification effectiveness."""

    def calculate_engagement_metrics(
        self,
        user_id: str,
        notifications: list[Notification],
        delivery_records: dict[str, list[DeliveryRecord]],
    ) -> EngagementMetrics:
        """Calculate user engagement metrics."""
        user_notifications = [n for n in notifications if n.user_id == user_id]

        total_sent = len(user_notifications)
        total_read = 0
        total_clicked = 0
        read_times = []
        category_reads: dict[str, int] = {}
        category_total: dict[str, int] = {}
        channel_reads: dict[str, int] = {}
        channel_total: dict[str, int] = {}
        read_hours: list[int] = []

        for n in user_notifications:
            category_total[n.category.value] = category_total.get(n.category.value, 0) + 1

            records = delivery_records.get(n.notification_id, [])
            for record in records:
                channel_total[record.channel.value] = channel_total.get(record.channel.value, 0) + 1

                if record.status == DeliveryStatus.READ:
                    total_read += 1
                    category_reads[n.category.value] = category_reads.get(n.category.value, 0) + 1
                    channel_reads[record.channel.value] = (
                        channel_reads.get(record.channel.value, 0) + 1
                    )

                    if record.read_at and record.delivered_at:
                        read_time = (record.read_at - record.delivered_at).total_seconds()
                        read_times.append(read_time)
                        read_hours.append(record.read_at.hour)

        # Calculate category engagement rates
        category_engagement = {
            cat: category_reads.get(cat, 0) / max(1, total) for cat, total in category_total.items()
        }

        # Calculate channel engagement rates
        channel_engagement = {
            ch: channel_reads.get(ch, 0) / max(1, total) for ch, total in channel_total.items()
        }

        # Find peak engagement hours
        if read_hours:
            hour_counts: dict[int, int] = {}
            for h in read_hours:
                hour_counts[h] = hour_counts.get(h, 0) + 1
            sorted_hours = sorted(hour_counts.items(), key=lambda x: x[1], reverse=True)
            peak_hours = [h for h, _ in sorted_hours[:3]]
        else:
            peak_hours = []

        return EngagementMetrics(
            user_id=user_id,
            total_sent=total_sent,
            total_read=total_read,
            total_clicked=total_clicked,
            average_time_to_read=statistics.mean(read_times) if read_times else 0,
            read_rate=total_read / max(1, total_sent),
            click_rate=total_clicked / max(1, total_read),
            category_engagement=category_engagement,
            channel_engagement=channel_engagement,
            peak_engagement_hours=peak_hours,
        )


# =============================================================================
# Global Instances
# =============================================================================


notification_manager = NotificationManager()
notification_analytics = NotificationAnalytics()


__all__ = [
    # Enums
    "NotificationPriority",
    "NotificationCategory",
    "DeliveryChannel",
    "DeliveryStatus",
    "UserState",
    # Models
    "NotificationContent",
    "Notification",
    "DeliveryRecord",
    "NotificationBatch",
    "UserPreferences",
    "UserContext",
    "EngagementMetrics",
    # Components
    "PriorityCalculator",
    "DeliveryOptimizer",
    "NotificationManager",
    "NotificationAnalytics",
    # Global instances
    "notification_manager",
    "notification_analytics",
]
