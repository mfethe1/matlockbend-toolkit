"""
Security headers middleware for HTTP response hardening.
"""

from collections.abc import Callable

import structlog
from fastapi import FastAPI, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = structlog.get_logger()


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Middleware to add security headers to all responses.

    Headers implemented:
    - Content-Security-Policy (CSP)
    - X-Content-Type-Options
    - X-Frame-Options
    - X-XSS-Protection
    - Strict-Transport-Security (HSTS)
    - Referrer-Policy
    - Permissions-Policy
    - Cache-Control (for sensitive endpoints)
    """

    def __init__(
        self,
        app: FastAPI,
        csp_policy: str | None = None,
        hsts_max_age: int = 31536000,  # 1 year
        frame_options: str = "DENY",
        content_type_options: str = "nosniff",
        referrer_policy: str = "strict-origin-when-cross-origin",
        enable_hsts: bool = True,
        report_uri: str | None = None,
    ):
        super().__init__(app)
        self.hsts_max_age = hsts_max_age
        self.frame_options = frame_options
        self.content_type_options = content_type_options
        self.referrer_policy = referrer_policy
        self.enable_hsts = enable_hsts
        self.report_uri = report_uri

        # Default CSP policy
        self.csp_policy = csp_policy or self._default_csp()

    def _default_csp(self) -> str:
        """Generate default Content-Security-Policy."""
        directives = [
            "default-src 'self'",
            "script-src 'self' 'unsafe-inline'",  # Adjust based on needs
            "style-src 'self' 'unsafe-inline'",
            "img-src 'self' data: https:",
            "font-src 'self'",
            "connect-src 'self' wss: https:",
            "frame-ancestors 'none'",
            "base-uri 'self'",
            "form-action 'self'",
            "upgrade-insecure-requests",
        ]

        if self.report_uri:
            directives.append(f"report-uri {self.report_uri}")

        return "; ".join(directives)

    def _permissions_policy(self) -> str:
        """Generate Permissions-Policy header."""
        policies = [
            "accelerometer=()",
            "camera=()",
            "geolocation=()",
            "gyroscope=()",
            "magnetometer=()",
            "microphone=()",
            "payment=()",
            "usb=()",
        ]
        return ", ".join(policies)

    async def dispatch(
        self,
        request: Request,
        call_next: Callable,
    ) -> Response:
        """Process request and add security headers to response."""
        response = await call_next(request)

        # Content-Security-Policy
        response.headers["Content-Security-Policy"] = self.csp_policy

        # Prevent MIME type sniffing
        response.headers["X-Content-Type-Options"] = self.content_type_options

        # Prevent clickjacking
        response.headers["X-Frame-Options"] = self.frame_options

        # XSS protection (legacy, but still useful)
        response.headers["X-XSS-Protection"] = "1; mode=block"

        # HSTS (only for HTTPS)
        if self.enable_hsts:
            response.headers["Strict-Transport-Security"] = (
                f"max-age={self.hsts_max_age}; includeSubDomains; preload"
            )

        # Referrer policy
        response.headers["Referrer-Policy"] = self.referrer_policy

        # Permissions policy
        response.headers["Permissions-Policy"] = self._permissions_policy()

        # Remove server header if present
        response.headers.pop("Server", None)

        # Cache control for sensitive endpoints
        if self._is_sensitive_endpoint(request.url.path):
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, private"
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"

        return response

    def _is_sensitive_endpoint(self, path: str) -> bool:
        """Check if endpoint handles sensitive data."""
        sensitive_patterns = [
            "/auth/",
            "/login",
            "/logout",
            "/token",
            "/password",
            "/api-key",
            "/secret",
            "/billing/",
            "/user/",
            "/admin/",
        ]
        return any(pattern in path.lower() for pattern in sensitive_patterns)


class CORSSecurityMiddleware(BaseHTTPMiddleware):
    """
    Enhanced CORS middleware with security considerations.

    More restrictive than standard CORS middleware.
    """

    def __init__(
        self,
        app: FastAPI,
        allowed_origins: list[str] | None = None,
        allowed_methods: list[str] | None = None,
        allowed_headers: list[str] | None = None,
        allow_credentials: bool = False,
        max_age: int = 600,
    ):
        super().__init__(app)
        self.allowed_origins = set(allowed_origins or [])
        self.allowed_methods = set(allowed_methods or ["GET", "POST", "PUT", "DELETE", "PATCH"])
        self.allowed_headers = set(
            allowed_headers
            or [
                "Authorization",
                "Content-Type",
                "X-Request-ID",
                "X-CSRF-Token",
            ]
        )
        self.allow_credentials = allow_credentials
        self.max_age = max_age

    async def dispatch(
        self,
        request: Request,
        call_next: Callable,
    ) -> Response:
        """Handle CORS with security checks."""
        origin = request.headers.get("Origin")

        # Handle preflight requests
        if request.method == "OPTIONS":
            response = Response(status_code=204)
        else:
            response = await call_next(request)

        # Only add CORS headers if origin is allowed
        if origin and self._is_origin_allowed(origin):
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Access-Control-Allow-Methods"] = ", ".join(self.allowed_methods)
            response.headers["Access-Control-Allow-Headers"] = ", ".join(self.allowed_headers)
            response.headers["Access-Control-Max-Age"] = str(self.max_age)

            if self.allow_credentials:
                response.headers["Access-Control-Allow-Credentials"] = "true"

            # Vary header for caching
            response.headers["Vary"] = "Origin"
        elif origin:
            logger.warning(
                "cors_origin_rejected",
                origin=origin,
                path=request.url.path,
            )

        return response

    def _is_origin_allowed(self, origin: str) -> bool:
        """Check if origin is in allowed list."""
        if not self.allowed_origins:
            return False

        if "*" in self.allowed_origins:
            return True

        return origin in self.allowed_origins
