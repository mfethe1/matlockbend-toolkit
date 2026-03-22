"""
JWT Token Management
Secure token creation and validation with refresh token rotation and revocation.
"""

import secrets
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

import structlog
from jose import JWTError, jwt
from pydantic import BaseModel, Field

from jiraflow.core.config import settings

logger = structlog.get_logger()


class TokenPayload(BaseModel):
    """JWT token payload structure."""

    sub: str  # User ID
    org_id: str | None = None  # Current organization context
    type: str = "access"  # "access" or "refresh"
    scopes: list[str] = Field(default_factory=list)
    exp: datetime
    iat: datetime = Field(default_factory=lambda: datetime.now(UTC))
    jti: str | None = None  # Token ID for revocation


class TokenPair(BaseModel):
    """Access and refresh token pair."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds
    refresh_expires_in: int  # seconds
    refresh_token_id: str | None = None  # For revocation tracking


class TokenRevocationError(Exception):
    """Raised when a token has been revoked."""

    pass


class TokenRevocationManager:
    """
    Manages token revocation using Redis.

    Tokens are revoked by storing their JTI (JWT ID) in Redis with
    an expiry matching the token's original expiry time.
    """

    def __init__(self):
        self._cache = None

    async def _get_cache(self):
        """Lazy load cache to avoid import cycles."""
        if self._cache is None:
            from jiraflow.core.cache import cache

            self._cache = cache
        return self._cache

    async def revoke_token(self, jti: str, expires_at: datetime) -> bool:
        """
        Revoke a token by its JTI.

        Args:
            jti: The JWT ID to revoke
            expires_at: When the token would naturally expire

        Returns:
            True if revocation was recorded
        """
        if not jti:
            return False

        try:
            cache = await self._get_cache()
            # Calculate TTL - how long until token naturally expires
            now = datetime.now(UTC)
            ttl = int((expires_at - now).total_seconds())

            if ttl <= 0:
                # Token already expired, no need to revoke
                return True

            # Store in Redis with TTL
            key = f"revoked_token:{jti}"
            await cache.set(key, "1", ttl=ttl)

            logger.info("token_revoked", jti=jti[:8] + "...", ttl=ttl)
            return True
        except Exception as e:
            logger.error("token_revocation_failed", jti=jti[:8] + "...", error=str(e))
            return False

    async def is_revoked(self, jti: str) -> bool:
        """
        Check if a token has been revoked.

        Args:
            jti: The JWT ID to check

        Returns:
            True if the token has been revoked
        """
        if not jti:
            return False

        try:
            cache = await self._get_cache()
            key = f"revoked_token:{jti}"
            result = await cache.get(key)
            return result is not None
        except Exception as e:
            logger.warning("revocation_check_failed", jti=jti[:8] + "...", error=str(e))
            # Fail open to avoid blocking all requests on cache failure
            return False

    async def revoke_all_user_tokens(self, user_id: str) -> bool:
        """
        Revoke all tokens for a user by storing a revocation timestamp.

        All tokens issued before this timestamp will be considered invalid.

        Args:
            user_id: The user ID whose tokens should be revoked

        Returns:
            True if revocation was recorded
        """
        try:
            cache = await self._get_cache()
            key = f"user_tokens_revoked_at:{user_id}"
            timestamp = datetime.now(UTC).timestamp()

            # Store for the max token lifetime (refresh token expiry)
            ttl = settings.auth.refresh_token_expire_days * 24 * 60 * 60
            await cache.set(key, str(timestamp), ttl=ttl)

            logger.info("all_user_tokens_revoked", user_id=user_id[:8] + "...")
            return True
        except Exception as e:
            logger.error("user_token_revocation_failed", user_id=user_id[:8] + "...", error=str(e))
            return False

    async def is_user_token_revoked(self, user_id: str, token_iat: datetime) -> bool:
        """
        Check if a token was issued before a user-wide revocation.

        Args:
            user_id: The user ID to check
            token_iat: When the token was issued

        Returns:
            True if the token was issued before a revocation event
        """
        try:
            cache = await self._get_cache()
            key = f"user_tokens_revoked_at:{user_id}"
            revoked_at = await cache.get(key)

            if revoked_at is None:
                return False

            revoked_timestamp = float(revoked_at)
            return token_iat.timestamp() < revoked_timestamp
        except Exception as e:
            logger.warning(
                "user_revocation_check_failed", user_id=user_id[:8] + "...", error=str(e)
            )
            return False


# Global revocation manager
_revocation_manager = TokenRevocationManager()


def generate_token_id() -> str:
    """Generate a unique token ID for revocation tracking."""
    return secrets.token_urlsafe(32)


def create_access_token(
    user_id: UUID,
    org_id: UUID | None = None,
    scopes: list[str] | None = None,
    expires_delta: timedelta | None = None,
    token_id: str | None = None,
) -> str:
    """
    Create a signed JWT access token.

    Args:
        user_id: The user's UUID
        org_id: Optional organization context
        scopes: Optional permission scopes
        expires_delta: Optional custom expiration time
        token_id: Optional token ID for revocation (auto-generated if not provided)

    Returns:
        Encoded JWT string
    """
    if expires_delta is None:
        expires_delta = timedelta(minutes=settings.auth.access_token_expire_minutes)

    expire = datetime.now(UTC) + expires_delta
    jti = token_id or generate_token_id()

    payload = {
        "sub": str(user_id),
        "org_id": str(org_id) if org_id else None,
        "type": "access",
        "scopes": scopes or [],
        "exp": expire,
        "iat": datetime.now(UTC),
        "jti": jti,
    }

    return jwt.encode(
        payload,
        settings.auth.jwt_secret_key.get_secret_value(),
        algorithm=settings.auth.jwt_algorithm,
    )


def create_refresh_token(
    user_id: UUID,
    token_id: str | None = None,
    expires_delta: timedelta | None = None,
) -> tuple[str, str]:
    """
    Create a refresh token for token rotation.

    Args:
        user_id: The user's UUID
        token_id: Optional unique token ID for revocation (auto-generated if not provided)
        expires_delta: Optional custom expiration time

    Returns:
        Tuple of (encoded JWT refresh token, token_id)
    """
    if expires_delta is None:
        expires_delta = timedelta(days=settings.auth.refresh_token_expire_days)

    expire = datetime.now(UTC) + expires_delta
    jti = token_id or generate_token_id()

    payload = {
        "sub": str(user_id),
        "type": "refresh",
        "exp": expire,
        "iat": datetime.now(UTC),
        "jti": jti,
    }

    token = jwt.encode(
        payload,
        settings.auth.jwt_secret_key.get_secret_value(),
        algorithm=settings.auth.jwt_algorithm,
    )

    return token, jti


def create_token_pair(
    user_id: UUID,
    org_id: UUID | None = None,
    scopes: list[str] | None = None,
) -> TokenPair:
    """
    Create a complete access + refresh token pair.

    Args:
        user_id: The user's UUID
        org_id: Optional organization context
        scopes: Optional permission scopes

    Returns:
        TokenPair with both tokens and refresh token ID for revocation
    """
    access_token = create_access_token(user_id, org_id, scopes)
    refresh_token, refresh_token_id = create_refresh_token(user_id)

    return TokenPair(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.auth.access_token_expire_minutes * 60,
        refresh_expires_in=settings.auth.refresh_token_expire_days * 24 * 60 * 60,
        refresh_token_id=refresh_token_id,
    )


def verify_token(token: str, token_type: str = "access") -> TokenPayload:
    """
    Verify and decode a JWT token.

    Args:
        token: The JWT string to verify
        token_type: Expected token type ("access" or "refresh")

    Returns:
        Decoded token payload

    Raises:
        JWTError: If token is invalid or expired
    """
    try:
        payload = jwt.decode(
            token,
            settings.auth.jwt_secret_key.get_secret_value(),
            algorithms=[settings.auth.jwt_algorithm],
        )

        if payload.get("type") != token_type:
            raise JWTError(f"Invalid token type: expected {token_type}")

        return TokenPayload(
            sub=payload["sub"],
            org_id=payload.get("org_id"),
            type=payload["type"],
            scopes=payload.get("scopes", []),
            exp=datetime.fromtimestamp(payload["exp"], tz=UTC),
            iat=datetime.fromtimestamp(payload["iat"], tz=UTC),
            jti=payload.get("jti"),
        )
    except JWTError:
        raise
    except Exception as e:
        raise JWTError(f"Token validation failed: {e}")


async def verify_token_with_revocation(
    token: str,
    token_type: str = "access",
) -> TokenPayload:
    """
    Verify a token and check if it has been revoked.

    Args:
        token: The JWT string to verify
        token_type: Expected token type ("access" or "refresh")

    Returns:
        Decoded token payload

    Raises:
        JWTError: If token is invalid or expired
        TokenRevocationError: If token has been revoked
    """
    # First verify the token signature and expiry
    payload = verify_token(token, token_type)

    # Check individual token revocation
    if payload.jti:
        is_revoked = await _revocation_manager.is_revoked(payload.jti)
        if is_revoked:
            raise TokenRevocationError("Token has been revoked")

    # Check user-wide revocation
    is_user_revoked = await _revocation_manager.is_user_token_revoked(
        payload.sub,
        payload.iat,
    )
    if is_user_revoked:
        raise TokenRevocationError("All user tokens have been revoked")

    return payload


async def revoke_token(token: str) -> bool:
    """
    Revoke a specific token.

    Args:
        token: The JWT token to revoke

    Returns:
        True if revocation was successful
    """
    try:
        payload = verify_token(token)
        if payload.jti:
            return await _revocation_manager.revoke_token(payload.jti, payload.exp)
        return False
    except JWTError:
        # Token is already invalid, no need to revoke
        return True


async def revoke_all_user_tokens(user_id: UUID) -> bool:
    """
    Revoke all tokens for a user.

    Use this when:
    - User changes password
    - User logs out from all devices
    - Account compromise suspected

    Args:
        user_id: The user whose tokens should be revoked

    Returns:
        True if revocation was successful
    """
    return await _revocation_manager.revoke_all_user_tokens(str(user_id))


async def rotate_refresh_token(
    old_refresh_token: str,
    user_id: UUID,
    org_id: UUID | None = None,
    scopes: list[str] | None = None,
) -> TokenPair:
    """
    Rotate a refresh token - revoke old one and issue new pair.

    This implements refresh token rotation to prevent replay attacks.

    Args:
        old_refresh_token: The current refresh token to rotate
        user_id: The user's UUID
        org_id: Optional organization context
        scopes: Optional permission scopes

    Returns:
        New TokenPair with fresh access and refresh tokens

    Raises:
        JWTError: If old token is invalid
        TokenRevocationError: If old token was already revoked (possible replay)
    """
    # Verify the old refresh token (with revocation check)
    old_payload = await verify_token_with_revocation(old_refresh_token, "refresh")

    # Revoke the old token
    if old_payload.jti:
        await _revocation_manager.revoke_token(old_payload.jti, old_payload.exp)

    # Issue new token pair
    return create_token_pair(user_id, org_id, scopes)


def decode_token_unsafe(token: str) -> dict[str, Any]:
    """
    Decode a token without verification (for debugging/logging).

    WARNING: Do not use for authentication decisions. This function
    is intentionally named 'unsafe' to discourage misuse.

    In production, consider using this only for logging token metadata
    when investigating issues.
    """
    if settings.environment == "production":
        logger.warning("decode_token_unsafe_called_in_production")

    return jwt.decode(
        token,
        key="",  # Dummy key - not used when verify_signature=False
        options={"verify_signature": False, "verify_exp": False},
    )


def get_revocation_manager() -> TokenRevocationManager:
    """Get the global token revocation manager."""
    return _revocation_manager
