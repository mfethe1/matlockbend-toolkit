"""Tests for JWT token creation and verification."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from jose import JWTError, jwt

from jiraflow.auth.jwt import (
    TokenPair,
    TokenPayload,
    create_access_token,
    create_refresh_token,
    create_token_pair,
    decode_token_unsafe,
    verify_token,
)
from jiraflow.core.config import settings


class TestAccessToken:
    """Tests for access token operations."""

    def test_create_access_token_valid(self):
        """Access token should be created with correct claims."""
        user_id = uuid4()

        token = create_access_token(user_id=user_id)

        assert token is not None
        assert isinstance(token, str)
        assert len(token) > 0

    def test_create_access_token_with_org(self):
        """Access token should include organization when provided."""
        user_id = uuid4()
        org_id = uuid4()

        token = create_access_token(user_id=user_id, org_id=org_id)

        payload = verify_token(token, "access")
        assert payload is not None
        assert payload.org_id == str(org_id)

    def test_create_access_token_with_scopes(self):
        """Access token should include scopes when provided."""
        user_id = uuid4()
        scopes = ["read:tickets", "write:tickets"]

        token = create_access_token(user_id=user_id, scopes=scopes)

        payload = verify_token(token, "access")
        assert payload.scopes == scopes

    def test_verify_access_token_valid(self):
        """Valid access token should be verified successfully."""
        user_id = uuid4()

        token = create_access_token(user_id=user_id)
        payload = verify_token(token, "access")

        assert payload is not None
        assert payload.sub == str(user_id)
        assert payload.type == "access"

    def test_verify_access_token_expired(self):
        """Expired access token should fail verification."""
        user_id = uuid4()

        # Create token with past expiration
        token = create_access_token(
            user_id=user_id,
            expires_delta=timedelta(seconds=-1),
        )

        with pytest.raises(JWTError):
            verify_token(token, "access")

    def test_verify_access_token_invalid_signature(self):
        """Token with invalid signature should fail verification."""
        # Create a token with a different secret
        payload = {
            "sub": str(uuid4()),
            "type": "access",
            "scopes": [],
            "exp": datetime.now(UTC) + timedelta(minutes=30),
            "iat": datetime.now(UTC),
        }
        token = jwt.encode(payload, "wrong-secret-key", algorithm=settings.auth.jwt_algorithm)

        with pytest.raises(JWTError):
            verify_token(token, "access")

    def test_verify_access_token_malformed(self):
        """Malformed token should fail verification."""
        with pytest.raises(JWTError):
            verify_token("not-a-valid-token", "access")

    def test_verify_access_token_wrong_type(self):
        """Refresh token should fail access token verification."""
        user_id = uuid4()

        token, _ = create_refresh_token(user_id=user_id)

        with pytest.raises(JWTError, match="Invalid token type"):
            verify_token(token, "access")


class TestRefreshToken:
    """Tests for refresh token operations."""

    def test_create_refresh_token_valid(self):
        """Refresh token should be created with correct claims."""
        user_id = uuid4()

        token, jti = create_refresh_token(user_id=user_id)

        assert token is not None
        assert isinstance(token, str)
        assert jti is not None

    def test_create_refresh_token_with_token_id(self):
        """Refresh token should include token ID when provided."""
        user_id = uuid4()
        token_id = "unique-token-id-123"

        token, jti = create_refresh_token(user_id=user_id, token_id=token_id)

        payload = verify_token(token, "refresh")
        assert payload.jti == token_id
        assert jti == token_id

    def test_verify_refresh_token_valid(self):
        """Valid refresh token should be verified successfully."""
        user_id = uuid4()

        token, _ = create_refresh_token(user_id=user_id)
        payload = verify_token(token, "refresh")

        assert payload is not None
        assert payload.sub == str(user_id)
        assert payload.type == "refresh"

    def test_verify_refresh_token_wrong_type(self):
        """Access token should fail refresh token verification."""
        user_id = uuid4()

        token = create_access_token(user_id=user_id)

        with pytest.raises(JWTError, match="Invalid token type"):
            verify_token(token, "refresh")

    def test_refresh_token_longer_expiry(self):
        """Refresh token should have longer expiry than access token."""
        user_id = uuid4()

        access_token = create_access_token(user_id=user_id)
        refresh_token, _ = create_refresh_token(user_id=user_id)

        access_payload = verify_token(access_token, "access")
        refresh_payload = verify_token(refresh_token, "refresh")

        assert refresh_payload.exp > access_payload.exp


class TestTokenPair:
    """Tests for token pair creation."""

    def test_create_token_pair_returns_both(self):
        """Token pair should include both access and refresh tokens."""
        user_id = uuid4()

        pair = create_token_pair(user_id=user_id)

        assert pair.access_token is not None
        assert pair.refresh_token is not None
        assert pair.token_type == "bearer"

    def test_create_token_pair_same_user(self):
        """Both tokens should be for the same user."""
        user_id = uuid4()

        pair = create_token_pair(user_id=user_id)

        access_payload = verify_token(pair.access_token, "access")
        refresh_payload = verify_token(pair.refresh_token, "refresh")

        assert access_payload.sub == refresh_payload.sub

    def test_create_token_pair_with_org(self):
        """Access token should include organization when provided."""
        user_id = uuid4()
        org_id = uuid4()

        pair = create_token_pair(user_id=user_id, org_id=org_id)

        access_payload = verify_token(pair.access_token, "access")
        # Refresh tokens don't include org_id in the current implementation
        assert access_payload.org_id == str(org_id)

    def test_create_token_pair_with_scopes(self):
        """Access token should include scopes when provided."""
        user_id = uuid4()
        scopes = ["read:tickets", "write:tickets"]

        pair = create_token_pair(user_id=user_id, scopes=scopes)

        access_payload = verify_token(pair.access_token, "access")
        assert access_payload.scopes == scopes

    def test_token_pair_expiry_times(self):
        """Token pair should include correct expiry times."""
        user_id = uuid4()

        pair = create_token_pair(user_id=user_id)

        assert pair.expires_in == settings.auth.access_token_expire_minutes * 60
        assert pair.refresh_expires_in == settings.auth.refresh_token_expire_days * 24 * 60 * 60


class TestTokenExpiration:
    """Tests for token expiration settings."""

    def test_access_token_expiry_time(self):
        """Access token should expire after configured time."""
        user_id = uuid4()

        token = create_access_token(user_id=user_id)
        payload = verify_token(token, "access")

        expected_exp = datetime.now(UTC) + timedelta(
            minutes=settings.auth.access_token_expire_minutes
        )
        actual_exp = payload.exp

        # Allow 5 second tolerance
        assert abs((expected_exp - actual_exp).total_seconds()) < 5

    def test_refresh_token_expiry_time(self):
        """Refresh token should expire after configured time."""
        user_id = uuid4()

        token, _ = create_refresh_token(user_id=user_id)
        payload = verify_token(token, "refresh")

        expected_exp = datetime.now(UTC) + timedelta(
            days=settings.auth.refresh_token_expire_days
        )
        actual_exp = payload.exp

        # Allow 5 second tolerance
        assert abs((expected_exp - actual_exp).total_seconds()) < 5

    def test_custom_access_token_expiry(self):
        """Access token should use custom expiry when provided."""
        user_id = uuid4()
        custom_delta = timedelta(hours=2)

        token = create_access_token(user_id=user_id, expires_delta=custom_delta)
        payload = verify_token(token, "access")

        expected_exp = datetime.now(UTC) + custom_delta
        actual_exp = payload.exp

        # Allow 5 second tolerance
        assert abs((expected_exp - actual_exp).total_seconds()) < 5

    def test_custom_refresh_token_expiry(self):
        """Refresh token should use custom expiry when provided."""
        user_id = uuid4()
        custom_delta = timedelta(days=14)

        token, _ = create_refresh_token(user_id=user_id, expires_delta=custom_delta)
        payload = verify_token(token, "refresh")

        expected_exp = datetime.now(UTC) + custom_delta
        actual_exp = payload.exp

        # Allow 5 second tolerance
        assert abs((expected_exp - actual_exp).total_seconds()) < 5


class TestDecodeTokenUnsafe:
    """Tests for unsafe token decoding."""

    def test_decode_token_unsafe_returns_payload(self):
        """Unsafe decode should return payload without verification."""
        user_id = uuid4()

        token = create_access_token(user_id=user_id)
        payload = decode_token_unsafe(token)

        assert payload["sub"] == str(user_id)
        assert payload["type"] == "access"

    def test_decode_token_unsafe_ignores_expiry(self):
        """Unsafe decode should work for expired tokens."""
        user_id = uuid4()

        token = create_access_token(
            user_id=user_id,
            expires_delta=timedelta(seconds=-1),
        )

        # This should not raise
        payload = decode_token_unsafe(token)
        assert payload["sub"] == str(user_id)

    def test_decode_token_unsafe_ignores_signature(self):
        """Unsafe decode should work for tokens with wrong signature."""
        payload_data = {
            "sub": str(uuid4()),
            "type": "access",
            "scopes": [],
            "exp": datetime.now(UTC) + timedelta(minutes=30),
            "iat": datetime.now(UTC),
        }
        token = jwt.encode(payload_data, "wrong-secret", algorithm="HS256")

        # This should not raise
        payload = decode_token_unsafe(token)
        assert payload["sub"] == payload_data["sub"]


class TestTokenPayloadModel:
    """Tests for TokenPayload model."""

    def test_token_payload_creation(self):
        """TokenPayload should be created with required fields."""
        payload = TokenPayload(
            sub=str(uuid4()),
            exp=datetime.now(UTC) + timedelta(hours=1),
        )

        assert payload.type == "access"  # default
        assert payload.scopes == []  # default
        assert payload.org_id is None

    def test_token_payload_with_optional_fields(self):
        """TokenPayload should accept optional fields."""
        org_id = str(uuid4())
        jti = "token-id-123"

        payload = TokenPayload(
            sub=str(uuid4()),
            org_id=org_id,
            type="refresh",
            scopes=["read:tickets"],
            exp=datetime.now(UTC) + timedelta(hours=1),
            jti=jti,
        )

        assert payload.org_id == org_id
        assert payload.type == "refresh"
        assert payload.scopes == ["read:tickets"]
        assert payload.jti == jti


class TestTokenPairModel:
    """Tests for TokenPair model."""

    def test_token_pair_creation(self):
        """TokenPair should be created with required fields."""
        pair = TokenPair(
            access_token="access.token.here",
            refresh_token="refresh.token.here",
            expires_in=3600,
            refresh_expires_in=604800,
        )

        assert pair.token_type == "bearer"  # default
        assert pair.access_token == "access.token.here"
        assert pair.refresh_token == "refresh.token.here"
        assert pair.expires_in == 3600
        assert pair.refresh_expires_in == 604800
