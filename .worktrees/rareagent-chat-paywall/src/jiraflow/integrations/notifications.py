"""
Notification integrations for Slack, Microsoft Teams, Discord, and generic webhooks.
Provides unified interface for sending notifications across platforms.
"""

import hashlib
import hmac
import json
from abc import ABC, abstractmethod
from datetime import UTC, datetime
from enum import Enum
from typing import Any

import httpx
import structlog
from pydantic import BaseModel, Field

from jiraflow.plugins.notifications import Event, EventTypes

logger = structlog.get_logger()


class NotificationPriority(str, Enum):
    """Notification priority levels."""

    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class NotificationMessage(BaseModel):
    """Unified notification message format."""

    title: str
    body: str
    priority: NotificationPriority = NotificationPriority.NORMAL
    color: str | None = None  # Hex color for embeds
    fields: dict[str, str] = Field(default_factory=dict)
    actions: list[dict[str, str]] = Field(default_factory=list)  # Buttons/links
    footer: str | None = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    event_type: str | None = None
    event_id: str | None = None
    organization_id: str | None = None


class NotificationProvider(ABC):
    """Base class for notification providers."""

    name: str = "base"

    def __init__(self, config: dict[str, Any]):
        self.config = config
        self.enabled = config.get("enabled", True)
        self._client: httpx.AsyncClient | None = None

    @property
    def client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=30.0)
        return self._client

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None

    @abstractmethod
    async def send(self, message: NotificationMessage) -> bool:
        """Send a notification. Returns True if successful."""
        raise NotImplementedError

    async def send_batch(self, messages: list[NotificationMessage]) -> list[bool]:
        """Send multiple notifications. Returns list of success statuses."""
        return [await self.send(msg) for msg in messages]


class SlackProvider(NotificationProvider):
    """
    Slack notification provider.

    Supports:
    - Incoming webhooks
    - Bot API (with OAuth token)
    - Rich message formatting with Block Kit

    Config:
        {
            "webhook_url": "https://hooks.slack.com/services/...",
            "bot_token": "xoxb-...",  # Optional, for API mode
            "default_channel": "#general",
            "username": "JiraFlow",
            "icon_emoji": ":robot_face:"
        }
    """

    name = "slack"

    PRIORITY_COLORS = {
        NotificationPriority.LOW: "#36a64f",  # Green
        NotificationPriority.NORMAL: "#2196F3",  # Blue
        NotificationPriority.HIGH: "#ff9800",  # Orange
        NotificationPriority.URGENT: "#f44336",  # Red
    }

    async def send(self, message: NotificationMessage) -> bool:
        if not self.enabled:
            return False

        try:
            payload = self._build_payload(message)

            # Use webhook or API based on config
            if webhook_url := self.config.get("webhook_url"):
                response = await self.client.post(webhook_url, json=payload)
            elif bot_token := self.config.get("bot_token"):
                channel = self.config.get("default_channel", "#general")
                payload["channel"] = channel
                response = await self.client.post(
                    "https://slack.com/api/chat.postMessage",
                    json=payload,
                    headers={"Authorization": f"Bearer {bot_token}"},
                )
            else:
                logger.error("slack_no_credentials")
                return False

            response.raise_for_status()

            # Check Slack API response
            if bot_token := self.config.get("bot_token"):
                data = response.json()
                if not data.get("ok"):
                    logger.error("slack_api_error", error=data.get("error"))
                    return False

            logger.info("slack_notification_sent", event_type=message.event_type)
            return True

        except Exception as e:
            logger.error("slack_send_error", error=str(e))
            return False

    def _build_payload(self, message: NotificationMessage) -> dict[str, Any]:
        """Build Slack Block Kit message."""
        color = message.color or self.PRIORITY_COLORS.get(
            message.priority, self.PRIORITY_COLORS[NotificationPriority.NORMAL]
        )

        blocks = [
            {"type": "header", "text": {"type": "plain_text", "text": message.title}},
            {"type": "section", "text": {"type": "mrkdwn", "text": message.body}},
        ]

        # Add fields
        if message.fields:
            fields_block = {
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": f"*{k}:*\n{v}"} for k, v in message.fields.items()
                ],
            }
            blocks.append(fields_block)

        # Add action buttons
        if message.actions:
            actions_block = {
                "type": "actions",
                "elements": [
                    {
                        "type": "button",
                        "text": {"type": "plain_text", "text": action.get("text", "Click")},
                        "url": action.get("url", "#"),
                        "action_id": f"action_{i}",
                    }
                    for i, action in enumerate(message.actions)
                ],
            }
            blocks.append(actions_block)

        # Add footer with timestamp
        if message.footer or message.timestamp:
            context_elements = []
            if message.footer:
                context_elements.append({"type": "mrkdwn", "text": message.footer})
            context_elements.append(
                {
                    "type": "mrkdwn",
                    "text": f"<!date^{int(message.timestamp.timestamp())}^{{date_short_pretty}} at {{time}}|{message.timestamp.isoformat()}>",
                }
            )
            blocks.append({"type": "context", "elements": context_elements})

        payload = {
            "blocks": blocks,
            "attachments": [{"color": color, "blocks": []}],
            "username": self.config.get("username", "JiraFlow"),
            "icon_emoji": self.config.get("icon_emoji", ":robot_face:"),
        }

        return payload


class TeamsProvider(NotificationProvider):
    """
    Microsoft Teams notification provider.

    Supports:
    - Incoming webhooks (Adaptive Cards)
    - Bot Framework (future)

    Config:
        {
            "webhook_url": "https://outlook.office.com/webhook/...",
            "theme_color": "0076D7"
        }
    """

    name = "teams"

    PRIORITY_COLORS = {
        NotificationPriority.LOW: "28a745",
        NotificationPriority.NORMAL: "0076D7",
        NotificationPriority.HIGH: "fd7e14",
        NotificationPriority.URGENT: "dc3545",
    }

    async def send(self, message: NotificationMessage) -> bool:
        if not self.enabled:
            return False

        webhook_url = self.config.get("webhook_url")
        if not webhook_url:
            logger.error("teams_no_webhook_url")
            return False

        try:
            payload = self._build_adaptive_card(message)
            response = await self.client.post(webhook_url, json=payload)
            response.raise_for_status()

            logger.info("teams_notification_sent", event_type=message.event_type)
            return True

        except Exception as e:
            logger.error("teams_send_error", error=str(e))
            return False

    def _build_adaptive_card(self, message: NotificationMessage) -> dict[str, Any]:
        """Build Microsoft Adaptive Card format."""
        color = message.color or self.PRIORITY_COLORS.get(
            message.priority, self.PRIORITY_COLORS[NotificationPriority.NORMAL]
        )

        body = [
            {
                "type": "TextBlock",
                "size": "Large",
                "weight": "Bolder",
                "text": message.title,
                "wrap": True,
            },
            {"type": "TextBlock", "text": message.body, "wrap": True},
        ]

        # Add fields as fact set
        if message.fields:
            body.append(
                {
                    "type": "FactSet",
                    "facts": [{"title": k, "value": v} for k, v in message.fields.items()],
                }
            )

        # Build card
        card = {
            "type": "message",
            "attachments": [
                {
                    "contentType": "application/vnd.microsoft.card.adaptive",
                    "contentUrl": None,
                    "content": {
                        "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
                        "type": "AdaptiveCard",
                        "version": "1.4",
                        "body": body,
                        "actions": [
                            {
                                "type": "Action.OpenUrl",
                                "title": action.get("text", "View"),
                                "url": action.get("url", "#"),
                            }
                            for action in message.actions
                        ]
                        if message.actions
                        else [],
                    },
                }
            ],
        }

        # Add theme color
        card["themeColor"] = color

        return card


class DiscordProvider(NotificationProvider):
    """
    Discord notification provider.

    Supports:
    - Webhooks with rich embeds

    Config:
        {
            "webhook_url": "https://discord.com/api/webhooks/...",
            "username": "JiraFlow",
            "avatar_url": "https://..."
        }
    """

    name = "discord"

    PRIORITY_COLORS = {
        NotificationPriority.LOW: 0x28A745,
        NotificationPriority.NORMAL: 0x5865F2,
        NotificationPriority.HIGH: 0xFFA500,
        NotificationPriority.URGENT: 0xFF0000,
    }

    async def send(self, message: NotificationMessage) -> bool:
        if not self.enabled:
            return False

        webhook_url = self.config.get("webhook_url")
        if not webhook_url:
            logger.error("discord_no_webhook_url")
            return False

        try:
            payload = self._build_embed(message)
            response = await self.client.post(webhook_url, json=payload)
            response.raise_for_status()

            logger.info("discord_notification_sent", event_type=message.event_type)
            return True

        except Exception as e:
            logger.error("discord_send_error", error=str(e))
            return False

    def _build_embed(self, message: NotificationMessage) -> dict[str, Any]:
        """Build Discord embed message."""
        color = self.PRIORITY_COLORS.get(
            message.priority, self.PRIORITY_COLORS[NotificationPriority.NORMAL]
        )

        if message.color:
            # Convert hex string to int
            color = int(message.color.lstrip("#"), 16)

        embed = {
            "title": message.title,
            "description": message.body,
            "color": color,
            "timestamp": message.timestamp.isoformat(),
            "fields": [{"name": k, "value": v, "inline": True} for k, v in message.fields.items()],
        }

        if message.footer:
            embed["footer"] = {"text": message.footer}

        payload = {"username": self.config.get("username", "JiraFlow"), "embeds": [embed]}

        if avatar_url := self.config.get("avatar_url"):
            payload["avatar_url"] = avatar_url

        return payload


class GenericWebhookProvider(NotificationProvider):
    """
    Generic webhook provider for custom integrations.

    Supports:
    - JSON payload with customizable format
    - HMAC signature verification
    - Custom headers
    - Retry logic

    Config:
        {
            "webhook_url": "https://your-server.com/webhook",
            "secret": "your-secret-for-hmac",
            "headers": {"X-Custom-Header": "value"},
            "method": "POST",
            "payload_format": "jiraflow"  # or "raw"
        }
    """

    name = "webhook"

    async def send(self, message: NotificationMessage) -> bool:
        if not self.enabled:
            return False

        webhook_url = self.config.get("webhook_url")
        if not webhook_url:
            logger.error("webhook_no_url")
            return False

        try:
            payload = self._build_payload(message)
            headers = dict(self.config.get("headers", {}))

            # Add HMAC signature if secret is configured
            if secret := self.config.get("secret"):
                payload_bytes = json.dumps(payload, sort_keys=True).encode()
                signature = hmac.new(secret.encode(), payload_bytes, hashlib.sha256).hexdigest()
                headers["X-JiraFlow-Signature"] = f"sha256={signature}"

            headers["Content-Type"] = "application/json"

            method = self.config.get("method", "POST").upper()

            if method == "POST":
                response = await self.client.post(webhook_url, json=payload, headers=headers)
            elif method == "PUT":
                response = await self.client.put(webhook_url, json=payload, headers=headers)
            else:
                logger.error("webhook_invalid_method", method=method)
                return False

            response.raise_for_status()

            logger.info("webhook_notification_sent", event_type=message.event_type)
            return True

        except Exception as e:
            logger.error("webhook_send_error", error=str(e))
            return False

    def _build_payload(self, message: NotificationMessage) -> dict[str, Any]:
        """Build webhook payload."""
        payload_format = self.config.get("payload_format", "jiraflow")

        if payload_format == "raw":
            return message.model_dump(mode="json")

        # JiraFlow format
        return {
            "event": {
                "id": message.event_id,
                "type": message.event_type,
                "timestamp": message.timestamp.isoformat(),
            },
            "notification": {
                "title": message.title,
                "body": message.body,
                "priority": message.priority.value,
                "fields": message.fields,
            },
            "organization_id": message.organization_id,
            "source": "jiraflow",
        }


class NotificationManager:
    """
    Unified notification manager for all providers.

    Usage:
        manager = NotificationManager()
        manager.register_provider("slack", SlackProvider({
            "webhook_url": "https://hooks.slack.com/..."
        }))

        await manager.notify(event, ["slack", "discord"])
    """

    def __init__(self):
        self._providers: dict[str, NotificationProvider] = {}
        self._default_providers: list[str] = []

    def register_provider(
        self, name: str, provider: NotificationProvider, default: bool = False
    ) -> None:
        """Register a notification provider."""
        self._providers[name] = provider
        if default:
            self._default_providers.append(name)
        logger.info("notification_provider_registered", name=name)

    def unregister_provider(self, name: str) -> None:
        """Unregister a notification provider."""
        if name in self._providers:
            del self._providers[name]
        if name in self._default_providers:
            self._default_providers.remove(name)

    async def close(self) -> None:
        """Close all provider connections."""
        for provider in self._providers.values():
            await provider.close()

    def event_to_message(self, event: Event) -> NotificationMessage:
        """Convert an Event to a NotificationMessage."""
        # Determine priority based on event type
        priority = NotificationPriority.NORMAL
        if "failed" in event.type or "error" in event.type:
            priority = NotificationPriority.HIGH
        elif "urgent" in event.payload.get("priority", ""):
            priority = NotificationPriority.URGENT

        # Build title based on event type
        title_map = {
            EventTypes.TICKET_CREATED: "🎫 New Ticket Created",
            EventTypes.TICKET_TRIAGED: "🤖 Ticket Triaged",
            EventTypes.TICKET_ASSIGNED: "👤 Ticket Assigned",
            EventTypes.TICKET_CLOSED: "✅ Ticket Closed",
            EventTypes.PR_CREATED: "🔀 Pull Request Created",
            EventTypes.PR_MERGED: "🎉 Pull Request Merged",
            EventTypes.AGENT_STARTED: "🚀 Agent Started",
            EventTypes.AGENT_COMPLETED: "✨ Agent Completed",
            EventTypes.AGENT_FAILED: "❌ Agent Failed",
            EventTypes.BILLING_LIMIT_WARNING: "⚠️ Usage Limit Warning",
            EventTypes.BILLING_LIMIT_REACHED: "🛑 Usage Limit Reached",
        }

        title = title_map.get(event.type, f"📢 {event.type.replace('.', ' ').title()}")

        # Build body from payload
        body_parts = []
        if summary := event.payload.get("summary"):
            body_parts.append(summary)
        if description := event.payload.get("description"):
            body_parts.append(description[:200] + "..." if len(description) > 200 else description)

        body = "\n".join(body_parts) or f"Event: {event.type}"

        # Extract fields
        fields = {}
        for key in ["ticket_id", "pr_url", "assignee", "score", "status"]:
            if value := event.payload.get(key):
                fields[key.replace("_", " ").title()] = str(value)

        # Build actions
        actions = []
        if url := event.payload.get("url"):
            actions.append({"text": "View", "url": url})
        if pr_url := event.payload.get("pr_url"):
            actions.append({"text": "View PR", "url": pr_url})

        return NotificationMessage(
            title=title,
            body=body,
            priority=priority,
            fields=fields,
            actions=actions,
            event_type=event.type,
            event_id=event.id,
            organization_id=event.organization_id,
            timestamp=event.timestamp,
        )

    async def notify(
        self,
        event: Event,
        providers: list[str] | None = None,
    ) -> dict[str, bool]:
        """
        Send notification for an event.

        Args:
            event: The event to notify about
            providers: List of provider names, or None for defaults

        Returns:
            Dict of provider name to success status
        """
        message = self.event_to_message(event)
        provider_names = providers or self._default_providers

        results = {}
        tasks = []

        for name in provider_names:
            if provider := self._providers.get(name):
                tasks.append((name, provider.send(message)))

        if tasks:
            for name, task in tasks:
                try:
                    results[name] = await task
                except Exception as e:
                    logger.error("notification_error", provider=name, error=str(e))
                    results[name] = False

        return results

    async def notify_all(self, event: Event) -> dict[str, bool]:
        """Send notification to all registered providers."""
        return await self.notify(event, list(self._providers.keys()))

    async def send_message(
        self,
        message: NotificationMessage,
        providers: list[str] | None = None,
    ) -> dict[str, bool]:
        """Send a custom message to providers."""
        provider_names = providers or self._default_providers
        results = {}

        for name in provider_names:
            if provider := self._providers.get(name):
                try:
                    results[name] = await provider.send(message)
                except Exception as e:
                    logger.error("notification_error", provider=name, error=str(e))
                    results[name] = False

        return results


# Global notification manager instance
notification_manager = NotificationManager()


async def setup_notifications(org_config: dict[str, Any]) -> None:
    """
    Set up notification providers from organization config.

    Config format:
        {
            "notifications": {
                "slack": {
                    "enabled": true,
                    "webhook_url": "...",
                    "default": true
                },
                "teams": {...},
                "discord": {...},
                "webhook": {...}
            }
        }
    """
    notifications_config = org_config.get("notifications", {})

    provider_classes = {
        "slack": SlackProvider,
        "teams": TeamsProvider,
        "discord": DiscordProvider,
        "webhook": GenericWebhookProvider,
    }

    for name, config in notifications_config.items():
        if not config.get("enabled", True):
            continue

        if provider_class := provider_classes.get(name):
            provider = provider_class(config)
            is_default = config.get("default", False)
            notification_manager.register_provider(name, provider, default=is_default)
