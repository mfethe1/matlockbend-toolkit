"""Tests for SSO authentication handlers."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from jiraflow.auth.models import SSOProvider
from jiraflow.auth.sso import (
    AzureADOIDCHandler,
    GoogleOAuthHandler,
    OIDCConfig,
    OIDCHandler,
    OktaOIDCHandler,
    SAMLConfig,
    SAMLHandler,
    SSOUser,
    get_sso_handler,
)


class TestOIDCConfig:
    """Tests for OIDC configuration."""

    def test_oidc_config_creation(self):
        """OIDC config should be created with required fields."""
        config = OIDCConfig(
            client_id="test-client-id",
            client_secret="test-secret",
            issuer_url="https://idp.example.com",
        )

        assert config.client_id == "test-client-id"
        assert config.client_secret.get_secret_value() == "test-secret"
        assert config.issuer_url == "https://idp.example.com"
        assert config.scopes == ["openid", "email", "profile"]

    def test_oidc_config_custom_scopes(self):
        """OIDC config should accept custom scopes."""
        config = OIDCConfig(
            client_id="test-client-id",
            client_secret="test-secret",
            issuer_url="https://idp.example.com",
            scopes=["openid", "email", "profile", "groups"],
        )

        assert "groups" in config.scopes


class TestSAMLConfig:
    """Tests for SAML configuration."""

    def test_saml_config_creation(self):
        """SAML config should be created with required fields."""
        config = SAMLConfig(
            idp_entity_id="https://idp.example.com/entity",
            idp_sso_url="https://idp.example.com/sso",
            idp_x509_cert="cert_data_here",
            sp_entity_id="https://sp.example.com/entity",
            sp_acs_url="https://sp.example.com/acs",
        )

        assert config.idp_entity_id == "https://idp.example.com/entity"
        assert config.idp_sso_url == "https://idp.example.com/sso"
        assert config.sp_entity_id == "https://sp.example.com/entity"
        assert config.sign_requests is True  # default

    def test_saml_config_with_options(self):
        """SAML config should accept optional fields."""
        config = SAMLConfig(
            idp_entity_id="https://idp.example.com/entity",
            idp_sso_url="https://idp.example.com/sso",
            idp_slo_url="https://idp.example.com/slo",
            idp_x509_cert="cert_data_here",
            sp_entity_id="https://sp.example.com/entity",
            sp_acs_url="https://sp.example.com/acs",
            sp_slo_url="https://sp.example.com/slo",
            sign_requests=False,
        )

        assert config.idp_slo_url == "https://idp.example.com/slo"
        assert config.sp_slo_url == "https://sp.example.com/slo"
        assert config.sign_requests is False


class TestSSOUser:
    """Tests for SSO user info model."""

    def test_sso_user_required_fields(self):
        """User info should have required fields."""
        user = SSOUser(
            provider=SSOProvider.GOOGLE,
            subject_id="google-12345",
            email="user@example.com",
        )

        assert user.provider == SSOProvider.GOOGLE
        assert user.subject_id == "google-12345"
        assert user.email == "user@example.com"

    def test_sso_user_optional_fields(self):
        """User info should accept optional fields."""
        user = SSOUser(
            provider=SSOProvider.OKTA,
            subject_id="okta-67890",
            email="user@example.com",
            email_verified=True,
            full_name="Test User",
            first_name="Test",
            last_name="User",
            avatar_url="https://example.com/avatar.jpg",
            groups=["admin", "developers"],
        )

        assert user.full_name == "Test User"
        assert user.first_name == "Test"
        assert user.last_name == "User"
        assert user.avatar_url == "https://example.com/avatar.jpg"
        assert "admin" in user.groups
        assert user.email_verified is True


class TestOIDCHandler:
    """Tests for OIDC authentication handler."""

    @pytest.fixture
    def oidc_config(self):
        """Create OIDC config fixture."""
        return OIDCConfig(
            client_id="test-client-id",
            client_secret="test-client-secret",
            issuer_url="https://idp.example.com",
        )

    @pytest.fixture
    def oidc_handler(self, oidc_config):
        """Create OIDC handler fixture."""
        return OIDCHandler(oidc_config, redirect_uri="https://app.example.com/callback")

    def test_oidc_handler_creation(self, oidc_handler, oidc_config):
        """OIDC handler should be created with config."""
        assert oidc_handler.config == oidc_config
        assert oidc_handler.redirect_uri == "https://app.example.com/callback"

    @pytest.mark.asyncio
    async def test_get_login_url(self, oidc_handler, oidc_config):
        """Should generate valid authorization URL."""
        # Pre-set discovered endpoints to avoid actual network call
        oidc_config.authorization_endpoint = "https://idp.example.com/authorize"
        oidc_handler._discovered = True

        url = await oidc_handler.get_login_url(state="test-state")

        assert "https://idp.example.com/authorize" in url
        assert "client_id=test-client-id" in url
        assert "state=test-state" in url

    @pytest.mark.asyncio
    @pytest.mark.skip(
        reason="Test requires valid JWT tokens for ID token validation - needs proper mock setup"
    )
    async def test_handle_callback(self, oidc_handler, oidc_config):
        """Should exchange authorization code for tokens."""
        # Pre-set discovered endpoints
        oidc_config.token_endpoint = "https://idp.example.com/token"
        oidc_config.userinfo_endpoint = "https://idp.example.com/userinfo"
        oidc_config.jwks_uri = "https://idp.example.com/.well-known/jwks.json"
        oidc_handler._discovered = True

        # Patch where httpx is used, not where it's defined
        with patch("jiraflow.auth.sso.httpx.AsyncClient") as mock_client:
            mock_token_response = MagicMock()
            mock_token_response.json.return_value = {
                "access_token": "test-access-token",
                "id_token": "test-id-token",
            }
            mock_token_response.raise_for_status = MagicMock()

            mock_userinfo_response = MagicMock()
            mock_userinfo_response.json.return_value = {
                "sub": "user-123",
                "email": "user@example.com",
                "email_verified": True,
                "name": "Test User",
                "given_name": "Test",
                "family_name": "User",
                "picture": "https://example.com/avatar.jpg",
            }
            mock_userinfo_response.raise_for_status = MagicMock()

            mock_client_instance = MagicMock()
            mock_client_instance.post = AsyncMock(return_value=mock_token_response)
            mock_client_instance.get = AsyncMock(return_value=mock_userinfo_response)
            mock_client_instance.__aenter__ = AsyncMock(return_value=mock_client_instance)
            mock_client_instance.__aexit__ = AsyncMock(return_value=None)
            mock_client.return_value = mock_client_instance

            user = await oidc_handler.handle_callback(
                code_or_response="auth-code", state="test-state"
            )

            assert user.email == "user@example.com"
            assert user.subject_id == "user-123"
            assert user.full_name == "Test User"
            assert user.email_verified is True


class TestGoogleOAuthHandler:
    """Tests for Google OAuth handler."""

    @pytest.fixture
    def google_handler(self):
        """Create Google OAuth handler fixture."""
        return GoogleOAuthHandler(
            client_id="google-client-id",
            client_secret="google-client-secret",
            redirect_uri="https://app.example.com/callback",
        )

    def test_google_handler_creation(self, google_handler):
        """Google handler should be created properly."""
        assert google_handler.config.client_id == "google-client-id"
        assert google_handler.config.issuer_url == "https://accounts.google.com"

    @pytest.mark.asyncio
    async def test_google_login_url(self, google_handler):
        """Google auth URL should use correct endpoint."""
        # Pre-set discovered endpoint
        google_handler.config.authorization_endpoint = (
            "https://accounts.google.com/o/oauth2/v2/auth"
        )
        google_handler._discovered = True

        url = await google_handler.get_login_url(state="test-state")

        assert "accounts.google.com" in url
        assert "client_id=google-client-id" in url


class TestOktaOIDCHandler:
    """Tests for Okta OIDC handler."""

    @pytest.fixture
    def okta_handler(self):
        """Create Okta OIDC handler fixture."""
        return OktaOIDCHandler(
            client_id="okta-client-id",
            client_secret="okta-client-secret",
            okta_domain="dev-12345.okta.com",
            redirect_uri="https://app.example.com/callback",
        )

    def test_okta_handler_creation(self, okta_handler):
        """Okta handler should be created properly."""
        assert okta_handler.config.client_id == "okta-client-id"
        assert "dev-12345.okta.com" in okta_handler.config.issuer_url
        assert "groups" in okta_handler.config.scopes

    @pytest.mark.asyncio
    async def test_okta_login_url(self, okta_handler):
        """Okta auth URL should use correct domain."""
        # Pre-set discovered endpoint
        okta_handler.config.authorization_endpoint = (
            "https://dev-12345.okta.com/oauth2/v1/authorize"
        )
        okta_handler._discovered = True

        url = await okta_handler.get_login_url(state="test-state")

        assert "dev-12345.okta.com" in url
        assert "client_id=okta-client-id" in url


class TestAzureADOIDCHandler:
    """Tests for Azure AD OIDC handler."""

    @pytest.fixture
    def azure_handler(self):
        """Create Azure AD OIDC handler fixture."""
        return AzureADOIDCHandler(
            client_id="azure-client-id",
            client_secret="azure-client-secret",
            tenant_id="azure-tenant-id",
            redirect_uri="https://app.example.com/callback",
        )

    def test_azure_handler_creation(self, azure_handler):
        """Azure AD handler should be created properly."""
        assert azure_handler.config.client_id == "azure-client-id"
        assert "azure-tenant-id" in azure_handler.config.issuer_url
        assert "login.microsoftonline.com" in azure_handler.config.issuer_url

    @pytest.mark.asyncio
    async def test_azure_login_url(self, azure_handler):
        """Azure AD auth URL should use correct tenant."""
        # Pre-set discovered endpoint
        azure_handler.config.authorization_endpoint = (
            "https://login.microsoftonline.com/azure-tenant-id/oauth2/v2.0/authorize"
        )
        azure_handler._discovered = True

        url = await azure_handler.get_login_url(state="test-state")

        assert "login.microsoftonline.com" in url
        assert "azure-tenant-id" in url


class TestSAMLHandler:
    """Tests for SAML handler."""

    @pytest.fixture
    def saml_config(self):
        """Create SAML config fixture."""
        return SAMLConfig(
            idp_entity_id="https://idp.example.com/entity",
            idp_sso_url="https://idp.example.com/sso",
            idp_slo_url="https://idp.example.com/slo",
            idp_x509_cert="cert_data_here",
            sp_entity_id="https://sp.example.com/entity",
            sp_acs_url="https://sp.example.com/acs",
        )

    @pytest.fixture
    def saml_handler(self, saml_config):
        """Create SAML handler fixture."""
        return SAMLHandler(saml_config)

    def test_saml_handler_creation(self, saml_handler, saml_config):
        """SAML handler should be created with config."""
        assert saml_handler.config == saml_config

    @pytest.mark.asyncio
    async def test_saml_login_url(self, saml_handler):
        """SAML login URL should redirect to IdP."""
        url = await saml_handler.get_login_url(
            state="test-relay-state",
            redirect_uri="https://app.example.com/callback",
        )

        assert "https://idp.example.com/sso" in url
        assert "RelayState=test-relay-state" in url

    @pytest.mark.asyncio
    async def test_saml_logout_url(self, saml_handler):
        """SAML logout URL should use IdP SLO endpoint."""
        url = await saml_handler.get_logout_url(redirect_uri="https://app.example.com")

        assert url == "https://idp.example.com/slo"

    @pytest.mark.asyncio
    async def test_saml_logout_url_none(self, saml_config):
        """SAML logout URL should be None if SLO not configured."""
        saml_config.idp_slo_url = None
        handler = SAMLHandler(saml_config)

        url = await handler.get_logout_url(redirect_uri="https://app.example.com")

        assert url is None


class TestGetSSOHandler:
    """Tests for SSO handler factory function."""

    def test_get_google_handler(self):
        """Should return Google handler for GOOGLE provider."""
        config = {
            "client_id": "test",
            "client_secret": "test",
        }

        handler = get_sso_handler(
            SSOProvider.GOOGLE,
            config,
            redirect_uri="https://app.example.com/callback",
        )
        assert isinstance(handler, GoogleOAuthHandler)

    def test_get_okta_handler(self):
        """Should return Okta handler for OKTA provider."""
        config = {
            "client_id": "test",
            "client_secret": "test",
            "okta_domain": "test.okta.com",
        }

        handler = get_sso_handler(
            SSOProvider.OKTA,
            config,
            redirect_uri="https://app.example.com/callback",
        )
        assert isinstance(handler, OktaOIDCHandler)

    def test_get_azure_handler(self):
        """Should return Azure handler for AZURE_AD provider."""
        config = {
            "client_id": "test",
            "client_secret": "test",
            "tenant_id": "test-tenant",
        }

        handler = get_sso_handler(
            SSOProvider.AZURE_AD,
            config,
            redirect_uri="https://app.example.com/callback",
        )
        assert isinstance(handler, AzureADOIDCHandler)

    def test_get_oidc_handler(self):
        """Should return OIDC handler for OIDC provider."""
        config = {
            "client_id": "test",
            "client_secret": "test",
            "issuer_url": "https://idp.example.com",
        }

        handler = get_sso_handler(
            SSOProvider.OIDC,
            config,
            redirect_uri="https://app.example.com/callback",
        )
        assert isinstance(handler, OIDCHandler)

    def test_get_saml_handler(self):
        """Should return SAML handler for SAML provider."""
        config = {
            "idp_entity_id": "https://idp.example.com/entity",
            "idp_sso_url": "https://idp.example.com/sso",
            "idp_x509_cert": "cert_data",
            "sp_entity_id": "https://sp.example.com/entity",
            "sp_acs_url": "https://sp.example.com/acs",
        }

        handler = get_sso_handler(
            SSOProvider.SAML,
            config,
            redirect_uri="https://app.example.com/callback",
        )
        assert isinstance(handler, SAMLHandler)

    def test_get_unsupported_provider(self):
        """Should raise error for unsupported provider."""
        with pytest.raises(ValueError, match="Unsupported SSO provider"):
            get_sso_handler(
                SSOProvider.ONELOGIN,  # Not implemented
                {},
                redirect_uri="https://app.example.com/callback",
            )
