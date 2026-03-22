"""
Event sourcing system for complete audit trail and state reconstruction.
"""

from collections.abc import Callable
from datetime import datetime
from enum import Enum
from typing import Any, Generic, TypeVar
from uuid import UUID, uuid4

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()

T = TypeVar("T")


class EventType(str, Enum):
    """Types of domain events."""

    # Ticket events
    TICKET_CREATED = "ticket.created"
    TICKET_UPDATED = "ticket.updated"
    TICKET_DELETED = "ticket.deleted"
    TICKET_ASSIGNED = "ticket.assigned"
    TICKET_STATUS_CHANGED = "ticket.status_changed"
    TICKET_PRIORITY_CHANGED = "ticket.priority_changed"
    TICKET_COMMENTED = "ticket.commented"

    # Triage events
    TRIAGE_STARTED = "triage.started"
    TRIAGE_COMPLETED = "triage.completed"
    TRIAGE_FAILED = "triage.failed"

    # Agent events
    AGENT_DISPATCHED = "agent.dispatched"
    AGENT_STARTED = "agent.started"
    AGENT_COMPLETED = "agent.completed"
    AGENT_FAILED = "agent.failed"

    # PR events
    PR_CREATED = "pr.created"
    PR_UPDATED = "pr.updated"
    PR_MERGED = "pr.merged"
    PR_CLOSED = "pr.closed"

    # Organization events
    ORG_CREATED = "org.created"
    ORG_UPDATED = "org.updated"
    ORG_MEMBER_ADDED = "org.member_added"
    ORG_MEMBER_REMOVED = "org.member_removed"

    # Integration events
    INTEGRATION_CONNECTED = "integration.connected"
    INTEGRATION_DISCONNECTED = "integration.disconnected"
    WEBHOOK_RECEIVED = "webhook.received"


class DomainEvent(BaseModel):
    """
    Base domain event with metadata.

    All state changes are captured as events for:
    - Complete audit trail
    - State reconstruction
    - Event replay
    - Analytics
    """

    event_id: UUID = Field(default_factory=uuid4)
    event_type: EventType
    aggregate_type: str  # ticket, organization, etc.
    aggregate_id: str
    version: int = 1
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    actor_id: UUID | None = None
    actor_type: str = "user"  # user, system, agent
    organization_id: UUID | None = None
    correlation_id: UUID | None = None  # Links related events
    causation_id: UUID | None = None  # Event that caused this event
    data: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)

    def to_json(self) -> str:
        """Serialize event to JSON."""
        return self.model_dump_json()

    @classmethod
    def from_json(cls, json_str: str) -> "DomainEvent":
        """Deserialize event from JSON."""
        return cls.model_validate_json(json_str)


class EventStore:
    """
    Append-only event store for domain events.

    Features:
    - Append-only storage
    - Event versioning
    - Optimistic concurrency
    - Event replay
    - Snapshotting
    """

    def __init__(self):
        self._events: dict[str, list[DomainEvent]] = {}
        self._snapshots: dict[str, tuple[int, dict[str, Any]]] = {}
        self._subscribers: dict[EventType, list[Callable]] = {}
        self._global_subscribers: list[Callable] = []

    async def append(
        self,
        event: DomainEvent,
        expected_version: int | None = None,
    ) -> None:
        """
        Append an event to the store.

        Args:
            event: Event to append
            expected_version: Expected current version (optimistic concurrency)

        Raises:
            ConcurrencyError: If version mismatch
        """
        stream_id = f"{event.aggregate_type}:{event.aggregate_id}"

        if stream_id not in self._events:
            self._events[stream_id] = []

        current_version = len(self._events[stream_id])

        if expected_version is not None and current_version != expected_version:
            raise ConcurrencyError(f"Expected version {expected_version}, got {current_version}")

        event.version = current_version + 1
        self._events[stream_id].append(event)

        logger.info(
            "event_appended",
            event_type=event.event_type.value,
            aggregate_type=event.aggregate_type,
            aggregate_id=event.aggregate_id,
            version=event.version,
        )

        # Notify subscribers
        await self._notify_subscribers(event)

    async def get_events(
        self,
        aggregate_type: str,
        aggregate_id: str,
        from_version: int = 0,
        to_version: int | None = None,
    ) -> list[DomainEvent]:
        """
        Get events for an aggregate.

        Args:
            aggregate_type: Type of aggregate
            aggregate_id: Aggregate identifier
            from_version: Start version (inclusive)
            to_version: End version (inclusive)

        Returns:
            List of events
        """
        stream_id = f"{aggregate_type}:{aggregate_id}"
        events = self._events.get(stream_id, [])

        if to_version is None:
            to_version = len(events)

        return [e for e in events if from_version <= e.version <= to_version]

    async def get_all_events(
        self,
        event_types: list[EventType] | None = None,
        from_timestamp: datetime | None = None,
        to_timestamp: datetime | None = None,
        limit: int = 1000,
    ) -> list[DomainEvent]:
        """
        Get all events across aggregates.

        Useful for projections and analytics.
        """
        all_events = []

        for events in self._events.values():
            for event in events:
                if event_types and event.event_type not in event_types:
                    continue
                if from_timestamp and event.timestamp < from_timestamp:
                    continue
                if to_timestamp and event.timestamp > to_timestamp:
                    continue
                all_events.append(event)

        all_events.sort(key=lambda e: e.timestamp)
        return all_events[:limit]

    def subscribe(
        self,
        event_type: EventType | None,
        handler: Callable[[DomainEvent], Any],
    ) -> None:
        """
        Subscribe to events.

        Args:
            event_type: Specific event type or None for all events
            handler: Callback function
        """
        if event_type is None:
            self._global_subscribers.append(handler)
        else:
            if event_type not in self._subscribers:
                self._subscribers[event_type] = []
            self._subscribers[event_type].append(handler)

    async def _notify_subscribers(self, event: DomainEvent) -> None:
        """Notify all relevant subscribers of an event."""
        # Global subscribers
        for handler in self._global_subscribers:
            try:
                result = handler(event)
                if hasattr(result, "__await__"):
                    await result
            except Exception as e:
                logger.error("subscriber_error", error=str(e))

        # Type-specific subscribers
        if event.event_type in self._subscribers:
            for handler in self._subscribers[event.event_type]:
                try:
                    result = handler(event)
                    if hasattr(result, "__await__"):
                        await result
                except Exception as e:
                    logger.error("subscriber_error", error=str(e))

    async def save_snapshot(
        self,
        aggregate_type: str,
        aggregate_id: str,
        state: dict[str, Any],
        version: int,
    ) -> None:
        """Save a snapshot for faster state reconstruction."""
        stream_id = f"{aggregate_type}:{aggregate_id}"
        self._snapshots[stream_id] = (version, state)

        logger.info(
            "snapshot_saved",
            aggregate_type=aggregate_type,
            aggregate_id=aggregate_id,
            version=version,
        )

    async def get_snapshot(
        self,
        aggregate_type: str,
        aggregate_id: str,
    ) -> tuple[int, dict[str, Any]] | None:
        """Get the latest snapshot for an aggregate."""
        stream_id = f"{aggregate_type}:{aggregate_id}"
        return self._snapshots.get(stream_id)


class Aggregate(Generic[T]):
    """
    Base class for event-sourced aggregates.

    Aggregates maintain state by applying events.
    """

    def __init__(self, aggregate_id: str):
        self.aggregate_id = aggregate_id
        self.version = 0
        self._pending_events: list[DomainEvent] = []

    @property
    def aggregate_type(self) -> str:
        """Return the aggregate type name."""
        return self.__class__.__name__.lower()

    def apply(self, event: DomainEvent) -> None:
        """
        Apply an event to update state.

        Override in subclasses to handle specific events.
        """
        handler_name = f"_apply_{event.event_type.value.replace('.', '_')}"
        handler = getattr(self, handler_name, None)

        if handler:
            handler(event)

        self.version = event.version

    def raise_event(
        self,
        event_type: EventType,
        data: dict[str, Any],
        actor_id: UUID | None = None,
        organization_id: UUID | None = None,
    ) -> DomainEvent:
        """
        Raise a new domain event.

        The event is applied immediately and queued for persistence.
        """
        event = DomainEvent(
            event_type=event_type,
            aggregate_type=self.aggregate_type,
            aggregate_id=self.aggregate_id,
            version=self.version + 1,
            actor_id=actor_id,
            organization_id=organization_id,
            data=data,
        )

        self.apply(event)
        self._pending_events.append(event)

        return event

    def get_pending_events(self) -> list[DomainEvent]:
        """Get events that need to be persisted."""
        return self._pending_events.copy()

    def clear_pending_events(self) -> None:
        """Clear pending events after persistence."""
        self._pending_events.clear()

    @classmethod
    async def load(
        cls,
        aggregate_id: str,
        event_store: EventStore,
    ) -> "Aggregate":
        """
        Load aggregate from event store.

        Reconstructs state by replaying events.
        """
        instance = cls(aggregate_id)

        # Try to load from snapshot first
        snapshot = await event_store.get_snapshot(
            instance.aggregate_type,
            aggregate_id,
        )

        from_version = 0
        if snapshot:
            from_version, state = snapshot
            instance._restore_from_snapshot(state)
            instance.version = from_version

        # Replay events since snapshot
        events = await event_store.get_events(
            instance.aggregate_type,
            aggregate_id,
            from_version=from_version + 1,
        )

        for event in events:
            instance.apply(event)

        return instance

    def _restore_from_snapshot(self, state: dict[str, Any]) -> None:
        """Restore state from snapshot. Override in subclasses."""
        pass


class EventProjection:
    """
    Base class for event projections.

    Projections build read models from events.
    """

    def __init__(self, event_store: EventStore):
        self._event_store = event_store
        self._position = 0

    async def rebuild(self) -> None:
        """Rebuild the projection from all events."""
        events = await self._event_store.get_all_events()

        for event in events:
            await self.handle(event)
            self._position = event.version

    async def handle(self, event: DomainEvent) -> None:
        """
        Handle an event to update the projection.

        Override in subclasses.
        """
        handler_name = f"_handle_{event.event_type.value.replace('.', '_')}"
        handler = getattr(self, handler_name, None)

        if handler:
            result = handler(event)
            if hasattr(result, "__await__"):
                await result


class ConcurrencyError(Exception):
    """Raised when optimistic concurrency check fails."""

    pass


# Global event store instance
event_store = EventStore()
