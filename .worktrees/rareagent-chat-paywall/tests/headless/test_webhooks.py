import json
from uuid import uuid4

import pytest

from jiraflow.headless.webhooks import WebhookEventType, WebhookManager


@pytest.mark.asyncio
async def test_emit_event_includes_workflow_event_ids_and_metadata() -> None:
    """Task/decision/memory/health events include id/correlation/causation metadata."""
    manager = WebhookManager()
    org_id = uuid4()
    manager.create_subscription(org_id, "https://example.com/webhook")

    causation_id = uuid4()
    correlation_id = uuid4()
    explicit_event_id = uuid4()
    event = await manager.emit_event(
        WebhookEventType.TASK_COMPLETED,
        org_id,
        {"status": "done"},
        idempotency_key="idempo-1",
        event_id=explicit_event_id,
        causation_id=causation_id,
        correlation_id=correlation_id,
    )

    assert event.id == explicit_event_id
    assert event.event_id == explicit_event_id
    assert event.causation_id == causation_id
    assert event.correlation_id == correlation_id

    # Metadata is included in the queued payload.
    payload = json.loads(manager._deliveries[0].request_body)
    assert payload["event_id"] == str(explicit_event_id)
    assert payload["causation_id"] == str(causation_id)
    assert payload["correlation_id"] == str(correlation_id)


@pytest.mark.asyncio
async def test_emit_event_is_idempotent_per_key() -> None:
    """Emitting the same idempotency key does not create duplicate deliveries."""
    manager = WebhookManager()
    org_id = uuid4()
    manager.create_subscription(org_id, "https://example.com/webhook")

    event_1 = await manager.emit_event(
        WebhookEventType.MEMORY_CREATED,
        org_id,
        {"value": "x"},
        idempotency_key="workflow-duplicate",
    )
    event_2 = await manager.emit_event(
        WebhookEventType.MEMORY_CREATED,
        org_id,
        {"value": "y"},
        idempotency_key="workflow-duplicate",
    )

    assert event_1.id == event_2.id
    assert event_1.event_id == event_2.event_id
    assert len(manager._pending_events) == 1
    assert len(manager._deliveries) == 1


@pytest.mark.asyncio
async def test_decision_memory_health_event_types_are_emittable() -> None:
    """Manager emits decision/memory/health lifecycle events with idempotent keys."""
    manager = WebhookManager()
    org_id = uuid4()
    manager.create_subscription(org_id, "https://example.com/webhook")

    emitted_types = [
        WebhookEventType.DECISION_COMPLETED,
        WebhookEventType.MEMORY_UPDATED,
        WebhookEventType.HEALTH_RECOVERED,
    ]

    for index, event_type in enumerate(emitted_types):
        await manager.emit_event(
            event_type,
            org_id,
            {"step": index},
            idempotency_key=f"{event_type.value}:{index}",
        )

    assert len(manager._pending_events) == len(emitted_types)
    assert len(manager._deliveries) == len(emitted_types)

    emitted_values = {event.event_type for event in manager._pending_events}
    assert WebhookEventType.DECISION_COMPLETED in emitted_values
    assert WebhookEventType.MEMORY_UPDATED in emitted_values
    assert WebhookEventType.HEALTH_RECOVERED in emitted_values


# Real-time events should also expose workflow trace IDs used by downstream consumers.
def test_realtime_event_has_event_id_and_causal_fields() -> None:
    from jiraflow.realtime.events import Event, EventType

    event = Event(type=EventType.HEALTH_UPDATE)
    payload = event.model_dump()

    assert event.event_id == event.id
    assert event.causation_id is None
    assert event.correlation_id is None
    assert "event_id" in payload
    assert "causation_id" in payload
    assert "correlation_id" in payload

    # Backward-compatible primary identifier is still present.
    assert "id" in payload
