"""
Enterprise Authentication Models
Multi-tenant with organization-level settings and project-level AI controls.
"""

from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, EmailStr, Field


class PlanTier(str, Enum):
    """Subscription plan tiers."""

    FREE = "free"
    STARTER = "starter"
    TEAM = "team"
    ENTERPRISE = "enterprise"


class UserRole(str, Enum):
    """Organization-level user roles."""

    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"
    VIEWER = "viewer"


class Permission(str, Enum):
    """Granular permissions for RBAC."""

    # Organization management
    ORG_READ = "org:read"
    ORG_UPDATE = "org:update"
    ORG_DELETE = "org:delete"

    # Integration management
    INTEGRATION_CREATE = "integration:create"
    INTEGRATION_READ = "integration:read"
    INTEGRATION_UPDATE = "integration:update"
    INTEGRATION_DELETE = "integration:delete"

    # Ticket management
    TICKET_READ = "ticket:read"
    TICKET_TRIAGE = "ticket:triage"
    TICKET_DISPATCH = "ticket:dispatch"
    TICKET_APPROVE = "ticket:approve"

    # Agent runs
    RUN_READ = "run:read"
    RUN_CANCEL = "run:cancel"
    RUN_RETRY = "run:retry"

    # Settings
    SETTINGS_READ = "settings:read"
    SETTINGS_UPDATE = "settings:update"

    # Billing
    BILLING_READ = "billing:read"
    BILLING_MANAGE = "billing:manage"

    # API Keys
    API_KEY_CREATE = "api_key:create"
    API_KEY_REVOKE = "api_key:revoke"

    # Audit
    AUDIT_READ = "audit:read"

    # AI Controls (Enterprise feature)
    AI_ENABLE_PROJECT = "ai:enable_project"
    AI_DISABLE_PROJECT = "ai:disable_project"
    AI_CONFIG = "ai:config"


# Role to permissions mapping
ROLE_PERMISSIONS: dict[UserRole, set[Permission]] = {
    UserRole.OWNER: set(Permission),  # All permissions
    UserRole.ADMIN: {
        Permission.ORG_READ,
        Permission.ORG_UPDATE,
        Permission.INTEGRATION_CREATE,
        Permission.INTEGRATION_READ,
        Permission.INTEGRATION_UPDATE,
        Permission.INTEGRATION_DELETE,
        Permission.TICKET_READ,
        Permission.TICKET_TRIAGE,
        Permission.TICKET_DISPATCH,
        Permission.TICKET_APPROVE,
        Permission.RUN_READ,
        Permission.RUN_CANCEL,
        Permission.RUN_RETRY,
        Permission.SETTINGS_READ,
        Permission.SETTINGS_UPDATE,
        Permission.BILLING_READ,
        Permission.BILLING_MANAGE,
        Permission.API_KEY_CREATE,
        Permission.API_KEY_REVOKE,
        Permission.AUDIT_READ,
        Permission.AI_ENABLE_PROJECT,
        Permission.AI_DISABLE_PROJECT,
        Permission.AI_CONFIG,
    },
    UserRole.MEMBER: {
        Permission.ORG_READ,
        Permission.INTEGRATION_READ,
        Permission.TICKET_READ,
        Permission.TICKET_TRIAGE,
        Permission.TICKET_DISPATCH,
        Permission.RUN_READ,
        Permission.RUN_CANCEL,
        Permission.SETTINGS_READ,
    },
    UserRole.VIEWER: {
        Permission.ORG_READ,
        Permission.INTEGRATION_READ,
        Permission.TICKET_READ,
        Permission.RUN_READ,
        Permission.SETTINGS_READ,
    },
}


class SSOProvider(str, Enum):
    """Supported SSO providers."""

    NONE = "none"
    SAML = "saml"
    OIDC = "oidc"
    GOOGLE = "google"
    OKTA = "okta"
    AZURE_AD = "azure_ad"
    ONELOGIN = "onelogin"


class MFAMethod(str, Enum):
    """Multi-factor authentication methods."""

    NONE = "none"
    TOTP = "totp"  # Time-based OTP (Google Authenticator)
    SMS = "sms"
    EMAIL = "email"
    WEBAUTHN = "webauthn"  # Hardware keys


class Organization(BaseModel):
    """
    Organization (tenant) model.

    Enterprise features:
    - SSO configuration per org
    - Project-level AI controls
    - Custom retention policies
    - Audit log configuration
    """

    id: UUID = Field(default_factory=uuid4)
    name: str = Field(..., min_length=1, max_length=255)
    slug: str = Field(..., min_length=1, max_length=100, pattern=r"^[a-z0-9-]+$")

    # Subscription
    plan: PlanTier = Field(default=PlanTier.FREE)
    plan_seats: int = Field(default=10, ge=1)
    trial_ends_at: datetime | None = Field(default=None)

    # SSO Configuration (Enterprise)
    sso_provider: SSOProvider = Field(default=SSOProvider.NONE)
    sso_config: dict[str, Any] = Field(default_factory=dict)
    sso_enforce: bool = Field(default=False)  # Force SSO login
    sso_domain_whitelist: list[str] = Field(default_factory=list)  # Auto-provision

    # Security Settings
    mfa_required: bool = Field(default=False)
    allowed_mfa_methods: list[MFAMethod] = Field(default_factory=lambda: [MFAMethod.TOTP])
    session_timeout_minutes: int = Field(default=480, ge=30, le=1440)
    ip_whitelist: list[str] = Field(default_factory=list)

    # AI Controls (Enterprise feature - key differentiator)
    ai_enabled: bool = Field(default=True)
    ai_disabled_projects: list[str] = Field(
        default_factory=list,
        description="Jira project keys where AI is disabled for sensitive data",
    )
    ai_require_approval: bool = Field(
        default=True,
        description="Require human approval before AI changes are applied",
    )
    ai_allowed_actions: list[str] = Field(
        default_factory=lambda: ["triage", "analyze", "suggest"],
        description="Allowed AI actions: triage, analyze, suggest, code, pr",
    )

    # Data Retention (Enterprise)
    audit_log_retention_days: int = Field(default=90, ge=7, le=2555)
    run_log_retention_days: int = Field(default=30, ge=7, le=365)

    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    settings: dict[str, Any] = Field(default_factory=dict)


class User(BaseModel):
    """
    User model with enterprise auth features.

    Features:
    - Multi-org membership
    - SSO linking
    - MFA support
    - API key management
    """

    id: UUID = Field(default_factory=uuid4)
    email: EmailStr
    email_verified: bool = Field(default=False)

    # Profile
    full_name: str = Field(default="", max_length=255)
    avatar_url: str | None = Field(default=None)
    timezone: str = Field(default="UTC")

    # Authentication
    password_hash: str | None = Field(default=None)  # Null if SSO-only

    # SSO Linking
    sso_provider: SSOProvider | None = Field(default=None)
    sso_subject_id: str | None = Field(default=None)  # IdP user ID
    sso_claims: dict[str, Any] = Field(default_factory=dict)

    # MFA
    mfa_enabled: bool = Field(default=False)
    mfa_method: MFAMethod = Field(default=MFAMethod.NONE)
    mfa_secret: str | None = Field(default=None)  # Encrypted TOTP secret
    mfa_backup_codes: list[str] = Field(default_factory=list)  # Encrypted

    # Security
    failed_login_attempts: int = Field(default=0)
    locked_until: datetime | None = Field(default=None)
    password_changed_at: datetime | None = Field(default=None)
    last_login_at: datetime | None = Field(default=None)
    last_login_ip: str | None = Field(default=None)

    # Status
    is_active: bool = Field(default=True)
    is_superuser: bool = Field(default=False)  # Platform admin

    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    def has_permission(self, org_id: UUID, permission: Permission) -> bool:
        """Check if user has a specific permission in an organization."""
        # This would check the OrganizationMembership
        # Simplified for model definition
        return False


class OrganizationMembership(BaseModel):
    """Links users to organizations with roles."""

    id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    organization_id: UUID
    role: UserRole = Field(default=UserRole.MEMBER)

    # Custom permissions (override role defaults)
    custom_permissions: set[Permission] = Field(default_factory=set)
    denied_permissions: set[Permission] = Field(default_factory=set)

    # Status
    is_active: bool = Field(default=True)
    invited_by: UUID | None = Field(default=None)
    invited_at: datetime = Field(default_factory=datetime.utcnow)
    accepted_at: datetime | None = Field(default=None)

    @property
    def effective_permissions(self) -> set[Permission]:
        """Calculate effective permissions from role + custom - denied."""
        base = ROLE_PERMISSIONS.get(self.role, set())
        return (base | self.custom_permissions) - self.denied_permissions


class APIKey(BaseModel):
    """
    API Key for programmatic access.

    Features:
    - Scoped permissions
    - Expiration
    - Usage tracking
    - IP restrictions
    """

    id: UUID = Field(default_factory=uuid4)
    organization_id: UUID
    created_by: UUID

    name: str = Field(..., min_length=1, max_length=100)
    key_hash: str  # SHA256 of the key
    key_prefix: str = Field(..., min_length=8, max_length=8)  # For display: "jf_live_..."

    # Permissions
    scopes: set[Permission] = Field(default_factory=set)

    # Restrictions
    expires_at: datetime | None = Field(default=None)
    allowed_ips: list[str] = Field(default_factory=list)
    rate_limit_per_minute: int = Field(default=60, ge=1, le=10000)

    # Usage tracking
    last_used_at: datetime | None = Field(default=None)
    total_requests: int = Field(default=0)

    # Status
    is_active: bool = Field(default=True)
    revoked_at: datetime | None = Field(default=None)
    revoked_by: UUID | None = Field(default=None)

    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Session(BaseModel):
    """User session for web authentication."""

    id: UUID = Field(default_factory=uuid4)
    user_id: UUID

    # Session data
    access_token_hash: str
    refresh_token_hash: str

    # Context
    ip_address: str
    user_agent: str
    device_fingerprint: str | None = Field(default=None)

    # Expiration
    access_token_expires_at: datetime
    refresh_token_expires_at: datetime

    # Status
    is_active: bool = Field(default=True)
    revoked_at: datetime | None = Field(default=None)

    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_activity_at: datetime = Field(default_factory=datetime.utcnow)


class AuditLogEntry(BaseModel):
    """
    Immutable audit log for compliance.

    Captures all security-relevant events.
    """

    id: UUID = Field(default_factory=uuid4)
    organization_id: UUID | None = Field(default=None)
    user_id: UUID | None = Field(default=None)

    # Event
    event_type: str  # e.g., "auth.login", "ticket.dispatch", "settings.update"
    event_action: str  # e.g., "create", "update", "delete", "execute"
    event_status: str  # "success", "failure", "denied"

    # Target
    resource_type: str | None = Field(default=None)
    resource_id: str | None = Field(default=None)

    # Context
    ip_address: str | None = Field(default=None)
    user_agent: str | None = Field(default=None)
    request_id: str | None = Field(default=None)

    # Details
    details: dict[str, Any] = Field(default_factory=dict)
    changes: dict[str, Any] = Field(default_factory=dict)  # Before/after

    # Timestamp
    timestamp: datetime = Field(default_factory=datetime.utcnow)
