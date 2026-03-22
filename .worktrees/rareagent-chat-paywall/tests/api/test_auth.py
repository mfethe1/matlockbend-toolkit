"""Tests for authentication endpoints."""

from datetime import UTC
from uuid import uuid4

from fastapi.testclient import TestClient
from httpx import AsyncClient


class TestRegistration:
    """Tests for user registration endpoint."""

    def test_register_success(self, client: TestClient):
        """Registration with valid data should succeed."""
        unique_id = uuid4().hex[:8]
        response = client.post(
            "/api/v1/auth/register",
            json={
                "email": f"new_{unique_id}@example.com",
                "password": "SecureP@ssw0rd123!",
                "full_name": "New User",
                "organization_name": f"Test Org {unique_id}",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert "tokens" in data
        assert "access_token" in data["tokens"]
        assert "refresh_token" in data["tokens"]
        assert "user" in data

    def test_register_weak_password_fails(self, client: TestClient):
        """Registration with weak password should fail."""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "email": "test@example.com",
                "password": "weak",
                "full_name": "Test User",
                "organization_name": "Test Org",
            },
        )

        # Pydantic validation fails before reaching our password strength check
        # password min_length=8 in model
        assert response.status_code == 422

    def test_register_invalid_email_fails(self, client: TestClient):
        """Registration with invalid email should fail."""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "email": "not-an-email",
                "password": "SecureP@ssw0rd123!",
                "full_name": "Test User",
                "organization_name": "Test Org",
            },
        )

        assert response.status_code == 422

    def test_register_missing_fields_fails(self, client: TestClient):
        """Registration with missing fields should fail."""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "email": "test@example.com",
            },
        )

        assert response.status_code == 422


class TestLogin:
    """Tests for login endpoint."""

    def test_login_success(self, client: TestClient):
        """Login with valid credentials should succeed."""
        # Create a user first
        unique_id = uuid4().hex[:8]
        email = f"test_{unique_id}@example.com"
        password = "SecureP@ssw0rd123!"

        client.post(
            "/api/v1/auth/register",
            json={
                "email": email,
                "password": password,
                "full_name": "Test User",
                "organization_name": f"Test Org {unique_id}",
            },
        )

        # Now try to login
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": email,
                "password": password,
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert "tokens" in data
        assert "access_token" in data["tokens"]
        assert "refresh_token" in data["tokens"]

    def test_login_invalid_email_format_fails(self, client: TestClient):
        """Login with invalid email format should fail validation."""
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "not-an-email",
                "password": "password",
            },
        )

        assert response.status_code == 422

    def test_login_missing_password_fails(self, client: TestClient):
        """Login with missing password should fail."""
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "test@example.com",
            },
        )

        assert response.status_code == 422


class TestTokenRefresh:
    """Tests for token refresh endpoint."""

    def test_refresh_token_success(self, client: TestClient):
        """Valid refresh token should return new tokens."""
        from jiraflow.auth.jwt import create_refresh_token

        user_id = uuid4()
        refresh_token, _ = create_refresh_token(user_id=user_id)

        response = client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": refresh_token},
        )

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data

    def test_refresh_token_invalid_fails(self, client: TestClient):
        """Invalid refresh token should fail."""
        response = client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": "invalid-token"},
        )

        assert response.status_code == 401

    def test_refresh_token_expired_fails(self, client: TestClient):
        """Expired refresh token should fail."""
        from datetime import datetime, timedelta

        from jose import jwt

        # Create expired token
        payload = {
            "sub": str(uuid4()),
            "type": "refresh",
            "exp": datetime.now(UTC) - timedelta(days=1),
            "iat": datetime.now(UTC) - timedelta(days=8),
        }
        expired_token = jwt.encode(payload, "test-jwt-secret-key-for-testing!", algorithm="HS256")

        response = client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": expired_token},
        )

        assert response.status_code == 401


class TestPasswordReset:
    """Tests for password reset endpoints."""

    def test_request_password_reset_success(self, client: TestClient):
        """Password reset request should succeed."""
        response = client.post(
            "/api/v1/auth/password/reset/request",
            params={"email": "existing@example.com"},
        )

        # Should always return success message (don't reveal if email exists)
        assert response.status_code == 200
        data = response.json()
        assert "message" in data

    def test_request_password_reset_unknown_email(self, client: TestClient):
        """Password reset for unknown email should not reveal status."""
        response = client.post(
            "/api/v1/auth/password/reset/request",
            params={"email": "unknown@example.com"},
        )

        # Should still return success for security
        assert response.status_code == 200

    def test_confirm_password_reset_invalid_token(self, client: TestClient):
        """Password reset confirmation with invalid token should fail."""
        response = client.post(
            "/api/v1/auth/password/reset/confirm",
            params={
                "token": "invalid-reset-token",
                "new_password": "NewSecureP@ssw0rd123!",
            },
        )

        assert response.status_code == 400
        data = response.json()
        assert "detail" in data

    def test_confirm_password_reset_weak_password_fails(self, client: TestClient):
        """Password reset with weak password should fail."""
        response = client.post(
            "/api/v1/auth/password/reset/confirm",
            params={
                "token": "valid-token",
                "new_password": "weak",
            },
        )

        assert response.status_code == 400


class TestMFASetup:
    """Tests for MFA setup endpoints."""

    async def test_enable_mfa_returns_secret(
        self, async_client: AsyncClient, db_user, auth_headers
    ):
        """Enabling MFA should return secret and QR code."""
        response = await async_client.post(
            "/api/v1/auth/mfa/setup",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert "secret" in data
        assert "qr_code_url" in data
        assert "backup_codes" in data

    async def test_verify_mfa_requires_setup(
        self, async_client: AsyncClient, db_user, auth_headers
    ):
        """MFA verify without setup should fail."""
        response = await async_client.post(
            "/api/v1/auth/mfa/verify",
            headers=auth_headers,
            params={"code": "123456"},
        )

        assert response.status_code == 400
        data = response.json()
        assert "MFA setup not initiated" in data.get("detail", "")

    async def test_verify_mfa_missing_code_fails(
        self, async_client: AsyncClient, db_user, auth_headers
    ):
        """Missing TOTP code should fail validation."""
        response = await async_client.post(
            "/api/v1/auth/mfa/verify",
            headers=auth_headers,
        )

        assert response.status_code == 422


class TestSSOEndpoints:
    """Tests for SSO authentication endpoints."""

    def test_initiate_sso_returns_redirect_url_or_not_configured(self, client: TestClient):
        """SSO initiation should return authorization URL or indicate not configured."""
        from jiraflow.auth.models import SSOProvider

        response = client.get(
            "/api/v1/auth/sso/init",
            params={
                "provider": SSOProvider.GOOGLE.value,
                "organization_slug": "test-org",
            },
        )

        assert response.status_code in [200, 400, 422]
        if response.status_code == 200:
            data = response.json()
            assert "url" in data
        elif response.status_code == 400:
            data = response.json()
            assert "not configured" in data.get("detail", "").lower()

    def test_sso_callback_creates_session(self, client: TestClient, db_init):
        """SSO callback should create user session."""
        response = client.post(
            "/api/v1/auth/sso/callback",
            json={
                "provider": "google",
                "email": "sso_user@example.com",
                "name": "SSO User",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert "tokens" in data
        assert "user" in data

    def test_sso_callback_invalid_provider_fails(self, client: TestClient, db_init):
        """SSO callback with invalid provider should fail."""
        response = client.post(
            "/api/v1/auth/sso/callback",
            json={
                "provider": "invalid-provider",
                "email": "sso_user@example.com",
            },
        )

        assert response.status_code == 400
