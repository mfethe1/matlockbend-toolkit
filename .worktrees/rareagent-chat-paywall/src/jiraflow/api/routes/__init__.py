"""
API Route Modules

Exports all routers and request/response schemas for API consumers.
Also re-exports common response helpers for convenience.
"""

# Response helpers for route handlers
from jiraflow.api.responses import (
    APIResponse,
    BatchResponse,
    CreatedResponse,
    DeletedResponse,
    ErrorResponse,
    PaginatedResponse,
    batch_result,
    created,
    deleted,
    error,
    ok,
    paginated,
)
from jiraflow.api.routes.api_keys import router as api_keys_router

# Export key request/response schemas for API consumers
from jiraflow.api.routes.auth import (
    LoginRequest,
    LoginResponse,
    MFASetupResponse,
    PasswordChangeRequest,
    RefreshRequest,
    RegisterRequest,
    SSOCallbackRequest,
    SSOInitRequest,
)
from jiraflow.api.routes.auth import router as auth_router
from jiraflow.api.routes.billing import (
    CreateCheckoutRequest,
    CreateSubscriptionRequest,
    InvoiceResponse,
    PaymentMethodResponse,
    PlanResponse,
    SubscriptionResponse,
    UpdateSubscriptionRequest,
    UsageResponse,
)
from jiraflow.api.routes.billing import router as billing_router
from jiraflow.api.routes.bulk import (
    BulkAssignmentRequest,
    BulkDeleteRequest,
    BulkImportRequest,
    BulkLabelRequest,
    BulkStatusTransitionRequest,
    BulkTicketUpdate,
    BulkTicketUpdateRequest,
    BulkTriageRequest,
    TicketUpdateResult,
    TriageResult,
)
from jiraflow.api.routes.bulk import router as bulk_router
from jiraflow.api.routes.dashboard import (
    AgentSummary,
    DashboardOverview,
    MetricValue,
    PieChartData,
    TeamPerformance,
    TicketSummary,
    TimeSeriesData,
    TimeSeriesPoint,
    TriageSummary,
    WidgetData,
)
from jiraflow.api.routes.dashboard import router as dashboard_router
from jiraflow.api.routes.health import (
    DetailedHealthResponse,
    HealthResponse,
    ReadinessResponse,
)
from jiraflow.api.routes.health import router as health_router
from jiraflow.api.routes.integrations import (
    GitHubConnectRequest,
    GitLabConnectRequest,
    IntegrationResponse,
    IntegrationStatus,
    IntegrationType,
    JiraConnectRequest,
)
from jiraflow.api.routes.integrations import router as integrations_router
from jiraflow.api.routes.notifications import (
    ChannelConfig,
    EmailConfig,
    InAppConfig,
    Notification,
    NotificationCategory,
    NotificationChannel,
    NotificationList,
    NotificationPreferences,
    NotificationPriority,
    SlackConfig,
    TestNotificationRequest,
    UpdatePreferencesRequest,
    WebhookConfig,
)
from jiraflow.api.routes.notifications import router as notifications_router
from jiraflow.api.routes.onboarding import (
    ConfigureTriageRequest,
    InviteTeamRequest,
    OnboardingProgress,
    OnboardingStatus,
    OnboardingStep,
    SelectProjectsRequest,
    StepInfo,
)
from jiraflow.api.routes.onboarding import router as onboarding_router
from jiraflow.api.routes.organizations import (
    AISettingsRequest,
    CreateOrganizationRequest,
    MemberInviteRequest,
    MemberResponse,
    OrganizationResponse,
    UpdateOrganizationRequest,
)
from jiraflow.api.routes.organizations import router as organizations_router
from jiraflow.api.routes.sso import (
    JITRuleCreate,
    OIDCConfigCreate,
    SAMLConfigCreate,
    SCIMPatchRequest,
    SSOConnectionCreate,
    scim_router,
)
from jiraflow.api.routes.sso import router as sso_router
from jiraflow.api.routes.tickets import (
    DispatchRequest,
    DispatchResponse,
    TicketDetailResponse,
    TicketListResponse,
    TicketResponse,
    TicketStatus,
)
from jiraflow.api.routes.tickets import router as tickets_router
from jiraflow.api.routes.triage import (
    BatchTriageRequest,
    BatchTriageResponse,
    TriageConfigResponse,
    TriageConfigUpdateRequest,
    TriageRequest,
    TriageResponse,
)
from jiraflow.api.routes.triage import router as triage_router
from jiraflow.api.routes.webhooks import router as webhooks_router
from jiraflow.api.routes.workflows import (
    SimulateRequest,
    TemplateInstantiateRequest,
    WorkflowCreate,
    WorkflowUpdate,
)
from jiraflow.api.routes.workflows import router as workflows_router
from jiraflow.api.routes.promotions import router as promotions_router
from jiraflow.api.routes.memu import router as memu_router

__all__ = [
    # Routers
    "api_keys_router",
    "auth_router",
    "billing_router",
    "bulk_router",
    "dashboard_router",
    "health_router",
    "integrations_router",
    "notifications_router",
    "onboarding_router",
    "organizations_router",
    "sso_router",
    "scim_router",
    "tickets_router",
    "triage_router",
    "webhooks_router",
    "workflows_router",
    "promotions_router",
    "memu_router",
    # Auth Schemas
    "LoginRequest",
    "LoginResponse",
    "MFASetupResponse",
    "PasswordChangeRequest",
    "RefreshRequest",
    "RegisterRequest",
    "SSOCallbackRequest",
    "SSOInitRequest",
    # Health Schemas
    "HealthResponse",
    "ReadinessResponse",
    "DetailedHealthResponse",
    # Onboarding Schemas
    "ConfigureTriageRequest",
    "InviteTeamRequest",
    "OnboardingProgress",
    "OnboardingStatus",
    "OnboardingStep",
    "SelectProjectsRequest",
    "StepInfo",
    # Dashboard Schemas
    "AgentSummary",
    "DashboardOverview",
    "MetricValue",
    "PieChartData",
    "TeamPerformance",
    "TicketSummary",
    "TimeSeriesData",
    "TimeSeriesPoint",
    "TriageSummary",
    "WidgetData",
    # Ticket Schemas
    "DispatchRequest",
    "DispatchResponse",
    "TicketDetailResponse",
    "TicketListResponse",
    "TicketResponse",
    "TicketStatus",
    # Triage Schemas
    "BatchTriageRequest",
    "BatchTriageResponse",
    "TriageConfigResponse",
    "TriageConfigUpdateRequest",
    "TriageRequest",
    "TriageResponse",
    # Billing Schemas
    "CreateCheckoutRequest",
    "CreateSubscriptionRequest",
    "InvoiceResponse",
    "PaymentMethodResponse",
    "PlanResponse",
    "SubscriptionResponse",
    "UpdateSubscriptionRequest",
    "UsageResponse",
    # Integration Schemas
    "GitHubConnectRequest",
    "GitLabConnectRequest",
    "IntegrationResponse",
    "IntegrationStatus",
    "IntegrationType",
    "JiraConnectRequest",
    # Notification Schemas
    "ChannelConfig",
    "EmailConfig",
    "InAppConfig",
    "Notification",
    "NotificationCategory",
    "NotificationChannel",
    "NotificationList",
    "NotificationPreferences",
    "NotificationPriority",
    "SlackConfig",
    "TestNotificationRequest",
    "UpdatePreferencesRequest",
    "WebhookConfig",
    # Organization Schemas
    "AISettingsRequest",
    "CreateOrganizationRequest",
    "MemberInviteRequest",
    "MemberResponse",
    "OrganizationResponse",
    "UpdateOrganizationRequest",
    # Bulk Operation Schemas
    "BulkAssignmentRequest",
    "BulkDeleteRequest",
    "BulkImportRequest",
    "BulkLabelRequest",
    "BulkStatusTransitionRequest",
    "BulkTicketUpdate",
    "BulkTicketUpdateRequest",
    "BulkTriageRequest",
    "TicketUpdateResult",
    "TriageResult",
    # Workflow Schemas
    "SimulateRequest",
    "TemplateInstantiateRequest",
    "WorkflowCreate",
    "WorkflowUpdate",
    # SSO Schemas
    "JITRuleCreate",
    "OIDCConfigCreate",
    "SAMLConfigCreate",
    "SCIMPatchRequest",
    "SSOConnectionCreate",
    # Response Helpers (re-exported for convenience)
    "APIResponse",
    "BatchResponse",
    "CreatedResponse",
    "DeletedResponse",
    "ErrorResponse",
    "PaginatedResponse",
    "batch_result",
    "created",
    "deleted",
    "error",
    "ok",
    "paginated",
]
