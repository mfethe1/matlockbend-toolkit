"""
User-friendly error handling middleware.
Converts exceptions to consistent, helpful error responses.
"""

import traceback
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

import structlog
from fastapi import FastAPI, HTTPException, Request, status
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from jiraflow.core.config import settings

logger = structlog.get_logger()


class ErrorDetail(BaseModel):
    """Structured error detail."""

    code: str
    message: str
    details: dict[str, Any] = {}
    request_id: str
    timestamp: str
    help_url: str | None = None


class ErrorResponse(BaseModel):
    """Standard error response."""

    error: ErrorDetail


# Error code to user-friendly message mapping
ERROR_MESSAGES = {
    "validation_error": "The request contains invalid data. Please check the details below.",
    "authentication_error": "Authentication failed. Please check your credentials or token.",
    "authorization_error": "You don't have permission to perform this action.",
    "not_found": "The requested resource was not found.",
    "rate_limit_exceeded": "Too many requests. Please slow down and try again later.",
    "integration_error": "Failed to communicate with an external service.",
    "conflict": "The request conflicts with the current state of the resource.",
    "internal_error": "An unexpected error occurred. Our team has been notified.",
}

# Error code to documentation URL mapping
HELP_URLS = {
    "validation_error": "https://docs.jiraflow.dev/api/errors#validation",
    "authentication_error": "https://docs.jiraflow.dev/api/authentication",
    "authorization_error": "https://docs.jiraflow.dev/api/permissions",
    "rate_limit_exceeded": "https://docs.jiraflow.dev/api/rate-limits",
    "integration_error": "https://docs.jiraflow.dev/troubleshooting/integrations",
}


class APIError(Exception):
    """Base API error with structured details."""

    def __init__(
        self,
        code: str,
        message: str | None = None,
        details: dict[str, Any] | None = None,
        status_code: int = status.HTTP_400_BAD_REQUEST,
    ):
        self.code = code
        self.message = message or ERROR_MESSAGES.get(code, "An error occurred.")
        self.details = details or {}
        self.status_code = status_code
        super().__init__(self.message)


class ValidationError(APIError):
    """Validation error with field-level details."""

    def __init__(self, details: dict[str, list[str]]):
        super().__init__(
            code="validation_error",
            details=details,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        )


class AuthenticationError(APIError):
    """Authentication failure."""

    def __init__(self, message: str = "Invalid credentials"):
        super().__init__(
            code="authentication_error",
            message=message,
            status_code=status.HTTP_401_UNAUTHORIZED,
        )


class AuthorizationError(APIError):
    """Authorization failure."""

    def __init__(self, message: str = "Insufficient permissions"):
        super().__init__(
            code="authorization_error",
            message=message,
            status_code=status.HTTP_403_FORBIDDEN,
        )


class NotFoundError(APIError):
    """Resource not found."""

    def __init__(self, resource: str, identifier: str):
        super().__init__(
            code="not_found",
            message=f"{resource.title()} not found: {identifier}",
            details={"resource": resource, "id": identifier},
            status_code=status.HTTP_404_NOT_FOUND,
        )


class RateLimitError(APIError):
    """Rate limit exceeded."""

    def __init__(self, retry_after: int = 60):
        super().__init__(
            code="rate_limit_exceeded",
            details={"retry_after": retry_after},
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        )


class IntegrationError(APIError):
    """External service integration error."""

    def __init__(self, service: str, message: str):
        super().__init__(
            code="integration_error",
            message=f"{service} error: {message}",
            details={"service": service},
            status_code=status.HTTP_502_BAD_GATEWAY,
        )


class ConflictError(APIError):
    """Resource conflict error."""

    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(
            code="conflict",
            message=message,
            details=details or {},
            status_code=status.HTTP_409_CONFLICT,
        )


class ServiceDegradedError(APIError):
    """Service is degraded but request can proceed with reduced functionality."""

    def __init__(
        self,
        service: str,
        fallback_used: bool = True,
        degraded_features: list[str] | None = None,
    ):
        super().__init__(
            code="service_degraded",
            message=f"Service '{service}' is degraded. Some features may be limited.",
            details={
                "service": service,
                "fallback_used": fallback_used,
                "degraded_features": degraded_features or [],
            },
            status_code=status.HTTP_200_OK,
        )


class GracefulDegradation:
    """
    Manages graceful degradation for non-critical services.

    Critical services (database, auth): Fail fast, no degradation
    Non-critical services (notifications, analytics): Use fallbacks
    """

    CRITICAL_SERVICES = {"database", "auth", "redis"}
    NON_CRITICAL_SERVICES = {"slack", "teams", "anthropic", "stripe", "analytics"}

    def __init__(self):
        self._degraded_services: dict[str, datetime] = {}
        self._fallback_counts: dict[str, int] = {}

    def is_degraded(self, service: str) -> bool:
        return service in self._degraded_services

    def mark_degraded(self, service: str) -> None:
        if service not in self.CRITICAL_SERVICES:
            self._degraded_services[service] = datetime.now(UTC)
            logger.warning("service_marked_degraded", service=service)

    def mark_recovered(self, service: str) -> None:
        if service in self._degraded_services:
            del self._degraded_services[service]
            logger.info("service_recovered", service=service)

    def record_fallback(self, service: str) -> None:
        self._fallback_counts[service] = self._fallback_counts.get(service, 0) + 1

    def get_status(self) -> dict[str, Any]:
        return {
            "degraded_services": list(self._degraded_services.keys()),
            "fallback_counts": dict(self._fallback_counts),
        }

    def should_use_fallback(self, service: str) -> bool:
        return service in self.NON_CRITICAL_SERVICES and self.is_degraded(service)


graceful_degradation = GracefulDegradation()


def create_error_response(
    code: str,
    message: str,
    details: dict[str, Any],
    request_id: str,
) -> ErrorResponse:
    """Create a standardized error response."""
    return ErrorResponse(
        error=ErrorDetail(
            code=code,
            message=message,
            details=details,
            request_id=request_id,
            timestamp=datetime.now(UTC).isoformat(),
            help_url=HELP_URLS.get(code),
        )
    )


def _extract_http_exception(exc: Exception) -> HTTPException | StarletteHTTPException | None:
    """Unwrap ExceptionGroup chains to recover underlying HTTPException when present."""
    if isinstance(exc, (HTTPException, StarletteHTTPException)):
        return exc

    nested = getattr(exc, "exceptions", None)
    if nested:
        for child in nested:
            if isinstance(child, Exception):
                found = _extract_http_exception(child)
                if found is not None:
                    return found
    return None


def setup_error_handlers(app: FastAPI) -> None:
    """Configure error handlers for the FastAPI app."""

    @app.exception_handler(APIError)
    async def api_error_handler(request: Request, exc: APIError) -> JSONResponse:
        """Handle custom API errors."""
        request_id = getattr(request.state, "request_id", str(uuid4()))

        logger.warning(
            "api_error",
            code=exc.code,
            message=exc.message,
            request_id=request_id,
            path=request.url.path,
        )

        response = create_error_response(
            code=exc.code,
            message=exc.message,
            details=exc.details,
            request_id=request_id,
        )

        return JSONResponse(
            status_code=exc.status_code,
            content=jsonable_encoder(response),
        )

    @app.exception_handler(HTTPException)
    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request, exc: HTTPException | StarletteHTTPException
    ) -> JSONResponse:
        """Preserve FastAPI HTTP status codes (e.g., 401/403/404/429) with standard shape."""
        request_id = getattr(request.state, "request_id", str(uuid4()))

        # Map common HTTP statuses to stable API error codes.
        code_map = {
            status.HTTP_401_UNAUTHORIZED: "authentication_error",
            status.HTTP_403_FORBIDDEN: "authorization_error",
            status.HTTP_404_NOT_FOUND: "not_found",
            status.HTTP_409_CONFLICT: "conflict",
            status.HTTP_422_UNPROCESSABLE_ENTITY: "validation_error",
            status.HTTP_429_TOO_MANY_REQUESTS: "rate_limit_exceeded",
        }
        code = code_map.get(exc.status_code, "internal_error" if exc.status_code >= 500 else "api_error")

        # Normalize detail payload.
        if isinstance(exc.detail, dict):
            details = exc.detail
            message = details.get("message") or ERROR_MESSAGES.get(code, "Request failed")
        else:
            details = {}
            message = str(exc.detail) if exc.detail else ERROR_MESSAGES.get(code, "Request failed")

        logger.warning(
            "http_exception",
            status_code=exc.status_code,
            code=code,
            message=message,
            request_id=request_id,
            path=request.url.path,
        )

        response = create_error_response(
            code=code,
            message=message,
            details=details,
            request_id=request_id,
        )

        return JSONResponse(status_code=exc.status_code, content=jsonable_encoder(response))

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        """Handle Pydantic validation errors with user-friendly messages."""
        request_id = getattr(request.state, "request_id", str(uuid4()))

        # Convert validation errors to field-level messages
        field_errors: dict[str, list[str]] = {}
        for error in exc.errors():
            # Get field path
            loc = error.get("loc", [])
            field = ".".join(str(x) for x in loc if x != "body")

            # Get user-friendly message
            msg = error.get("msg", "Invalid value")

            # Clean up common Pydantic messages
            msg = msg.replace("Value error, ", "")
            msg = msg.replace("String should have at least", "Must have at least")
            msg = msg.replace("String should match pattern", "Invalid format")

            if field not in field_errors:
                field_errors[field] = []
            field_errors[field].append(msg)

        logger.warning(
            "validation_error",
            errors=field_errors,
            request_id=request_id,
            path=request.url.path,
        )

        response = create_error_response(
            code="validation_error",
            message="Request validation failed. Please check the field errors below.",
            details={"fields": field_errors},
            request_id=request_id,
        )

        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=jsonable_encoder(response),
        )

    @app.exception_handler(Exception)
    async def general_error_handler(request: Request, exc: Exception) -> JSONResponse:
        """Handle unexpected errors gracefully."""
        request_id = getattr(request.state, "request_id", str(uuid4()))

        recovered_http_exc = _extract_http_exception(exc)
        if recovered_http_exc is not None:
            return await http_exception_handler(request, recovered_http_exc)

        # Log full traceback for debugging
        logger.error(
            "internal_error",
            error=str(exc),
            error_type=type(exc).__name__,
            request_id=request_id,
            path=request.url.path,
            traceback=traceback.format_exc(),
        )

        # Return user-friendly message (hide internal details)
        response = create_error_response(
            code="internal_error",
            message="An unexpected error occurred. Our team has been notified.",
            details={"request_id": request_id} if settings.debug else {},
            request_id=request_id,
        )

        # Include traceback in debug mode
        if settings.debug:
            response.error.details["debug"] = {
                "error_type": type(exc).__name__,
                "error_message": str(exc),
            }

        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=jsonable_encoder(response),
        )
