"""
Webhook replay module for debugging and recovery.
Stores webhook payloads and allows replaying them for debugging.
"""

import asyncio
import hashlib
import json
from collections.abc import AsyncGenerator
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any
from uuid import uuid4

import structlog
from pydantic import BaseModel, Field
from sqlalchemy import Column, DateTime, Index, String, Text
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.future import select
from sqlalchemy.orm import declarative_base

from jiraflow.core.database import get_session

logger = structlog.get_logger()

Base = declarative_base()


class WebhookStatus(str, Enum):
    """Webhook delivery status."""

    PENDING = "pending"
    PROCESSING = "processing"
    DELIVERED = "delivered"
    FAILED = "failed"
    REPLAYING = "replaying"


class WebhookSource(str, Enum):
    """Webhook source."""

    JIRA = "jira"
    GITHUB = "github"
    STRIPE = "stripe"
    CUSTOM = "custom"


class WebhookRecord(Base):
    """Database model for webhook storage."""

    __tablename__ = "webhook_records"

    id = Column(String(36), primary_key=True)
    organization_id = Column(String(36), nullable=False, index=True)
    source = Column(SQLEnum(WebhookSource), nullable=False)
    event_type = Column(String(100), nullable=False, index=True)

    # Request data
    payload = Column(Text, nullable=False)
    headers = Column(Text, nullable=True)
    signature = Column(String(128), nullable=True)

    # Processing info
    status = Column(SQLEnum(WebhookStatus), default=WebhookStatus.PENDING)
    attempts = Column(String(10), default="0")
    last_error = Column(Text, nullable=True)

    # Timestamps
    received_at = Column(DateTime(timezone=True), default=lambda: datetime.now(UTC))
    processed_at = Column(DateTime(timezone=True), nullable=True)

    # Idempotency
    idempotency_key = Column(String(64), nullable=True, unique=True)

    __table_args__ = (
        Index("ix_webhook_org_status", "organization_id", "status"),
        Index("ix_webhook_source_type", "source", "event_type"),
        Index("ix_webhook_received", "received_at"),
    )


class WebhookPayload(BaseModel):
    """Webhook payload for API responses."""

    id: str
    organization_id: str
    source: WebhookSource
    event_type: str
    payload: dict[str, Any]
    headers: dict[str, str] = Field(default_factory=dict)
    status: WebhookStatus
    attempts: int = 0
    last_error: str | None = None
    received_at: datetime
    processed_at: datetime | None = None


class ReplayResult(BaseModel):
    """Result of webhook replay."""

    webhook_id: str
    status: WebhookStatus
    success: bool
    response: dict[str, Any] | None = None
    error: str | None = None
    duration_ms: float = 0


class WebhookStore:
    """
    Webhook storage and retrieval service.

    Features:
    - Persistent storage of all webhooks
    - Query by source, status, time range
    - Idempotency key support
    - Automatic cleanup of old records
    """

    def __init__(self, retention_days: int = 30):
        self.retention_days = retention_days

    async def store(
        self,
        organization_id: str,
        source: WebhookSource,
        event_type: str,
        payload: dict[str, Any],
        headers: dict[str, str] | None = None,
        idempotency_key: str | None = None,
    ) -> WebhookPayload:
        """
        Store a webhook for later retrieval/replay.

        Args:
            organization_id: Organization ID
            source: Webhook source
            event_type: Event type
            payload: Webhook payload
            headers: Request headers
            idempotency_key: Idempotency key for deduplication

        Returns:
            Stored webhook payload
        """
        webhook_id = str(uuid4())

        # Generate idempotency key if not provided
        if not idempotency_key:
            payload_hash = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[
                :32
            ]
            idempotency_key = f"{source.value}:{event_type}:{payload_hash}"

        record = WebhookRecord(
            id=webhook_id,
            organization_id=organization_id,
            source=source,
            event_type=event_type,
            payload=json.dumps(payload),
            headers=json.dumps(headers or {}),
            status=WebhookStatus.PENDING,
            idempotency_key=idempotency_key,
        )

        async with get_session() as session:
            session.add(record)
            await session.commit()

        logger.info(
            "webhook_stored",
            webhook_id=webhook_id,
            source=source.value,
            event_type=event_type,
        )

        return WebhookPayload(
            id=webhook_id,
            organization_id=organization_id,
            source=source,
            event_type=event_type,
            payload=payload,
            headers=headers or {},
            status=WebhookStatus.PENDING,
            received_at=datetime.now(UTC),
        )

    async def get(self, webhook_id: str) -> WebhookPayload | None:
        """Get a webhook by ID."""
        async with get_session() as session:
            result = await session.execute(
                select(WebhookRecord).where(WebhookRecord.id == webhook_id)
            )
            record = result.scalar_one_or_none()

            if not record:
                return None

            return self._to_payload(record)

    async def list(
        self,
        organization_id: str,
        source: WebhookSource | None = None,
        status: WebhookStatus | None = None,
        event_type: str | None = None,
        since: datetime | None = None,
        until: datetime | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[WebhookPayload]:
        """
        List webhooks with filtering.

        Args:
            organization_id: Organization ID
            source: Filter by source
            status: Filter by status
            event_type: Filter by event type
            since: Filter by received_at >= since
            until: Filter by received_at <= until
            limit: Maximum results
            offset: Pagination offset

        Returns:
            List of webhook payloads
        """
        async with get_session() as session:
            query = select(WebhookRecord).where(WebhookRecord.organization_id == organization_id)

            if source:
                query = query.where(WebhookRecord.source == source)
            if status:
                query = query.where(WebhookRecord.status == status)
            if event_type:
                query = query.where(WebhookRecord.event_type == event_type)
            if since:
                query = query.where(WebhookRecord.received_at >= since)
            if until:
                query = query.where(WebhookRecord.received_at <= until)

            query = query.order_by(WebhookRecord.received_at.desc())
            query = query.offset(offset).limit(limit)

            result = await session.execute(query)
            records = result.scalars().all()

            return [self._to_payload(r) for r in records]

    async def update_status(
        self,
        webhook_id: str,
        status: WebhookStatus,
        error: str | None = None,
    ) -> bool:
        """Update webhook status."""
        async with get_session() as session:
            result = await session.execute(
                select(WebhookRecord).where(WebhookRecord.id == webhook_id)
            )
            record = result.scalar_one_or_none()

            if not record:
                return False

            record.status = status
            if error:
                record.last_error = error
            if status == WebhookStatus.DELIVERED:
                record.processed_at = datetime.now(UTC)

            record.attempts = str(int(record.attempts) + 1)

            await session.commit()
            return True

    async def cleanup_old_records(self) -> int:
        """Delete records older than retention period."""
        cutoff = datetime.now(UTC) - timedelta(days=self.retention_days)

        async with get_session() as session:
            result = await session.execute(
                select(WebhookRecord).where(WebhookRecord.received_at < cutoff)
            )
            records = result.scalars().all()

            count = len(records)
            for record in records:
                await session.delete(record)

            await session.commit()

            if count > 0:
                logger.info("webhooks_cleaned_up", count=count)

            return count

    def _to_payload(self, record: WebhookRecord) -> WebhookPayload:
        """Convert DB record to payload."""
        return WebhookPayload(
            id=record.id,
            organization_id=record.organization_id,
            source=record.source,
            event_type=record.event_type,
            payload=json.loads(record.payload),
            headers=json.loads(record.headers) if record.headers else {},
            status=record.status,
            attempts=int(record.attempts),
            last_error=record.last_error,
            received_at=record.received_at,
            processed_at=record.processed_at,
        )


class WebhookReplayService:
    """
    Service for replaying webhooks.

    Usage:
        replay_service = WebhookReplayService(store, handler)

        # Replay a single webhook
        result = await replay_service.replay(webhook_id)

        # Replay failed webhooks
        async for result in replay_service.replay_failed(org_id):
            print(f"Replayed {result.webhook_id}: {result.success}")
    """

    def __init__(
        self,
        store: WebhookStore,
        handler: Any = None,  # WebhookHandler type
    ):
        self.store = store
        self.handler = handler

    async def replay(
        self,
        webhook_id: str,
        dry_run: bool = False,
    ) -> ReplayResult:
        """
        Replay a single webhook.

        Args:
            webhook_id: Webhook ID to replay
            dry_run: If True, don't actually process

        Returns:
            Replay result
        """
        import time

        start = time.time()

        webhook = await self.store.get(webhook_id)
        if not webhook:
            return ReplayResult(
                webhook_id=webhook_id,
                status=WebhookStatus.FAILED,
                success=False,
                error="Webhook not found",
            )

        if dry_run:
            return ReplayResult(
                webhook_id=webhook_id,
                status=WebhookStatus.PENDING,
                success=True,
                response={"dry_run": True, "payload": webhook.payload},
            )

        try:
            # Mark as replaying
            await self.store.update_status(webhook_id, WebhookStatus.REPLAYING)

            # Process through handler
            if self.handler:
                result = await self.handler.process(
                    source=webhook.source,
                    event_type=webhook.event_type,
                    payload=webhook.payload,
                    headers=webhook.headers,
                )
            else:
                result = {"replayed": True}

            # Mark as delivered
            await self.store.update_status(webhook_id, WebhookStatus.DELIVERED)

            return ReplayResult(
                webhook_id=webhook_id,
                status=WebhookStatus.DELIVERED,
                success=True,
                response=result,
                duration_ms=(time.time() - start) * 1000,
            )

        except Exception as e:
            error_msg = str(e)
            await self.store.update_status(webhook_id, WebhookStatus.FAILED, error=error_msg)

            logger.error("webhook_replay_failed", webhook_id=webhook_id, error=error_msg)

            return ReplayResult(
                webhook_id=webhook_id,
                status=WebhookStatus.FAILED,
                success=False,
                error=error_msg,
                duration_ms=(time.time() - start) * 1000,
            )

    async def replay_failed(
        self,
        organization_id: str,
        max_retries: int = 3,
        delay_between: float = 1.0,
    ) -> AsyncGenerator[ReplayResult, None]:
        """
        Replay all failed webhooks for an organization.

        Args:
            organization_id: Organization ID
            max_retries: Maximum retry attempts
            delay_between: Delay between replays in seconds

        Yields:
            Replay results
        """
        webhooks = await self.store.list(
            organization_id=organization_id,
            status=WebhookStatus.FAILED,
        )

        for webhook in webhooks:
            if webhook.attempts >= max_retries:
                logger.info(
                    "webhook_max_retries_exceeded",
                    webhook_id=webhook.id,
                    attempts=webhook.attempts,
                )
                continue

            result = await self.replay(webhook.id)
            yield result

            if delay_between > 0:
                await asyncio.sleep(delay_between)

    async def replay_by_event(
        self,
        organization_id: str,
        event_type: str,
        since: datetime | None = None,
    ) -> AsyncGenerator[ReplayResult, None]:
        """Replay webhooks by event type."""
        webhooks = await self.store.list(
            organization_id=organization_id,
            event_type=event_type,
            since=since,
        )

        for webhook in webhooks:
            result = await self.replay(webhook.id)
            yield result

    async def get_replay_statistics(
        self,
        organization_id: str,
    ) -> dict[str, Any]:
        """Get replay statistics for an organization."""
        stats: dict[str, int] = {
            "total": 0,
            "pending": 0,
            "delivered": 0,
            "failed": 0,
            "replaying": 0,
        }

        for status in WebhookStatus:
            webhooks = await self.store.list(
                organization_id=organization_id,
                status=status,
                limit=10000,
            )
            stats[status.value] = len(webhooks)
            stats["total"] += len(webhooks)

        return stats


# Global instances
webhook_store = WebhookStore()
webhook_replay = WebhookReplayService(webhook_store)
