# SPDX-License-Identifier: MIT
"""
Webhook Management System

Manages webhook subscriptions, delivery, and retries.
"""

from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any
from uuid import UUID, uuid4


class WebhookEventType(str, Enum):
    """Webhook event types."""

    # Task events
    TASK_CREATED = "task.created"
    TASK_STARTED = "task.started"
    TASK_PROGRESS = "task.progress"
    TASK_COMPLETED = "task.completed"
    TASK_FAILED = "task.failed"
    TASK_CANCELLED = "task.cancelled"
    TASK_TIMEOUT = "task.timeout"

    # Decision events
    DECISION_STARTED = "decision.started"
    DECISION_PROGRESS = "decision.progress"
    DECISION_COMPLETED = "decision.completed"
    DECISION_FAILED = "decision.failed"

    # Memory events
    MEMORY_CREATED = "memory.created"
    MEMORY_UPDATED = "memory.updated"
    MEMORY_DELETED = "memory.deleted"

    # Health events
    HEALTH_DEGRADED = "health.degraded"
    HEALTH_RECOVERED = "health.recovered"
    HEALTH_UPDATE = "health.update"

    # PR events
    PR_CREATED = "pr.created"
    PR_MERGED = "pr.merged"
    PR_CLOSED = "pr.closed"
    PR_REVIEW_REQUESTED = "pr.review_requested"

    # Integration events
    INTEGRATION_CONNECTED = "integration.connected"
    INTEGRATION_DISCONNECTED = "integration.disconnected"
    INTEGRATION_ERROR = "integration.error"

    # Billing events
    QUOTA_WARNING = "quota.warning"
    QUOTA_EXCEEDED = "quota.exceeded"


class DeliveryStatus(str, Enum):
    """Webhook delivery status."""

    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"
    RETRYING = "retrying"


@dataclass
class WebhookEvent:
    """A webhook event."""

    id: UUID
    event_type: WebhookEventType
    organization_id: UUID
    created_at: datetime
    payload: dict[str, Any]
    idempotency_key: str | None = None
    event_id: UUID | None = None
    causation_id: UUID | None = None
    correlation_id: UUID | None = None

    def __post_init__(self) -> None:
        if self.event_id is None:
            self.event_id = self.id


@dataclass
class WebhookSubscription:
    """A webhook subscription."""

    id: UUID
    organization_id: UUID
    url: str
    events: list[str]  # Event patterns, "*" for all
    secret: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    # Metadata
    description: str | None = None
    headers: dict[str, str] = field(default_factory=dict)

    # Health
    last_delivery_at: datetime | None = None
    failure_count: int = 0
    disabled_reason: str | None = None


@dataclass
class WebhookDelivery:
    """Record of a webhook delivery attempt."""

    id: UUID
    subscription_id: UUID
    event_id: UUID
    status: DeliveryStatus
    created_at: datetime

    # Request
    request_url: str
    request_headers: dict[str, str]
    request_body: str

    # Response
    response_status_code: int | None = None
    response_body: str | None = None
    response_time_ms: int | None = None

    # Retry info
    attempt_number: int = 1
    next_retry_at: datetime | None = None
    error_message: str | None = None


class WebhookManager:
    """
    Manages webhook subscriptions and deliveries.

    Features:
    - Subscription management
    - Event filtering
    - HMAC signature verification
    - Automatic retries with backoff
    - Delivery logging
    - Health monitoring
    """

    def __init__(
        self,
        max_retries: int = 5,
        retry_delays: list[int] | None = None,  # Seconds
        max_payload_size: int = 256 * 1024,  # 256KB
    ) -> None:
        self.max_retries = max_retries
        self.retry_delays = retry_delays or [60, 300, 900, 3600, 7200]  # 1m, 5m, 15m, 1h, 2h
        self.max_payload_size = max_payload_size

        # Storage (would be database in production)
        self._subscriptions: dict[UUID, WebhookSubscription] = {}
        self._deliveries: list[WebhookDelivery] = []
        self._pending_events: list[WebhookEvent] = []
        self._idempotency_index: dict[str, UUID] = {}

        # Signature settings
        self._signature_header = "X-JiraFlow-Signature"
        self._signature_algorithm = "sha256"

    def create_subscription(
        self,
        organization_id: UUID | None,
        url: str,
        events: list[str] | None = None,
        secret: str | None = None,
        description: str | None = None,
        headers: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Create a new webhook subscription."""
        subscription_id = uuid4()
        now = datetime.now(UTC)

        # Generate secret if not provided
        if not secret:
            secret = hashlib.sha256(str(uuid4()).encode()).hexdigest()[:32]

        subscription = WebhookSubscription(
            id=subscription_id,
            organization_id=organization_id or UUID(int=0),
            url=url,
            events=events or ["*"],
            secret=secret,
            is_active=True,
            created_at=now,
            updated_at=now,
            description=description,
            headers=headers or {},
        )

        self._subscriptions[subscription_id] = subscription

        return {
            "id": str(subscription_id),
            "url": url,
            "events": subscription.events,
            "secret": secret,
            "is_active": True,
            "created_at": now.isoformat(),
        }

    def update_subscription(
        self,
        subscription_id: UUID,
        url: str | None = None,
        events: list[str] | None = None,
        is_active: bool | None = None,
        headers: dict[str, str] | None = None,
    ) -> WebhookSubscription | None:
        """Update a webhook subscription."""
        subscription = self._subscriptions.get(subscription_id)
        if not subscription:
            return None

        if url is not None:
            subscription.url = url
        if events is not None:
            subscription.events = events
        if is_active is not None:
            subscription.is_active = is_active
            if is_active:
                subscription.failure_count = 0
                subscription.disabled_reason = None
        if headers is not None:
            subscription.headers = headers

        subscription.updated_at = datetime.now(UTC)

        return subscription

    def delete_subscription(self, subscription_id: UUID) -> bool:
        """Delete a webhook subscription."""
        if subscription_id in self._subscriptions:
            del self._subscriptions[subscription_id]
            return True
        return False

    def list_subscriptions(
        self,
        organization_id: UUID | None = None,
    ) -> list[dict[str, Any]]:
        """List webhook subscriptions."""
        subscriptions = list(self._subscriptions.values())

        if organization_id:
            subscriptions = [s for s in subscriptions if s.organization_id == organization_id]

        return [
            {
                "id": str(s.id),
                "url": s.url,
                "events": s.events,
                "is_active": s.is_active,
                "created_at": s.created_at.isoformat(),
                "last_delivery_at": s.last_delivery_at.isoformat() if s.last_delivery_at else None,
                "failure_count": s.failure_count,
            }
            for s in subscriptions
        ]

    async def emit_event(
        self,
        event_type: WebhookEventType,
        organization_id: UUID,
        payload: dict[str, Any],
        idempotency_key: str | None = None,
        event_id: UUID | None = None,
        causation_id: UUID | None = None,
        correlation_id: UUID | None = None,
    ) -> WebhookEvent:
        """Emit a webhook event."""
        event_id = event_id or uuid4()
        idempotency_key = idempotency_key or str(uuid4())

        # Idempotency-safe emission: return existing event for same idempotency key.
        if idempotency_key in self._idempotency_index:
            existing_id = self._idempotency_index[idempotency_key]
            for existing in self._pending_events:
                if existing.id == existing_id:
                    return existing

        event = WebhookEvent(
            id=event_id,
            event_type=event_type,
            organization_id=organization_id,
            created_at=datetime.now(UTC),
            payload=payload,
            idempotency_key=idempotency_key,
            causation_id=causation_id,
            correlation_id=correlation_id,
            event_id=event_id,
        )

        self._pending_events.append(event)
        self._idempotency_index[idempotency_key] = event.id

        # Find matching subscriptions
        matching_subscriptions = self._find_matching_subscriptions(
            organization_id,
            event_type,
        )

        # Queue deliveries
        for subscription in matching_subscriptions:
            await self._queue_delivery(event, subscription)

        return event

    async def process_pending_deliveries(self) -> int:
        """Process pending webhook deliveries."""
        now = datetime.now(UTC)
        processed = 0

        # Get deliveries ready to process
        ready_deliveries = [
            d
            for d in self._deliveries
            if d.status in (DeliveryStatus.PENDING, DeliveryStatus.RETRYING)
            and (d.next_retry_at is None or d.next_retry_at <= now)
        ]

        for delivery in ready_deliveries:
            success = await self._attempt_delivery(delivery)
            processed += 1

            if success:
                delivery.status = DeliveryStatus.SUCCESS
                subscription = self._subscriptions.get(delivery.subscription_id)
                if subscription:
                    subscription.last_delivery_at = now
                    subscription.failure_count = 0
            else:
                delivery.attempt_number += 1
                if delivery.attempt_number <= self.max_retries:
                    delivery.status = DeliveryStatus.RETRYING
                    delay = self.retry_delays[
                        min(delivery.attempt_number - 1, len(self.retry_delays) - 1)
                    ]
                    delivery.next_retry_at = now + timedelta(seconds=delay)
                else:
                    delivery.status = DeliveryStatus.FAILED
                    # Disable subscription after too many failures
                    subscription = self._subscriptions.get(delivery.subscription_id)
                    if subscription:
                        subscription.failure_count += 1
                        if subscription.failure_count >= 10:
                            subscription.is_active = False
                            subscription.disabled_reason = "Too many delivery failures"

        return processed

    def get_delivery_history(
        self,
        subscription_id: UUID | None = None,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Get webhook delivery history."""
        deliveries = self._deliveries

        if subscription_id:
            deliveries = [d for d in deliveries if d.subscription_id == subscription_id]

        # Sort by created_at descending
        deliveries = sorted(deliveries, key=lambda d: d.created_at, reverse=True)[:limit]

        return [
            {
                "id": str(d.id),
                "subscription_id": str(d.subscription_id),
                "event_id": str(d.event_id),
                "status": d.status.value,
                "created_at": d.created_at.isoformat(),
                "response_status_code": d.response_status_code,
                "response_time_ms": d.response_time_ms,
                "attempt_number": d.attempt_number,
                "error_message": d.error_message,
            }
            for d in deliveries
        ]

    def generate_signature(self, payload: str, secret: str) -> str:
        """Generate HMAC signature for payload."""
        signature = hmac.new(
            secret.encode(),
            payload.encode(),
            hashlib.sha256,
        ).hexdigest()
        return f"sha256={signature}"

    def verify_signature(self, payload: str, signature: str, secret: str) -> bool:
        """Verify HMAC signature."""
        expected = self.generate_signature(payload, secret)
        return hmac.compare_digest(signature, expected)

    # Private methods

    def _find_matching_subscriptions(
        self,
        organization_id: UUID,
        event_type: WebhookEventType,
    ) -> list[WebhookSubscription]:
        """Find subscriptions matching an event."""
        matching = []

        for subscription in self._subscriptions.values():
            if not subscription.is_active:
                continue

            if subscription.organization_id != organization_id:
                continue

            # Check event patterns
            event_str = event_type.value
            for pattern in subscription.events:
                if pattern == "*":
                    matching.append(subscription)
                    break
                elif pattern.endswith("*"):
                    prefix = pattern[:-1]
                    if event_str.startswith(prefix):
                        matching.append(subscription)
                        break
                elif pattern == event_str:
                    matching.append(subscription)
                    break

        return matching

    async def _queue_delivery(
        self,
        event: WebhookEvent,
        subscription: WebhookSubscription,
    ) -> WebhookDelivery:
        """Queue a delivery for an event."""
        import json

        # Build payload
        payload_dict = {
            "id": str(event.id),
            "event_id": str(event.event_id) if event.event_id else str(event.id),
            "event": event.event_type.value,
            "created_at": event.created_at.isoformat(),
            "data": event.payload,
            "causation_id": str(event.causation_id) if event.causation_id else None,
            "correlation_id": str(event.correlation_id) if event.correlation_id else None,
            "idempotency_key": event.idempotency_key,
        }
        payload_str = json.dumps(payload_dict)

        # Build headers
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "JiraFlow-Webhook/1.0",
            "X-JiraFlow-Event": event.event_type.value,
            "X-JiraFlow-Delivery": str(uuid4()),
        }

        # Add signature if secret configured
        if subscription.secret:
            headers[self._signature_header] = self.generate_signature(
                payload_str,
                subscription.secret,
            )

        # Add custom headers
        headers.update(subscription.headers)

        delivery = WebhookDelivery(
            id=uuid4(),
            subscription_id=subscription.id,
            event_id=event.id,
            status=DeliveryStatus.PENDING,
            created_at=datetime.now(UTC),
            request_url=subscription.url,
            request_headers=headers,
            request_body=payload_str,
        )

        self._deliveries.append(delivery)

        return delivery

    async def _attempt_delivery(self, delivery: WebhookDelivery) -> bool:
        """Attempt to deliver a webhook."""
        import time

        start_time = time.time()

        try:
            # Would use httpx.AsyncClient for actual HTTP request
            # Placeholder implementation
            response_status = 200
            response_body = '{"ok": true}'

            delivery.response_status_code = response_status
            delivery.response_body = response_body[:1000]  # Truncate
            delivery.response_time_ms = int((time.time() - start_time) * 1000)

            return 200 <= response_status < 300

        except Exception as e:
            delivery.error_message = str(e)
            delivery.response_time_ms = int((time.time() - start_time) * 1000)
            return False
