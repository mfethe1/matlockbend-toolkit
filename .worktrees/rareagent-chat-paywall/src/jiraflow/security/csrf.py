"""
CSRF protection and request signing for API security.
"""

import hashlib
import hmac
import secrets
import time
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import structlog
from fastapi import HTTPException, Request, Response, status
from pydantic import BaseModel
from starlette.middleware.base import BaseHTTPMiddleware

from jiraflow.core.config import settings

logger = structlog.get_logger()


class CSRFToken(BaseModel):
    """CSRF token with metadata."""

    token: str
    created_at: datetime
    expires_at: datetime
    user_id: str | None = None


class CSRFProtection:
    """
    CSRF protection using double-submit cookie pattern.

    Features:
    - Token generation with expiration
    - Double-submit cookie validation
    - Request signing for APIs
    - Token rotation
    """

    def __init__(
        self,
        secret_key: str | None = None,
        token_ttl: int = 3600,  # 1 hour
        cookie_name: str = "csrf_token",
        header_name: str = "X-CSRF-Token",
    ):
        self._secret_key = secret_key or settings.auth.jwt_secret_key.get_secret_value()
        self._token_ttl = token_ttl
        self._cookie_name = cookie_name
        self._header_name = header_name

    def generate_token(self, user_id: str | None = None) -> CSRFToken:
        """
        Generate a new CSRF token.

        Args:
            user_id: Optional user ID to bind token to

        Returns:
            CSRFToken object
        """
        # Generate random token
        token_value = secrets.token_urlsafe(32)

        # Create signed token
        timestamp = int(time.time())
        data = f"{token_value}:{timestamp}"
        if user_id:
            data = f"{data}:{user_id}"

        signature = hmac.new(
            self._secret_key.encode(),
            data.encode(),
            hashlib.sha256,
        ).hexdigest()

        signed_token = f"{data}:{signature}"

        return CSRFToken(
            token=signed_token,
            created_at=datetime.now(UTC),
            expires_at=datetime.now(UTC) + timedelta(seconds=self._token_ttl),
            user_id=user_id,
        )

    def validate_token(
        self,
        token: str,
        user_id: str | None = None,
    ) -> bool:
        """
        Validate a CSRF token.

        Args:
            token: Token to validate
            user_id: Expected user ID (if bound)

        Returns:
            True if valid
        """
        try:
            parts = token.rsplit(":", 1)
            if len(parts) != 2:
                return False

            data, signature = parts

            # Verify signature
            expected_signature = hmac.new(
                self._secret_key.encode(),
                data.encode(),
                hashlib.sha256,
            ).hexdigest()

            if not hmac.compare_digest(signature, expected_signature):
                logger.warning("csrf_invalid_signature")
                return False

            # Parse data
            data_parts = data.split(":")
            if len(data_parts) < 2:
                return False

            data_parts[0]
            timestamp = int(data_parts[1])
            token_user_id = data_parts[2] if len(data_parts) > 2 else None

            # Check expiration
            if time.time() - timestamp > self._token_ttl:
                logger.warning("csrf_token_expired")
                return False

            # Check user ID if bound
            if user_id and token_user_id != user_id:
                logger.warning(
                    "csrf_user_mismatch",
                    expected=user_id,
                    actual=token_user_id,
                )
                return False

            return True

        except Exception as e:
            logger.warning("csrf_validation_error", error=str(e))
            return False

    def set_cookie(
        self,
        response: Response,
        token: CSRFToken,
        secure: bool = True,
        samesite: str = "strict",
    ) -> None:
        """
        Set CSRF token cookie on response.

        Args:
            response: FastAPI response
            token: CSRF token
            secure: Require HTTPS
            samesite: SameSite cookie attribute
        """
        response.set_cookie(
            key=self._cookie_name,
            value=token.token,
            max_age=self._token_ttl,
            httponly=False,  # Must be readable by JS
            secure=secure,
            samesite=samesite,
        )

    def get_token_from_request(self, request: Request) -> tuple[str | None, str | None]:
        """
        Get CSRF token from request (header and cookie).

        Args:
            request: FastAPI request

        Returns:
            Tuple of (header_token, cookie_token)
        """
        header_token = request.headers.get(self._header_name)
        cookie_token = request.cookies.get(self._cookie_name)
        return header_token, cookie_token


class CSRFMiddleware(BaseHTTPMiddleware):
    """
    CSRF protection middleware.

    Validates CSRF tokens on state-changing requests.
    """

    def __init__(
        self,
        app,
        csrf_protection: CSRFProtection | None = None,
        exempt_paths: list[str] | None = None,
        exempt_methods: list[str] | None = None,
    ):
        super().__init__(app)
        self._csrf = csrf_protection or CSRFProtection()
        self._exempt_paths = exempt_paths or [
            "/health",
            "/ready",
            "/docs",
            "/openapi.json",
            "/api/v1/webhooks/",  # Webhooks use signature validation
        ]
        self._exempt_methods = exempt_methods or ["GET", "HEAD", "OPTIONS"]

    async def dispatch(
        self,
        request: Request,
        call_next: Callable,
    ) -> Response:
        """Validate CSRF token for state-changing requests."""
        # Skip exempt methods
        if request.method in self._exempt_methods:
            return await call_next(request)

        # Skip exempt paths
        if any(request.url.path.startswith(path) for path in self._exempt_paths):
            return await call_next(request)

        # Get tokens
        header_token, cookie_token = self._csrf.get_token_from_request(request)

        # Validate double-submit
        if not header_token or not cookie_token:
            logger.warning(
                "csrf_missing_token",
                path=request.url.path,
                has_header=bool(header_token),
                has_cookie=bool(cookie_token),
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="CSRF token missing",
            )

        # Tokens must match (double-submit pattern)
        if not hmac.compare_digest(header_token, cookie_token):
            logger.warning("csrf_token_mismatch", path=request.url.path)
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="CSRF token mismatch",
            )

        # Validate token signature and expiration
        if not self._csrf.validate_token(header_token):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="CSRF token invalid or expired",
            )

        return await call_next(request)


class RequestSigner:
    """
    Request signing for API-to-API communication.

    Uses HMAC-SHA256 for request authentication.
    """

    def __init__(self, secret_key: str | None = None):
        self._secret_key = secret_key or settings.auth.jwt_secret_key.get_secret_value()

    def sign_request(
        self,
        method: str,
        path: str,
        body: bytes | None = None,
        timestamp: int | None = None,
    ) -> dict[str, str]:
        """
        Sign a request and return headers.

        Args:
            method: HTTP method
            path: Request path
            body: Request body
            timestamp: Unix timestamp (default: now)

        Returns:
            Dict of headers to add to request
        """
        timestamp = timestamp or int(time.time())

        # Build signing string
        body_hash = hashlib.sha256(body or b"").hexdigest()
        signing_string = f"{method}\n{path}\n{body_hash}\n{timestamp}"

        # Generate signature
        signature = hmac.new(
            self._secret_key.encode(),
            signing_string.encode(),
            hashlib.sha256,
        ).hexdigest()

        return {
            "X-Signature": signature,
            "X-Timestamp": str(timestamp),
            "X-Body-Hash": body_hash,
        }

    def verify_request(
        self,
        method: str,
        path: str,
        body: bytes | None,
        signature: str,
        timestamp: str,
        body_hash: str,
        max_age: int = 300,  # 5 minutes
    ) -> bool:
        """
        Verify a signed request.

        Args:
            method: HTTP method
            path: Request path
            body: Request body
            signature: X-Signature header
            timestamp: X-Timestamp header
            body_hash: X-Body-Hash header
            max_age: Maximum age of request in seconds

        Returns:
            True if valid
        """
        try:
            ts = int(timestamp)

            # Check timestamp freshness
            if abs(time.time() - ts) > max_age:
                logger.warning("request_signature_expired")
                return False

            # Verify body hash
            actual_body_hash = hashlib.sha256(body or b"").hexdigest()
            if not hmac.compare_digest(body_hash, actual_body_hash):
                logger.warning("request_body_hash_mismatch")
                return False

            # Verify signature
            signing_string = f"{method}\n{path}\n{body_hash}\n{timestamp}"
            expected_signature = hmac.new(
                self._secret_key.encode(),
                signing_string.encode(),
                hashlib.sha256,
            ).hexdigest()

            if not hmac.compare_digest(signature, expected_signature):
                logger.warning("request_signature_invalid")
                return False

            return True

        except Exception as e:
            logger.warning("request_verification_error", error=str(e))
            return False


# Global instances
csrf_protection = CSRFProtection()
request_signer = RequestSigner()
