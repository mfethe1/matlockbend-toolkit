"""
JiraFlow Python SDK

Official Python SDK for the JiraFlow API.

Usage:
    from jiraflow import JiraFlowClient

    client = JiraFlowClient(api_key="your-api-key")
    
    # Triage a ticket
    result = client.triage.analyze("PROJ-123")
    print(f"Score: {result.overall_score}")
    
    # Dispatch an agent
    run = client.agents.dispatch("PROJ-123")
    print(f"Agent run started: {run.id}")
"""

from jiraflow.client import JiraFlowClient
from jiraflow.models import (
    AgentRun,
    AgentStatus,
    BatchJob,
    Organization,
    Ticket,
    TriageResult,
    UsageSummary,
)
from jiraflow.exceptions import (
    JiraFlowError,
    AuthenticationError,
    RateLimitError,
    ValidationError,
    NotFoundError,
)

__version__ = "1.0.0"
__all__ = [
    "JiraFlowClient",
    "Ticket",
    "TriageResult",
    "AgentRun",
    "AgentStatus",
    "BatchJob",
    "Organization",
    "UsageSummary",
    "JiraFlowError",
    "AuthenticationError",
    "RateLimitError",
    "ValidationError",
    "NotFoundError",
]
