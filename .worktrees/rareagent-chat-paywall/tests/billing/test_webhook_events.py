from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from jiraflow.billing.webhook_events import (
    ProcessedWebhookEventModel,
    cleanup_processed_webhook_events,
)


@pytest.mark.asyncio
async def test_cleanup_processed_webhook_events_deletes_old_rows(db_session):
    # Create one old and one recent record.
    old = ProcessedWebhookEventModel(
        event_id="evt_old",
        event_type="invoice.paid",
        received_at=datetime.utcnow() - timedelta(days=60),
    )
    recent = ProcessedWebhookEventModel(
        event_id="evt_recent",
        event_type="invoice.paid",
        received_at=datetime.utcnow() - timedelta(days=5),
    )

    db_session.add_all([old, recent])
    await db_session.commit()

    deleted = await cleanup_processed_webhook_events(db_session, max_age_days=45)
    assert deleted == 1

    remaining = (await db_session.get(ProcessedWebhookEventModel, recent.id))
    assert remaining is not None

    gone = (await db_session.get(ProcessedWebhookEventModel, old.id))
    assert gone is None
