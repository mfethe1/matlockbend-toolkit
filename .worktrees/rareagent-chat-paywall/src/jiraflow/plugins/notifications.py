"""
Notification Plugin Interface

Allows external agents to subscribe to JiraFlow events.
"""

from abc import abstractmethod
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field

from jiraflow.plugins.base import Plugin, PluginType


class Event(BaseModel):
    """Event emitted by JiraFlow."""

    # Event identification
    id: str
    type: str

    # Timestamp
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))

    # Event payload
    payload: dict[str, Any] = Field(default_factory=dict)

    # Source information
    source: str = "jiraflow"
    organization_id: str | None = None

    # Retry information
    attempt: int = 1
    max_attempts: int = 3


# Event type constants
class EventTypes:
    """Standard event type constants."""

    # Ticket events
    TICKET_CREATED = "ticket.created"
    TICKET_UPDATED = "ticket.updated"
    TICKET_DELETED = "ticket.deleted"
    TICKET_TRIAGED = "ticket.triaged"
    TICKET_ASSIGNED = "ticket.assigned"
    TICKET_CLOSED = "ticket.closed"

    # PR events
    PR_CREATED = "pr.created"
    PR_UPDATED = "pr.updated"
    PR_MERGED = "pr.merged"
    PR_CLOSED = "pr.closed"
    PR_REVIEW_REQUESTED = "pr.review_requested"

    # Agent events
    AGENT_STARTED = "agent.started"
    AGENT_COMPLETED = "agent.completed"
    AGENT_FAILED = "agent.failed"
    AGENT_PROGRESS = "agent.progress"

    # Billing events
    BILLING_SUBSCRIPTION_CREATED = "billing.subscription_created"
    BILLING_SUBSCRIPTION_UPDATED = "billing.subscription_updated"
    BILLING_SUBSCRIPTION_CANCELED = "billing.subscription_canceled"
    BILLING_INVOICE_PAID = "billing.invoice_paid"
    BILLING_INVOICE_FAILED = "billing.invoice_failed"
    BILLING_LIMIT_REACHED = "billing.limit_reached"
    BILLING_LIMIT_WARNING = "billing.limit_warning"

    # System events
    SYSTEM_HEALTH = "system.health"
    SYSTEM_ERROR = "system.error"

    # Wildcard
    ALL = "*"


class NotificationPlugin(Plugin):
    """
    Base class for notification plugins.

    Implement this to receive events from JiraFlow and send
    notifications to external systems (Slack, email, webhooks, etc.)

    Example:
        class SlackNotificationPlugin(NotificationPlugin):
            name = "slack-notifications"
            version = "1.0.0"
            subscribed_events = [
                EventTypes.TICKET_TRIAGED,
                EventTypes.PR_CREATED,
                EventTypes.AGENT_FAILED,
            ]

            def __init__(self, webhook_url: str):
                super().__init__()
                self.webhook_url = webhook_url

            async def on_event(self, event: Event) -> None:
                import httpx
                async with httpx.AsyncClient() as client:
                    await client.post(self.webhook_url, json={
                        "text": f"Event: {event.type}",
                        "attachments": [{"fields": event.payload}],
                    })
    """

    plugin_type: PluginType = PluginType.NOTIFICATION

    # Events to subscribe to (use EventTypes constants or "*" for all)
    subscribed_events: list[str] = [EventTypes.ALL]

    # Retry configuration
    max_retries: int = 3
    retry_delay_seconds: float = 1.0

    # Batch configuration
    batch_size: int = 1  # 1 = no batching
    batch_timeout_seconds: float = 5.0

    @abstractmethod
    async def on_event(self, event: Event) -> None:
        """
        Handle an event.

        This is called for each event matching the subscribed_events filter.
        Implement your notification logic here.

        Args:
            event: The event that occurred
        """
        raise NotImplementedError

    async def filter_event(self, event: Event) -> bool:
        """
        Determine if this plugin should process the event.

        Override for custom filtering logic.
        Default: Check if event type matches subscribed_events.

        Args:
            event: The event to check

        Returns:
            True if event should be processed
        """
        if EventTypes.ALL in self.subscribed_events:
            return True
        return event.type in self.subscribed_events

    async def on_batch(self, events: list[Event]) -> None:
        """
        Handle a batch of events (optional).

        Override if you want to process events in batches.
        Default: Call on_event for each event.

        Args:
            events: List of events to process
        """
        for event in events:
            await self.on_event(event)

    async def process(self, event: Event) -> bool:
        """
        Process an event through this plugin.

        Handles filtering, error handling, and retries.
        Plugins should override on_event(), not this method.

        Args:
            event: The event to process

        Returns:
            True if processed successfully
        """
        if not self.enabled:
            return False

        try:
            if not await self.filter_event(event):
                return False

            await self.on_event(event)

            self.logger.debug(
                "notification_sent",
                event_type=event.type,
                event_id=event.id,
            )
            return True

        except Exception as e:
            self.logger.error(
                "notification_error",
                event_type=event.type,
                event_id=event.id,
                error=str(e),
                exc_info=True,
            )
            return False


# Built-in notification plugins


class LoggingNotificationPlugin(NotificationPlugin):
    """
    Simple notification plugin that logs events.

    Useful for debugging and development.
    """

    name = "logging-notifications"
    version = "1.0.0"
    description = "Log all events for debugging"
    subscribed_events = [EventTypes.ALL]

    async def on_event(self, event: Event) -> None:
        self.logger.info(
            "event_received",
            event_type=event.type,
            event_id=event.id,
            payload=event.payload,
        )


class WebhookNotificationPlugin(NotificationPlugin):
    """
    Send events to a webhook URL.

    Configure with:
        config = {
            "webhook_url": "https://example.com/webhook",
            "headers": {"Authorization": "Bearer token"},
        }
    """

    name = "webhook-notifications"
    version = "1.0.0"
    description = "Send events to a webhook URL"

    async def on_event(self, event: Event) -> None:
        import httpx

        webhook_url = self.get_config("webhook_url")
        if not webhook_url:
            self.logger.warning("webhook_url not configured")
            return

        headers = self.get_config("headers", {})

        async with httpx.AsyncClient() as client:
            response = await client.post(
                webhook_url,
                json={
                    "event_id": event.id,
                    "event_type": event.type,
                    "timestamp": event.timestamp.isoformat(),
                    "payload": event.payload,
                    "source": event.source,
                },
                headers=headers,
                timeout=30.0,
            )
            response.raise_for_status()


class FilteredNotificationPlugin(NotificationPlugin):
    """
    Base class for plugins that need complex filtering.

    Configure with:
        config = {
            "filters": [
                {"field": "payload.priority", "operator": "gte", "value": 80},
                {"field": "type", "operator": "in", "value": ["pr.created", "pr.merged"]},
            ],
            "filter_mode": "any",  # "any" or "all"
        }
    """

    name = "filtered-notifications"
    version = "1.0.0"
    description = "Notification plugin with advanced filtering"
    subscribed_events = [EventTypes.ALL]

    async def filter_event(self, event: Event) -> bool:
        filters = self.get_config("filters", [])
        if not filters:
            return await super().filter_event(event)

        filter_mode = self.get_config("filter_mode", "all")
        results = []

        for f in filters:
            field = f.get("field", "")
            operator = f.get("operator", "eq")
            value = f.get("value")

            # Get field value (supports nested fields like "payload.priority")
            actual_value = self._get_field_value(event, field)

            match = self._evaluate_filter(actual_value, operator, value)
            results.append(match)

        if filter_mode == "any":
            return any(results)
        return all(results)

    def _get_field_value(self, event: Event, field: str) -> Any:
        """Get a field value from the event (supports dot notation)."""
        parts = field.split(".")
        value: Any = event

        for part in parts:
            if isinstance(value, dict):
                value = value.get(part)
            elif hasattr(value, part):
                value = getattr(value, part)
            else:
                return None

        return value

    def _evaluate_filter(self, actual: Any, operator: str, expected: Any) -> bool:
        """Evaluate a filter condition."""
        if operator == "eq":
            return actual == expected
        elif operator == "neq":
            return actual != expected
        elif operator == "gt":
            return actual > expected if actual is not None else False
        elif operator == "gte":
            return actual >= expected if actual is not None else False
        elif operator == "lt":
            return actual < expected if actual is not None else False
        elif operator == "lte":
            return actual <= expected if actual is not None else False
        elif operator == "in":
            return actual in expected if expected is not None else False
        elif operator == "not_in":
            return actual not in expected if expected is not None else True
        elif operator == "contains":
            return expected in str(actual) if actual is not None else False
        elif operator == "exists":
            return actual is not None

        return False

    @abstractmethod
    async def on_event(self, event: Event) -> None:
        """Handle the filtered event."""
        raise NotImplementedError
