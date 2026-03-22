"""
JiraFlow Python SDK.

A client library for interacting with the JiraFlow API.

Usage:
    from jiraflow.sdk import JiraFlowClient

    client = JiraFlowClient(api_key="your_api_key")

    # List tickets
    tickets = client.tickets.list(status="open")

    # Triage a ticket
    result = client.triage.analyze("PROJ-123")

    # Create organization
    org = client.organizations.create(name="My Org", slug="my-org")
"""

from jiraflow.sdk.client import (
    AnalyticsResource,
    BaseResource,
    BillingResource,
    BulkResource,
    IntegrationsResource,
    JiraFlowClient,
    OrganizationsResource,
    TicketsResource,
    TriageResource,
)
from jiraflow.sdk.exceptions import (
    AuthenticationError,
    AuthorizationError,
    ConnectionError,
    JiraFlowError,
    NotFoundError,
    RateLimitError,
    ServerError,
    TimeoutError,
    ValidationError,
)

__all__ = [
    # Client
    "JiraFlowClient",
    # Resources
    "AnalyticsResource",
    "BaseResource",
    "BillingResource",
    "BulkResource",
    "IntegrationsResource",
    "OrganizationsResource",
    "TicketsResource",
    "TriageResource",
    # Exceptions
    "JiraFlowError",
    "AuthenticationError",
    "AuthorizationError",
    "ConnectionError",
    "NotFoundError",
    "RateLimitError",
    "ServerError",
    "TimeoutError",
    "ValidationError",
]
