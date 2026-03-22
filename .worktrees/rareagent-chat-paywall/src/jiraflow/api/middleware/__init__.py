"""
API middleware for request processing.
"""

from jiraflow.api.middleware.errors import (
    APIError,
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    ErrorDetail,
    ErrorResponse,
    IntegrationError,
    NotFoundError,
    RateLimitError,
    ValidationError,
    setup_error_handlers,
)
from jiraflow.api.middleware.rate_limit import (
    RATE_LIMITS,
    RateLimitConfig,
    RateLimiter,
    RateLimitMiddleware,
    RateLimitTier,
    rate_limit,
)
from jiraflow.api.middleware.usage_limits import (
    UsageLimitError,
    UsageLimitMiddleware,
    check_usage_limit,
    record_usage_after_request,
    usage_limit_dependency,
)
from jiraflow.api.middleware.versioning import (
    APIVersion,
    ResponseTransformer,
    VersionedAPIRoute,
    VersioningMiddleware,
    get_deprecation_warning,
    get_request_version,
    is_version_at_least,
    is_version_below,
    response_transformer,
    version_router,
)

__all__ = [
    # Rate limiting
    "RateLimiter",
    "RateLimitMiddleware",
    "RateLimitTier",
    "RateLimitConfig",
    "RATE_LIMITS",
    "rate_limit",
    # Usage limits
    "UsageLimitError",
    "UsageLimitMiddleware",
    "check_usage_limit",
    "record_usage_after_request",
    "usage_limit_dependency",
    # Error handling
    "APIError",
    "ValidationError",
    "AuthenticationError",
    "AuthorizationError",
    "NotFoundError",
    "RateLimitError",
    "IntegrationError",
    "ConflictError",
    "ErrorDetail",
    "ErrorResponse",
    "setup_error_handlers",
    # Versioning
    "APIVersion",
    "get_deprecation_warning",
    "get_request_version",
    "is_version_at_least",
    "is_version_below",
    "response_transformer",
    "ResponseTransformer",
    "version_router",
    "VersionedAPIRoute",
    "VersioningMiddleware",
]
