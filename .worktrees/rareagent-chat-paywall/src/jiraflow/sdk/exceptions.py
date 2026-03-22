"""
SDK exception classes.
"""

from typing import Any


class JiraFlowError(Exception):
    """Base exception for JiraFlow SDK errors."""

    def __init__(
        self,
        message: str,
        status_code: int | None = None,
        error_code: str | None = None,
        details: dict[str, Any] | None = None,
    ):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.details = details or {}

    def __str__(self) -> str:
        parts = [self.message]
        if self.error_code:
            parts.insert(0, f"[{self.error_code}]")
        if self.status_code:
            parts.insert(0, f"({self.status_code})")
        return " ".join(parts)


class AuthenticationError(JiraFlowError):
    """Raised when authentication fails (401)."""

    def __init__(self, message: str = "Authentication failed", **kwargs):
        super().__init__(message, status_code=401, **kwargs)


class AuthorizationError(JiraFlowError):
    """Raised when access is denied (403)."""

    def __init__(self, message: str = "Access denied", **kwargs):
        super().__init__(message, status_code=403, **kwargs)


class NotFoundError(JiraFlowError):
    """Raised when a resource is not found (404)."""

    def __init__(self, message: str = "Resource not found", **kwargs):
        super().__init__(message, status_code=404, **kwargs)


class ValidationError(JiraFlowError):
    """Raised when request validation fails (400/422)."""

    def __init__(
        self,
        message: str = "Validation failed",
        field_errors: dict[str, list[str]] | None = None,
        **kwargs,
    ):
        super().__init__(message, **kwargs)
        self.field_errors = field_errors or {}


class RateLimitError(JiraFlowError):
    """Raised when rate limit is exceeded (429)."""

    def __init__(
        self,
        message: str = "Rate limit exceeded",
        retry_after: int | None = None,
        **kwargs,
    ):
        super().__init__(message, status_code=429, **kwargs)
        self.retry_after = retry_after


class ServerError(JiraFlowError):
    """Raised for server errors (5xx)."""

    def __init__(self, message: str = "Server error", **kwargs):
        super().__init__(message, **kwargs)


class ConnectionError(JiraFlowError):
    """Raised when connection to the API fails."""

    def __init__(self, message: str = "Failed to connect to JiraFlow API", **kwargs):
        super().__init__(message, **kwargs)


class TimeoutError(JiraFlowError):
    """Raised when a request times out."""

    def __init__(self, message: str = "Request timed out", **kwargs):
        super().__init__(message, **kwargs)
