"""
Automation triggers for initiating workflows.
"""

from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class TriggerType(str, Enum):
    """Types of automation triggers."""

    # Ticket events
    TICKET_CREATED = "ticket_created"
    TICKET_UPDATED = "ticket_updated"
    TICKET_TRANSITIONED = "ticket_transitioned"
    TICKET_ASSIGNED = "ticket_assigned"
    TICKET_COMMENTED = "ticket_commented"

    # Triage events
    TRIAGE_COMPLETED = "triage_completed"
    TRIAGE_SCORE_THRESHOLD = "triage_score_threshold"
    AUTOMATION_READY = "automation_ready"

    # Agent events
    AGENT_COMPLETED = "agent_completed"
    AGENT_FAILED = "agent_failed"
    PR_CREATED = "pr_created"
    PR_MERGED = "pr_merged"

    # Time-based
    SCHEDULE = "schedule"  # Cron-based
    DELAY = "delay"  # After X time
    SLA_BREACH = "sla_breach"  # SLA about to breach

    # Manual
    MANUAL = "manual"  # User-initiated
    API = "api"  # API-initiated


class Trigger(BaseModel):
    """Trigger configuration for a workflow."""

    type: TriggerType
    config: dict[str, Any] = Field(default_factory=dict)
    filters: dict[str, Any] = Field(default_factory=dict)  # Pre-filter events


class ScheduleTrigger(Trigger):
    """Cron-based scheduled trigger."""

    type: TriggerType = TriggerType.SCHEDULE
    cron_expression: str  # e.g., "0 9 * * 1-5" (9am weekdays)
    timezone: str = "UTC"


class ThresholdTrigger(Trigger):
    """Threshold-based trigger."""

    type: TriggerType = TriggerType.TRIAGE_SCORE_THRESHOLD
    metric: str
    operator: str  # gt, lt, gte, lte, eq
    threshold: float


class TriggerEvent(BaseModel):
    """An event that can trigger automation."""

    id: str
    trigger_type: TriggerType
    organization_id: UUID
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    source: str  # jira, github, system, user
    data: dict[str, Any] = Field(default_factory=dict)

    # Context for rule evaluation
    context: dict[str, Any] = Field(default_factory=dict)


class TriggerHistory(BaseModel):
    """History of trigger executions."""

    id: str
    rule_id: str
    trigger_event_id: str
    organization_id: UUID
    triggered_at: datetime
    completed_at: datetime | None = None
    status: str  # pending, running, completed, failed
    actions_executed: list[dict[str, Any]] = Field(default_factory=list)
    error: str | None = None
