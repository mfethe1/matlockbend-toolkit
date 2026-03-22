"""
Real-time event definitions for WebSocket streaming.
"""

from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class EventType(str, Enum):
    """Types of real-time events."""

    # Triage events
    TRIAGE_STARTED = "triage.started"
    TRIAGE_PROGRESS = "triage.progress"
    TRIAGE_COMPLETED = "triage.completed"
    TRIAGE_FAILED = "triage.failed"

    # Agent events
    AGENT_ASSIGNED = "agent.assigned"
    AGENT_STARTED = "agent.started"
    AGENT_PROGRESS = "agent.progress"
    AGENT_COMPLETED = "agent.completed"
    AGENT_FAILED = "agent.failed"

    # Ticket events
    TICKET_CREATED = "ticket.created"
    TICKET_UPDATED = "ticket.updated"
    TICKET_TRANSITIONED = "ticket.transitioned"
    TICKET_COMMENTED = "ticket.commented"

    # PR events
    PR_CREATED = "pr.created"
    PR_UPDATED = "pr.updated"
    PR_MERGED = "pr.merged"
    PR_CLOSED = "pr.closed"

    # Decision events
    DECISION_STARTED = "decision.started"
    DECISION_PROGRESS = "decision.progress"
    DECISION_COMPLETED = "decision.completed"
    DECISION_FAILED = "decision.failed"

    # Memory events
    MEMORY_CREATED = "memory.created"
    MEMORY_UPDATED = "memory.updated"
    MEMORY_DELETED = "memory.deleted"

    # System events
    NOTIFICATION = "notification"
    SYNC_STARTED = "sync.started"
    SYNC_COMPLETED = "sync.completed"
    HEALTH_UPDATE = "health.update"
    HEALTH_DEGRADED = "health.degraded"
    HEALTH_RECOVERED = "health.recovered"


class Event(BaseModel):
    """Base event model for real-time streaming."""

    event_id: UUID = Field(default_factory=uuid4)
    id: UUID | None = None
    type: EventType
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    organization_id: UUID | None = None
    user_id: UUID | None = None
    causation_id: UUID | None = None
    correlation_id: UUID | None = None
    data: dict[str, Any] = Field(default_factory=dict)

    def model_post_init(self, __context: object | None = None) -> None:
        if self.id is None:
            object.__setattr__(self, "id", self.event_id)
        else:
            object.__setattr__(self, "event_id", self.id)

    def to_sse(self) -> str:
        """Format as Server-Sent Event."""
        return f"event: {self.type.value}\ndata: {self.model_dump_json()}\n\n"


class TriageEvent(Event):
    """Triage-specific event with progress tracking."""

    ticket_id: str
    progress: float = 0.0  # 0-100
    current_step: str = ""
    scores: dict[str, float] = Field(default_factory=dict)


class AgentEvent(Event):
    """Agent task event with detailed status."""

    ticket_id: str
    agent_id: str
    task_type: str  # analyze, fix, test, pr
    progress: float = 0.0
    current_action: str = ""
    files_modified: list[str] = Field(default_factory=list)
    logs: list[str] = Field(default_factory=list)


class TicketEvent(Event):
    """Ticket change event."""

    ticket_id: str
    project_key: str
    change_type: str  # created, updated, transitioned
    old_value: Any = None
    new_value: Any = None
    changed_by: str | None = None


class PREvent(Event):
    """Pull request event."""

    ticket_id: str
    pr_number: int
    pr_url: str
    repository: str
    branch: str
    status: str  # open, merged, closed
    checks_status: str | None = None  # pending, success, failure


class NotificationEvent(Event):
    """User notification event."""

    title: str
    message: str
    priority: str = "medium"
    action_url: str | None = None
    category: str = "system"
