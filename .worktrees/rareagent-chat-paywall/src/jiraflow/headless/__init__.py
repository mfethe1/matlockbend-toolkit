# SPDX-License-Identifier: MIT
"""
JiraFlow Headless Agent API

Embeddable, API-first agent interface for integrating JiraFlow
into custom workflows, CI/CD pipelines, and third-party tools.

Key Features:
- Stateless REST API for agent operations
- Webhook-based event notifications
- SDK clients for Python, Node.js, Go
- OpenAPI 3.1 specification
- Rate limiting and quota management
- API key and OAuth2 authentication
"""

from jiraflow.headless.agent import (
    AgentCapability,
    AgentConfig,
    AgentTask,
    AgentTaskResult,
    AgentTaskStatus,
    FileChange,
    HeadlessAgent,
    RepositoryContext,
    TestResult,
    TicketInput,
)
from jiraflow.headless.api import (
    APIError,
    APIErrorCode,
    APIRequest,
    APIResponse,
    HeadlessAPI,
)
from jiraflow.headless.quota import (
    PlanQuotas,
    QuotaLimit,
    QuotaManager,
    QuotaType,
    QuotaUsage,
    RateLimitState,
    RateLimitType,
)
from jiraflow.headless.sdk import (
    APIResponse as SDKAPIResponse,
)
from jiraflow.headless.sdk import (
    AsyncIntegrationsResource,
    AsyncJiraFlowClient,
    AsyncOrganizationsResource,
    AsyncTasksResource,
    ClientConfig,
    IntegrationsResource,
    JiraFlowClient,
    JiraFlowError,
    OrganizationsResource,
    Task,
    TaskCreateParams,
    TaskNotFoundError,
    TasksResource,
)
from jiraflow.headless.sdk import (
    AuthenticationError as SDKAuthenticationError,
)
from jiraflow.headless.sdk import (
    RateLimitError as SDKRateLimitError,
)
from jiraflow.headless.webhooks import (
    DeliveryStatus,
    WebhookDelivery,
    WebhookEvent,
    WebhookEventType,
    WebhookManager,
    WebhookSubscription,
)

__all__ = [
    # API
    "HeadlessAPI",
    "APIRequest",
    "APIResponse",
    "APIError",
    "APIErrorCode",
    # Agent
    "HeadlessAgent",
    "AgentCapability",
    "AgentConfig",
    "AgentTask",
    "AgentTaskStatus",
    "AgentTaskResult",
    "FileChange",
    "RepositoryContext",
    "TestResult",
    "TicketInput",
    # Webhooks
    "WebhookManager",
    "WebhookEvent",
    "WebhookEventType",
    "WebhookDelivery",
    "WebhookSubscription",
    "DeliveryStatus",
    # SDK
    "AsyncIntegrationsResource",
    "AsyncJiraFlowClient",
    "AsyncOrganizationsResource",
    "AsyncTasksResource",
    "ClientConfig",
    "IntegrationsResource",
    "JiraFlowClient",
    "JiraFlowError",
    "OrganizationsResource",
    "SDKAPIResponse",
    "SDKAuthenticationError",
    "SDKRateLimitError",
    "Task",
    "TaskCreateParams",
    "TaskNotFoundError",
    "TasksResource",
    # Quota
    "QuotaManager",
    "QuotaLimit",
    "QuotaUsage",
    "QuotaType",
    "RateLimitType",
    "RateLimitState",
    "PlanQuotas",
]
