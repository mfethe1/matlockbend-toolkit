"""
JiraFlow Enterprise Authentication Module
Supports SSO (SAML 2.0, OIDC), OAuth2, MFA, and multi-tenant isolation.
"""

from jiraflow.auth.dependencies import (
    AuthContext,
    get_current_user,
    require_all_permissions,
    require_any_permission,
    require_permission,
    security,
)
from jiraflow.auth.jwt import (
    TokenPair,
    TokenPayload,
    create_access_token,
    create_refresh_token,
    create_token_pair,
    decode_token_unsafe,
    verify_token,
)
from jiraflow.auth.models import (
    APIKey,
    AuditLogEntry,
    MFAMethod,
    Organization,
    OrganizationMembership,
    Permission,
    PlanTier,
    Session,
    SSOProvider,
    User,
    UserRole,
)
from jiraflow.auth.password import (
    generate_api_key,
    generate_backup_codes,
    generate_secure_password,
    hash_password,
    needs_rehash,
    pwd_context,
    validate_password_strength,
    verify_password,
)
from jiraflow.auth.sso import (
    AzureADOIDCHandler,
    GoogleOAuthHandler,
    OIDCConfig,
    OIDCHandler,
    OktaOIDCHandler,
    SAMLConfig,
    SAMLHandler,
    SSOHandler,
    SSOUser,
    get_sso_handler,
)

__all__ = [
    # Enums
    "PlanTier",
    "UserRole",
    "Permission",
    "SSOProvider",
    "MFAMethod",
    # Models
    "Organization",
    "User",
    "OrganizationMembership",
    "APIKey",
    "Session",
    "AuditLogEntry",
    # JWT
    "TokenPayload",
    "TokenPair",
    "create_access_token",
    "create_refresh_token",
    "create_token_pair",
    "verify_token",
    "decode_token_unsafe",
    # Dependencies
    "AuthContext",
    "get_current_user",
    "require_permission",
    "require_any_permission",
    "require_all_permissions",
    "security",
    # Password
    "hash_password",
    "verify_password",
    "needs_rehash",
    "validate_password_strength",
    "generate_secure_password",
    "generate_backup_codes",
    "generate_api_key",
    "pwd_context",
    # SSO
    "SSOUser",
    "OIDCConfig",
    "SAMLConfig",
    "SSOHandler",
    "OIDCHandler",
    "GoogleOAuthHandler",
    "OktaOIDCHandler",
    "AzureADOIDCHandler",
    "SAMLHandler",
    "get_sso_handler",
]
