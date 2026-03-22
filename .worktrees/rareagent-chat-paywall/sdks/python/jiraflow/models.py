"""
JiraFlow SDK Models

Data models for API responses.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any


class AgentStatus(str, Enum):
    """Agent run status."""
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class BatchStatus(str, Enum):
    """Batch job status."""
    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class Ticket:
    """Jira ticket representation."""
    
    id: str
    key: str
    summary: str
    description: str | None = None
    status: str | None = None
    priority: str | None = None
    assignee: str | None = None
    reporter: str | None = None
    labels: list[str] | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)


@dataclass
class TriageResult:
    """AI triage result."""
    
    ticket_id: str
    overall_score: float
    complexity: dict[str, Any]
    automation_readiness: dict[str, Any]
    risk_assessment: dict[str, Any] | None = None
    recommendations: list[str] | None = None
    estimated_effort: str | None = None
    triaged_at: datetime | None = None
    
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
    
    @property
    def is_automation_ready(self) -> bool:
        """Check if ticket is ready for automation."""
        return self.automation_readiness.get("ready", False)
    
    @property
    def complexity_level(self) -> str:
        """Get complexity level."""
        return self.complexity.get("level", "unknown")


@dataclass
class AgentRun:
    """AI agent run."""
    
    id: str
    ticket_id: str
    status: AgentStatus
    pr_url: str | None = None
    pr_number: int | None = None
    repository: str | None = None
    branch: str | None = None
    files_changed: int = 0
    lines_added: int = 0
    lines_removed: int = 0
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error: str | None = None
    
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            if key == "status" and isinstance(value, str):
                value = AgentStatus(value)
            if hasattr(self, key):
                setattr(self, key, value)
    
    @property
    def is_complete(self) -> bool:
        """Check if run is complete."""
        return self.status in (AgentStatus.COMPLETED, AgentStatus.FAILED, AgentStatus.CANCELLED)
    
    @property
    def is_successful(self) -> bool:
        """Check if run was successful."""
        return self.status == AgentStatus.COMPLETED


@dataclass
class BatchJob:
    """Batch processing job."""
    
    job_id: str
    status: BatchStatus
    total_items: int = 0
    processed_items: int = 0
    successful_items: int = 0
    failed_items: int = 0
    progress_percent: float = 0.0
    started_at: datetime | None = None
    completed_at: datetime | None = None
    
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            if key == "status" and isinstance(value, str):
                value = BatchStatus(value)
            if hasattr(self, key):
                setattr(self, key, value)
    
    @property
    def is_complete(self) -> bool:
        """Check if job is complete."""
        return self.status in (BatchStatus.COMPLETED, BatchStatus.FAILED, BatchStatus.CANCELLED)


@dataclass
class Organization:
    """Organization."""
    
    id: str
    name: str
    slug: str
    plan: str | None = None
    created_at: datetime | None = None
    
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)


@dataclass
class UsageSummary:
    """Usage summary."""
    
    period_start: datetime
    period_end: datetime
    tickets_processed: int = 0
    agent_runs: int = 0
    api_calls: int = 0
    
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
