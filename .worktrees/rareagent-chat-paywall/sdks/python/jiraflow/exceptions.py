"""
JiraFlow SDK Exceptions

Custom exceptions for error handling.
"""


class JiraFlowError(Exception):
    """Base exception for JiraFlow SDK errors."""
    
    def __init__(self, message: str, code: str | None = None):
        super().__init__(message)
        self.message = message
        self.code = code


class AuthenticationError(JiraFlowError):
    """Authentication failed (invalid or expired API key)."""
    
    def __init__(self, message: str = "Authentication failed"):
        super().__init__(message, code="authentication_error")


class RateLimitError(JiraFlowError):
    """Rate limit exceeded."""
    
    def __init__(self, message: str = "Rate limit exceeded"):
        super().__init__(message, code="rate_limit_exceeded")
    
    @property
    def retry_after(self) -> int:
        """Get retry after seconds from message."""
        import re
        match = re.search(r"(\d+)", self.message)
        return int(match.group(1)) if match else 60


class ValidationError(JiraFlowError):
    """Request validation failed."""
    
    def __init__(self, message: str = "Validation error"):
        super().__init__(message, code="validation_error")


class NotFoundError(JiraFlowError):
    """Resource not found."""
    
    def __init__(self, message: str = "Resource not found"):
        super().__init__(message, code="not_found")
