"""
JiraFlow API Module
FastAPI application and routes.
"""

from jiraflow.api.app import create_app
from jiraflow.api.middleware.errors import (
    APIError,
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    IntegrationError,
    NotFoundError,
    RateLimitError,
    ValidationError,
    create_error_response,
    setup_error_handlers,
)
from jiraflow.api.middleware.rate_limit import (
    RateLimitConfig,
    RateLimiter,
    RateLimitMiddleware,
    RateLimitTier,
    rate_limit,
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
from jiraflow.api.responses import (
    APIResponse,
    BatchResponse,
    BatchResultItem,
    CreatedResponse,
    DeletedResponse,
    ErrorDetail,
    ErrorResponse,
    PaginatedResponse,
    PaginationMeta,
    ResponseMeta,
    batch_result,
    created,
    deleted,
    error,
    ok,
    paginated,
)
from jiraflow.api.search import (
    FilterCondition,
    FilterOperator,
    QueryBuilder,
    SearchEngine,
    SearchQuery,
    SearchResult,
    SortCondition,
    SortOrder,
    search_engine,
)

__all__ = [
    # App
    "create_app",
    # Search
    "FilterCondition",
    "FilterOperator",
    "QueryBuilder",
    "search_engine",
    "SearchEngine",
    "SearchQuery",
    "SearchResult",
    "SortCondition",
    "SortOrder",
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
    # Rate Limiting
    "rate_limit",
    "RateLimitConfig",
    "RateLimiter",
    "RateLimitMiddleware",
    "RateLimitTier",
    # Errors
    "APIError",
    "AuthenticationError",
    "AuthorizationError",
    "ConflictError",
    "create_error_response",
    "IntegrationError",
    "NotFoundError",
    "RateLimitError",
    "setup_error_handlers",
    "ValidationError",
    # Responses
    "APIResponse",
    "batch_result",
    "BatchResponse",
    "BatchResultItem",
    "created",
    "CreatedResponse",
    "deleted",
    "DeletedResponse",
    "error",
    "ErrorDetail",
    "ErrorResponse",
    "ok",
    "paginated",
    "PaginatedResponse",
    "PaginationMeta",
    "ResponseMeta",
]
