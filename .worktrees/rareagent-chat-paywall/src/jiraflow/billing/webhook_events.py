"""Stripe webhook idempotency persistence.

Stripe can retry webhook deliveries, and network timeouts can cause duplicates.
To avoid double-processing (and, worst case, double-charging or inconsistent state),
we persist processed Stripe event IDs and short-circuit repeats.

This module intentionally stays small and self-contained so it can be imported
from the webhook route without creating circular dependencies.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from uuid import uuid4

from sqlalchemy import DateTime, String, delete
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from jiraflow.core.database import Base


class ProcessedWebhookEventModel(Base):
    """Tracks Stripe webhook event IDs we've already handled."""

    __tablename__ = "processed_webhook_events"

    id: Mapped[UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)

    # Stripe event id (evt_...) — unique for idempotency.
    event_id: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    event_type: Mapped[str] = mapped_column(String(255), nullable=False)

    # Optional organization id if present in the Stripe metadata.
    organization_id: Mapped[UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)

    received_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


async def cleanup_processed_webhook_events(session, *, max_age_days: int = 30) -> int:
    """Delete processed Stripe webhook event tracker rows older than max_age_days.

    This keeps the idempotency table from growing unbounded over time.

    Args:
        session: SQLAlchemy AsyncSession
        max_age_days: delete rows with received_at older than now - max_age_days

    Returns:
        Number of rows deleted.
    """

    cutoff = datetime.utcnow() - timedelta(days=max_age_days)
    result = await session.execute(
        delete(ProcessedWebhookEventModel).where(ProcessedWebhookEventModel.received_at < cutoff)
    )
    # SQLAlchemy returns rowcount for DELETE in many backends.
    return int(getattr(result, "rowcount", 0) or 0)
