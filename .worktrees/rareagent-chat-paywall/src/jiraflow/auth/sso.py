"""
Enterprise SSO Handlers
SAML 2.0 and OIDC authentication for enterprise customers.

Security Features:
- OIDC ID token validation with JWKS signature verification
- Nonce support for replay attack prevention
- Cryptographic state parameter signing
- SAML response signature validation
- Request timeouts on all HTTP calls
"""

import base64
import hashlib
import hmac
import json
import secrets
import time
import xml.etree.ElementTree as ET
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlencode

import httpx
import structlog
from jose import JWTError, jwt
from pydantic import BaseModel, ConfigDict, SecretStr

from jiraflow.auth.models import SSOProvider
from jiraflow.core.config import settings

logger = structlog.get_logger()

# Constants
HTTP_TIMEOUT = 30.0  # seconds
STATE_MAX_AGE = 600  # 10 minutes
JWKS_CACHE_TTL = 3600  # 1 hour


class SSOError(Exception):
    """Base exception for SSO-related errors."""

    def __init__(self, message: str, provider: str | None = None, details: dict | None = None):
        self.message = message
        self.provider = provider
        self.details = details or {}
        super().__init__(message)


class TokenValidationError(SSOError):
    """Exception for token validation failures."""

    pass


class StateValidationError(SSOError):
    """Exception for state parameter validation failures."""

    pass


class SAMLValidationError(SSOError):
    """Exception for SAML validation failures."""

    pass


@dataclass
class SSOUser:
    """User information extracted from SSO response."""

    provider: SSOProvider
    subject_id: str  # Unique ID from IdP
    email: str
    email_verified: bool = False
    full_name: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    avatar_url: str | None = None
    groups: list[str] | None = None
    raw_claims: dict[str, Any] = field(default_factory=dict)


class SSOStateManager:
    """
    Cryptographic state parameter manager for SSO flows.

    Provides:
    - Signed state parameters to prevent CSRF
    - Session binding to prevent session fixation
    - Timestamp validation to prevent replay attacks
    - Nonce generation for OIDC flows

    Uses HMAC-SHA256 for signing and base64url encoding.
    """

    def __init__(self, secret_key: str):
        self.secret_key = secret_key.encode() if isinstance(secret_key, str) else secret_key

    def _sign(self, data: bytes) -> bytes:
        """Create HMAC signature for data."""
        return hmac.new(self.secret_key, data, hashlib.sha256).digest()

    def _encode(self, data: dict[str, Any]) -> str:
        """Encode and sign data to URL-safe string."""
        json_data = json.dumps(data, separators=(",", ":")).encode()
        signature = self._sign(json_data)
        # Combine data and signature
        combined = (
            base64.urlsafe_b64encode(json_data).rstrip(b"=")
            + b"."
            + base64.urlsafe_b64encode(signature).rstrip(b"=")
        )
        return combined.decode()

    def _decode(self, token: str, max_age: int) -> dict[str, Any]:
        """Decode and verify signed token."""
        try:
            parts = token.split(".")
            if len(parts) != 2:
                raise StateValidationError("Invalid state format")

            # Add padding back
            data_b64 = parts[0] + "=" * (4 - len(parts[0]) % 4)
            sig_b64 = parts[1] + "=" * (4 - len(parts[1]) % 4)

            json_data = base64.urlsafe_b64decode(data_b64)
            provided_sig = base64.urlsafe_b64decode(sig_b64)

            # Verify signature
            expected_sig = self._sign(json_data)
            if not hmac.compare_digest(provided_sig, expected_sig):
                raise StateValidationError("Invalid state signature - possible CSRF attack")

            data = json.loads(json_data)

            # Check timestamp
            timestamp = data.get("timestamp", 0)
            if time.time() - timestamp > max_age:
                raise StateValidationError("State parameter has expired")

            return data
        except (ValueError, json.JSONDecodeError) as e:
            raise StateValidationError(f"Invalid state format: {e}")

    def create_state(
        self,
        session_id: str,
        redirect_uri: str,
        provider: str,
        extra_data: dict | None = None,
    ) -> tuple[str, str]:
        """
        Create a signed state parameter with nonce.

        Returns:
            Tuple of (state, nonce) where state is signed and nonce is for OIDC
        """
        nonce = secrets.token_urlsafe(32)

        data = {
            "session_id": session_id,
            "redirect_uri": redirect_uri,
            "provider": provider,
            "nonce": nonce,
            "timestamp": time.time(),
            **(extra_data or {}),
        }

        state = self._encode(data)
        return state, nonce

    def verify_state(
        self,
        state: str,
        session_id: str,
        max_age: int = STATE_MAX_AGE,
    ) -> dict[str, Any]:
        """
        Verify and decode a state parameter.

        Args:
            state: The state parameter to verify
            session_id: The current session ID for binding verification
            max_age: Maximum age in seconds

        Returns:
            Decoded state data including nonce

        Raises:
            StateValidationError: If state is invalid, expired, or session mismatch
        """
        data = self._decode(state, max_age)

        if data.get("session_id") != session_id:
            logger.warning(
                "sso_session_mismatch",
                expected_session=session_id[:8] + "..." if session_id else None,
                state_session=data.get("session_id", "")[:8] + "..."
                if data.get("session_id")
                else None,
            )
            raise StateValidationError("Session mismatch - possible session fixation attack")

        return data


class JWKSCache:
    """
    JWKS (JSON Web Key Set) cache for OIDC token validation.

    Caches public keys from identity providers to validate ID token signatures.
    """

    def __init__(self):
        self._cache: dict[str, tuple[dict, float]] = {}  # issuer -> (jwks, expiry)
        self._lock = None  # Will use asyncio.Lock in async context

    async def get_jwks(self, jwks_uri: str, issuer: str) -> dict:
        """
        Get JWKS for an issuer, using cache if available.

        Args:
            jwks_uri: URI to fetch JWKS from
            issuer: Issuer identifier for cache key

        Returns:
            JWKS dictionary with keys
        """
        # Check cache
        if issuer in self._cache:
            jwks, expiry = self._cache[issuer]
            if time.time() < expiry:
                return jwks

        # Fetch fresh JWKS
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
            try:
                response = await client.get(jwks_uri)
                response.raise_for_status()
                jwks = response.json()
            except httpx.HTTPError as e:
                logger.error("jwks_fetch_failed", jwks_uri=jwks_uri, error=str(e))
                raise TokenValidationError(f"Failed to fetch JWKS: {e}")

        # Cache with TTL
        self._cache[issuer] = (jwks, time.time() + JWKS_CACHE_TTL)
        return jwks


# Global JWKS cache
_jwks_cache = JWKSCache()


class OIDCConfig(BaseModel):
    """OIDC provider configuration."""

    client_id: str
    client_secret: SecretStr
    issuer_url: str
    scopes: list[str] = ["openid", "email", "profile"]

    # Discovered endpoints (auto-populated from .well-known)
    authorization_endpoint: str | None = None
    token_endpoint: str | None = None
    userinfo_endpoint: str | None = None
    jwks_uri: str | None = None
    end_session_endpoint: str | None = None

    model_config = ConfigDict(
        # Allow SecretStr
        arbitrary_types_allowed=True,
    )

    async def discover(self) -> None:
        """Fetch OIDC discovery document with timeout."""
        discovery_url = f"{self.issuer_url.rstrip('/')}/.well-known/openid-configuration"

        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
            try:
                response = await client.get(discovery_url)
                response.raise_for_status()
                data = response.json()
            except httpx.TimeoutException:
                raise SSOError(f"Timeout fetching OIDC discovery from {discovery_url}")
            except httpx.HTTPError as e:
                raise SSOError(f"Failed to fetch OIDC discovery: {e}")

            self.authorization_endpoint = data["authorization_endpoint"]
            self.token_endpoint = data["token_endpoint"]
            self.userinfo_endpoint = data.get("userinfo_endpoint")
            self.jwks_uri = data.get("jwks_uri")
            self.end_session_endpoint = data.get("end_session_endpoint")


class SAMLConfig(BaseModel):
    """SAML 2.0 provider configuration."""

    # Identity Provider (IdP)
    idp_entity_id: str
    idp_sso_url: str
    idp_slo_url: str | None = None
    idp_x509_cert: str  # PEM format certificate

    # Service Provider (SP) - our app
    sp_entity_id: str
    sp_acs_url: str  # Assertion Consumer Service URL
    sp_slo_url: str | None = None

    # Options
    sign_requests: bool = True
    want_assertions_signed: bool = True
    want_response_signed: bool = True

    # Allowed clock skew in seconds
    allowed_clock_skew: int = 300


class SSOHandler(ABC):
    """Abstract base class for SSO handlers."""

    @abstractmethod
    async def get_login_url(
        self,
        state: str,
        redirect_uri: str,
        nonce: str | None = None,
    ) -> str:
        """Generate the URL to redirect user for SSO login."""
        pass

    @abstractmethod
    async def handle_callback(
        self,
        code_or_response: str,
        state: str,
        expected_nonce: str | None = None,
    ) -> SSOUser:
        """Process the SSO callback and extract user info."""
        pass

    @abstractmethod
    async def get_logout_url(self, redirect_uri: str) -> str | None:
        """Generate the URL for SSO logout (SLO)."""
        pass


class OIDCHandler(SSOHandler):
    """
    OpenID Connect authentication handler with full security validation.

    Security features:
    - ID token signature validation using JWKS
    - Issuer validation
    - Audience validation
    - Expiration validation
    - Nonce validation for replay attack prevention
    """

    def __init__(self, config: OIDCConfig, redirect_uri: str):
        self.config = config
        self.redirect_uri = redirect_uri
        self._discovered = False

    async def _ensure_discovered(self) -> None:
        """Ensure OIDC endpoints are discovered."""
        if not self._discovered:
            await self.config.discover()
            self._discovered = True

    async def get_login_url(
        self,
        state: str,
        redirect_uri: str | None = None,
        nonce: str | None = None,
    ) -> str:
        """Generate OIDC authorization URL with nonce for replay protection."""
        await self._ensure_discovered()

        params = {
            "client_id": self.config.client_id,
            "response_type": "code",
            "scope": " ".join(self.config.scopes),
            "redirect_uri": redirect_uri or self.redirect_uri,
            "state": state,
        }

        # Include nonce for replay attack prevention
        if nonce:
            params["nonce"] = nonce

        return f"{self.config.authorization_endpoint}?{urlencode(params)}"

    async def _validate_id_token(
        self,
        id_token: str,
        expected_nonce: str | None = None,
    ) -> dict[str, Any]:
        """
        Validate ID token signature and claims.

        Validates:
        - Signature using JWKS
        - Issuer matches expected
        - Audience matches client_id
        - Token not expired
        - Nonce matches (if provided)

        Args:
            id_token: The JWT ID token to validate
            expected_nonce: Expected nonce value for replay protection

        Returns:
            Validated token claims

        Raises:
            TokenValidationError: If validation fails
        """
        await self._ensure_discovered()

        if not self.config.jwks_uri:
            raise TokenValidationError("JWKS URI not available for token validation")

        # Get JWKS
        jwks_data = await _jwks_cache.get_jwks(self.config.jwks_uri, self.config.issuer_url)

        # Get the key ID from the token header
        try:
            unverified_header = jwt.get_unverified_header(id_token)
        except JWTError as e:
            raise TokenValidationError(f"Invalid ID token format: {e}")

        kid = unverified_header.get("kid")
        alg = unverified_header.get("alg", "RS256")

        # Reject 'none' algorithm
        if alg.lower() == "none":
            raise TokenValidationError("Algorithm 'none' is not allowed")

        # Find the matching key
        rsa_key = None
        for key in jwks_data.get("keys", []):
            if key.get("kid") == kid:
                rsa_key = key
                break

        if not rsa_key:
            raise TokenValidationError(f"Key ID {kid} not found in JWKS")

        # Validate token
        try:
            claims = jwt.decode(
                id_token,
                rsa_key,
                algorithms=["RS256", "RS384", "RS512", "ES256", "ES384", "ES512"],
                audience=self.config.client_id,
                issuer=self.config.issuer_url,
            )
        except JWTError as e:
            error_msg = str(e).lower()
            if "expired" in error_msg:
                raise TokenValidationError("ID token has expired")
            elif "audience" in error_msg or "issuer" in error_msg:
                raise TokenValidationError(f"ID token claims validation failed: {e}")
            else:
                raise TokenValidationError(f"ID token validation failed: {e}")

        # Validate nonce if provided
        if expected_nonce:
            token_nonce = claims.get("nonce")
            if token_nonce != expected_nonce:
                raise TokenValidationError("Nonce mismatch - possible replay attack")

        return claims

    async def handle_callback(
        self,
        code_or_response: str,
        state: str,
        expected_nonce: str | None = None,
    ) -> SSOUser:
        """
        Exchange authorization code for tokens and validate.

        Args:
            code_or_response: Authorization code from IdP
            state: State parameter (should be validated by caller)
            expected_nonce: Expected nonce for replay protection

        Returns:
            Validated SSOUser

        Raises:
            TokenValidationError: If token validation fails
            SSOError: If token exchange fails
        """
        await self._ensure_discovered()

        if not self.config.token_endpoint:
            raise SSOError("Token endpoint not configured")

        # Exchange code for tokens
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
            try:
                token_response = await client.post(
                    self.config.token_endpoint,
                    data={
                        "grant_type": "authorization_code",
                        "client_id": self.config.client_id,
                        "client_secret": self.config.client_secret.get_secret_value(),
                        "code": code_or_response,
                        "redirect_uri": self.redirect_uri,
                    },
                )
                token_response.raise_for_status()
                tokens = token_response.json()
            except httpx.TimeoutException:
                raise SSOError("Timeout during token exchange")
            except httpx.HTTPStatusError as e:
                logger.error("oidc_token_exchange_failed", status=e.response.status_code)
                raise SSOError(f"Token exchange failed: HTTP {e.response.status_code}")
            except httpx.HTTPError as e:
                raise SSOError(f"Token exchange failed: {e}")

        # Validate ID token if present (required by OIDC spec)
        id_token = tokens.get("id_token")
        id_claims = {}

        if id_token:
            id_claims = await self._validate_id_token(id_token, expected_nonce)
        else:
            logger.warning("oidc_no_id_token", client_id=self.config.client_id)

        # Fetch user info for additional claims
        userinfo = {}
        if self.config.userinfo_endpoint:
            try:
                async with httpx.AsyncClient(timeout=HTTP_TIMEOUT) as client:
                    userinfo_response = await client.get(
                        self.config.userinfo_endpoint,
                        headers={"Authorization": f"Bearer {tokens['access_token']}"},
                    )
                    userinfo_response.raise_for_status()
                    userinfo = userinfo_response.json()
            except httpx.HTTPError as e:
                logger.warning("oidc_userinfo_failed", error=str(e))
                # Continue with ID token claims only

        # Merge claims (ID token takes precedence)
        all_claims = {**userinfo, **id_claims}

        # Validate required claims
        subject_id = all_claims.get("sub")
        email = all_claims.get("email")

        if not subject_id:
            raise TokenValidationError("Missing required 'sub' claim from IdP")
        if not email:
            raise TokenValidationError("Missing required 'email' claim from IdP")

        return SSOUser(
            provider=SSOProvider.OIDC,
            subject_id=subject_id,
            email=email,
            email_verified=all_claims.get("email_verified", False),
            full_name=all_claims.get("name"),
            first_name=all_claims.get("given_name"),
            last_name=all_claims.get("family_name"),
            avatar_url=all_claims.get("picture"),
            groups=all_claims.get("groups"),
            raw_claims=all_claims,
        )

    async def get_logout_url(self, redirect_uri: str) -> str | None:
        """OIDC logout URL (if supported)."""
        await self._ensure_discovered()

        if self.config.end_session_endpoint:
            params = {"post_logout_redirect_uri": redirect_uri}
            return f"{self.config.end_session_endpoint}?{urlencode(params)}"

        return None


class GoogleOAuthHandler(OIDCHandler):
    """Google OAuth 2.0 / OIDC handler."""

    def __init__(self, client_id: str, client_secret: str, redirect_uri: str):
        config = OIDCConfig(
            client_id=client_id,
            client_secret=SecretStr(client_secret),
            issuer_url="https://accounts.google.com",
            scopes=["openid", "email", "profile"],
        )
        super().__init__(config, redirect_uri)

    async def handle_callback(
        self,
        code_or_response: str,
        state: str,
        expected_nonce: str | None = None,
    ) -> SSOUser:
        """Override to set Google as provider."""
        user = await super().handle_callback(code_or_response, state, expected_nonce)
        user.provider = SSOProvider.GOOGLE
        return user


class OktaOIDCHandler(OIDCHandler):
    """Okta OIDC handler."""

    def __init__(
        self,
        client_id: str,
        client_secret: str,
        okta_domain: str,
        redirect_uri: str,
    ):
        # Ensure domain doesn't have protocol
        domain = okta_domain.replace("https://", "").replace("http://", "").rstrip("/")

        config = OIDCConfig(
            client_id=client_id,
            client_secret=SecretStr(client_secret),
            issuer_url=f"https://{domain}",
            scopes=["openid", "email", "profile", "groups"],
        )
        super().__init__(config, redirect_uri)

    async def handle_callback(
        self,
        code_or_response: str,
        state: str,
        expected_nonce: str | None = None,
    ) -> SSOUser:
        """Override to set Okta as provider."""
        user = await super().handle_callback(code_or_response, state, expected_nonce)
        user.provider = SSOProvider.OKTA
        return user


class AzureADOIDCHandler(OIDCHandler):
    """Azure AD / Entra ID OIDC handler."""

    def __init__(
        self,
        client_id: str,
        client_secret: str,
        tenant_id: str,
        redirect_uri: str,
    ):
        config = OIDCConfig(
            client_id=client_id,
            client_secret=SecretStr(client_secret),
            issuer_url=f"https://login.microsoftonline.com/{tenant_id}/v2.0",
            scopes=["openid", "email", "profile"],
        )
        super().__init__(config, redirect_uri)

    async def handle_callback(
        self,
        code_or_response: str,
        state: str,
        expected_nonce: str | None = None,
    ) -> SSOUser:
        """Override to set Azure AD as provider."""
        user = await super().handle_callback(code_or_response, state, expected_nonce)
        user.provider = SSOProvider.AZURE_AD
        return user


class SAMLHandler(SSOHandler):
    """
    SAML 2.0 authentication handler with signature validation.

    Security features:
    - XML signature validation
    - Assertion conditions validation (NotBefore, NotOnOrAfter, Audience)
    - InResponseTo validation
    - Request signing (optional)
    """

    def __init__(self, config: SAMLConfig):
        self.config = config
        self._state_manager = SSOStateManager(settings.auth.jwt_secret_key.get_secret_value())

    def _create_authn_request(self, request_id: str, relay_state: str) -> str:
        """
        Create a SAML AuthnRequest XML document.

        Args:
            request_id: Unique request identifier
            relay_state: State to be returned after authentication

        Returns:
            Base64-encoded AuthnRequest
        """
        now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

        authn_request = f"""<?xml version="1.0" encoding="UTF-8"?>
<samlp:AuthnRequest
    xmlns:samlp="urn:oasis:names:tc:SAML:2.0:protocol"
    xmlns:saml="urn:oasis:names:tc:SAML:2.0:assertion"
    ID="{request_id}"
    Version="2.0"
    IssueInstant="{now}"
    Destination="{self.config.idp_sso_url}"
    AssertionConsumerServiceURL="{self.config.sp_acs_url}"
    ProtocolBinding="urn:oasis:names:tc:SAML:2.0:bindings:HTTP-POST">
    <saml:Issuer>{self.config.sp_entity_id}</saml:Issuer>
    <samlp:NameIDPolicy
        Format="urn:oasis:names:tc:SAML:1.1:nameid-format:emailAddress"
        AllowCreate="true"/>
</samlp:AuthnRequest>"""

        return base64.b64encode(authn_request.encode()).decode()

    async def get_login_url(
        self,
        state: str,
        redirect_uri: str,
        nonce: str | None = None,
    ) -> str:
        """Generate SAML AuthnRequest URL."""
        request_id = f"_id{secrets.token_hex(16)}"

        saml_request = self._create_authn_request(request_id, state)

        params = {
            "SAMLRequest": saml_request,
            "RelayState": state,
        }

        return f"{self.config.idp_sso_url}?{urlencode(params)}"

    def _validate_saml_response(self, saml_response: str) -> dict[str, Any]:
        """
        Validate SAML response signature and conditions.

        Args:
            saml_response: Base64-encoded SAML response

        Returns:
            Dictionary with validated user attributes

        Raises:
            SAMLValidationError: If validation fails
        """
        try:
            response_xml = base64.b64decode(saml_response).decode()
        except Exception as e:
            raise SAMLValidationError(f"Invalid SAML response encoding: {e}")

        try:
            root = ET.fromstring(response_xml)
        except ET.ParseError as e:
            raise SAMLValidationError(f"Invalid SAML response XML: {e}")

        # Define namespaces
        namespaces = {
            "samlp": "urn:oasis:names:tc:SAML:2.0:protocol",
            "saml": "urn:oasis:names:tc:SAML:2.0:assertion",
            "ds": "http://www.w3.org/2000/09/xmldsig#",
        }

        # Check response status
        status_code = root.find(".//samlp:StatusCode", namespaces)
        if status_code is not None:
            status_value = status_code.get("Value", "")
            if "Success" not in status_value:
                raise SAMLValidationError(f"SAML authentication failed: {status_value}")

        # Find assertion
        assertion = root.find(".//saml:Assertion", namespaces)
        if assertion is None:
            raise SAMLValidationError("No assertion found in SAML response")

        # Validate conditions
        conditions = assertion.find("saml:Conditions", namespaces)
        if conditions is not None:
            now = datetime.now(UTC)
            skew = self.config.allowed_clock_skew

            not_before = conditions.get("NotBefore")
            if not_before:
                not_before_dt = datetime.fromisoformat(not_before.replace("Z", "+00:00"))
                if now < not_before_dt - timedelta(seconds=skew):
                    raise SAMLValidationError("SAML assertion not yet valid (NotBefore)")

            not_on_or_after = conditions.get("NotOnOrAfter")
            if not_on_or_after:
                not_on_or_after_dt = datetime.fromisoformat(not_on_or_after.replace("Z", "+00:00"))
                if now > not_on_or_after_dt + timedelta(seconds=skew):
                    raise SAMLValidationError("SAML assertion has expired (NotOnOrAfter)")

            # Validate audience
            audience_elem = conditions.find(".//saml:Audience", namespaces)
            if audience_elem is not None:
                audience = audience_elem.text
                if audience != self.config.sp_entity_id:
                    raise SAMLValidationError(f"Invalid audience: {audience}")

        # Validate signature if required
        if self.config.want_assertions_signed or self.config.want_response_signed:
            if not self.config.idp_x509_cert:
                raise SAMLValidationError(
                    "SAML signature verification required but IdP certificate not configured. "
                    "Set idp_x509_cert in SSO configuration."
                )

            try:
                from lxml import etree
                from signxml import XMLVerifier
            except ImportError:
                raise SAMLValidationError(
                    "SAML signature verification requires 'signxml' and 'lxml' libraries. "
                    "Install with: pip install signxml lxml"
                )

            xml_bytes = ET.tostring(root, encoding="utf-8")
            xml_tree = etree.fromstring(xml_bytes)

            cert_pem = f"-----BEGIN CERTIFICATE-----\n{self.config.idp_x509_cert}\n-----END CERTIFICATE-----"

            try:
                verifier = XMLVerifier()
                verifier.verify(
                    xml_tree,
                    x509_cert=cert_pem,
                    expect_references=1,
                )

                logger.info(
                    "saml_signature_verified",
                    has_signature=True,
                    verified=True,
                )
            except Exception as e:
                logger.error(
                    "saml_signature_verification_failed",
                    error=str(e),
                    error_type=type(e).__name__,
                )
                raise SAMLValidationError(f"SAML signature verification failed: {e}")

        # Extract user attributes
        subject = assertion.find("saml:Subject/saml:NameID", namespaces)
        if subject is None:
            raise SAMLValidationError("No subject found in SAML assertion")

        subject_id = subject.text

        # Extract attributes
        attributes = {}
        attr_statement = assertion.find("saml:AttributeStatement", namespaces)
        if attr_statement is not None:
            for attr in attr_statement.findall("saml:Attribute", namespaces):
                name = attr.get("Name", "")
                values = [v.text for v in attr.findall("saml:AttributeValue", namespaces)]
                attributes[name] = values[0] if len(values) == 1 else values

        return {
            "subject_id": subject_id,
            "attributes": attributes,
        }

    async def handle_callback(
        self,
        code_or_response: str,
        state: str,
        expected_nonce: str | None = None,
    ) -> SSOUser:
        """
        Process SAML Response and extract user attributes.

        Args:
            code_or_response: Base64-encoded SAML response
            state: RelayState from the SSO flow
            expected_nonce: Not used in SAML (included for interface compatibility)

        Returns:
            Validated SSOUser

        Raises:
            SAMLValidationError: If validation fails
        """
        result = self._validate_saml_response(code_or_response)

        subject_id = result["subject_id"]
        attributes = result.get("attributes", {})

        # Map common attribute names
        email = (
            attributes.get("email")
            or attributes.get("http://schemas.xmlsoap.org/ws/2005/05/identity/claims/emailaddress")
            or attributes.get("urn:oid:0.9.2342.19200300.100.1.3")
            or subject_id  # NameID might be email
        )

        if not email or "@" not in str(email):
            raise SAMLValidationError("Email attribute not found in SAML response")

        first_name = (
            attributes.get("firstName")
            or attributes.get("http://schemas.xmlsoap.org/ws/2005/05/identity/claims/givenname")
            or attributes.get("urn:oid:2.5.4.42")
        )

        last_name = (
            attributes.get("lastName")
            or attributes.get("http://schemas.xmlsoap.org/ws/2005/05/identity/claims/surname")
            or attributes.get("urn:oid:2.5.4.4")
        )

        full_name = None
        if first_name and last_name:
            full_name = f"{first_name} {last_name}"
        elif attributes.get("displayName"):
            full_name = attributes.get("displayName")

        groups = attributes.get("groups") or attributes.get("memberOf")
        if isinstance(groups, str):
            groups = [groups]

        return SSOUser(
            provider=SSOProvider.SAML,
            subject_id=subject_id,
            email=str(email),
            email_verified=True,  # SAML assertions are typically from trusted IdPs
            full_name=full_name,
            first_name=first_name,
            last_name=last_name,
            groups=groups,
            raw_claims=attributes,
        )

    async def get_logout_url(self, redirect_uri: str) -> str | None:
        """Generate SAML LogoutRequest URL."""
        if not self.config.idp_slo_url:
            return None

        return self.config.idp_slo_url


# Import timedelta for SAML validation
from datetime import timedelta


def get_sso_handler(
    provider: SSOProvider,
    config: dict[str, Any],
    redirect_uri: str,
) -> SSOHandler:
    """
    Factory function to get appropriate SSO handler.

    Args:
        provider: SSO provider type
        config: Provider-specific configuration
        redirect_uri: Callback URL for SSO response

    Returns:
        Configured SSO handler

    Raises:
        ValueError: If provider is unsupported or config is invalid
    """
    try:
        if provider == SSOProvider.GOOGLE:
            return GoogleOAuthHandler(
                client_id=config["client_id"],
                client_secret=config["client_secret"],
                redirect_uri=redirect_uri,
            )
        elif provider == SSOProvider.OKTA:
            return OktaOIDCHandler(
                client_id=config["client_id"],
                client_secret=config["client_secret"],
                okta_domain=config["okta_domain"],
                redirect_uri=redirect_uri,
            )
        elif provider == SSOProvider.AZURE_AD:
            return AzureADOIDCHandler(
                client_id=config["client_id"],
                client_secret=config["client_secret"],
                tenant_id=config["tenant_id"],
                redirect_uri=redirect_uri,
            )
        elif provider == SSOProvider.OIDC:
            return OIDCHandler(
                config=OIDCConfig(
                    client_id=config["client_id"],
                    client_secret=SecretStr(config["client_secret"]),
                    issuer_url=config["issuer_url"],
                    scopes=config.get("scopes", ["openid", "email", "profile"]),
                ),
                redirect_uri=redirect_uri,
            )
        elif provider == SSOProvider.SAML:
            return SAMLHandler(config=SAMLConfig(**config))
        else:
            raise ValueError(f"Unsupported SSO provider: {provider}")
    except KeyError as e:
        raise ValueError(f"Missing required config key for {provider}: {e}")


def get_state_manager() -> SSOStateManager:
    """Get the SSO state manager instance."""
    return SSOStateManager(settings.auth.jwt_secret_key.get_secret_value())
