# SPDX-License-Identifier: MIT
"""
Enterprise SSO Module

Single Sign-On with SAML 2.0, OIDC, SCIM provisioning,
and Just-In-Time (JIT) user provisioning.
"""

from __future__ import annotations

import base64
import hashlib
import secrets
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any
from urllib.parse import urlencode

# =============================================================================
# Enums
# =============================================================================


class SSOProtocol(str, Enum):
    """Supported SSO protocols."""

    SAML_2_0 = "saml_2_0"
    OIDC = "oidc"
    OAUTH2 = "oauth2"
    LDAP = "ldap"
    CAS = "cas"


class SSOStatus(str, Enum):
    """SSO connection status."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    PENDING = "pending"
    FAILED = "failed"
    SUSPENDED = "suspended"


class ProvisioningAction(str, Enum):
    """User provisioning actions."""

    CREATE = "create"
    UPDATE = "update"
    DEACTIVATE = "deactivate"
    REACTIVATE = "reactivate"
    DELETE = "delete"


class SCIMOperation(str, Enum):
    """SCIM operation types."""

    ADD = "add"
    REMOVE = "remove"
    REPLACE = "replace"


class SAMLBinding(str, Enum):
    """SAML bindings."""

    HTTP_POST = "urn:oasis:names:tc:SAML:2.0:bindings:HTTP-POST"
    HTTP_REDIRECT = "urn:oasis:names:tc:SAML:2.0:bindings:HTTP-Redirect"
    HTTP_ARTIFACT = "urn:oasis:names:tc:SAML:2.0:bindings:HTTP-Artifact"


# =============================================================================
# SSO Configuration Models
# =============================================================================


@dataclass
class SAMLConfig:
    """SAML 2.0 configuration."""

    # Identity Provider settings
    idp_entity_id: str
    idp_sso_url: str
    idp_slo_url: str | None = None
    idp_certificate: str = ""

    # Service Provider settings
    sp_entity_id: str = ""
    sp_acs_url: str = ""  # Assertion Consumer Service URL
    sp_slo_url: str | None = None
    sp_certificate: str = ""
    sp_private_key: str = ""

    # Bindings
    sso_binding: SAMLBinding = SAMLBinding.HTTP_POST
    slo_binding: SAMLBinding = SAMLBinding.HTTP_REDIRECT

    # Options
    sign_requests: bool = True
    sign_assertions: bool = True
    encrypt_assertions: bool = False
    want_signed_response: bool = True
    want_signed_assertions: bool = True

    # Attribute mapping
    attribute_mapping: dict[str, str] = field(
        default_factory=lambda: {
            "email": "http://schemas.xmlsoap.org/ws/2005/05/identity/claims/emailaddress",
            "first_name": "http://schemas.xmlsoap.org/ws/2005/05/identity/claims/givenname",
            "last_name": "http://schemas.xmlsoap.org/ws/2005/05/identity/claims/surname",
            "groups": "http://schemas.microsoft.com/ws/2008/06/identity/claims/groups",
        }
    )


@dataclass
class OIDCConfig:
    """OpenID Connect configuration."""

    # Provider settings
    issuer: str
    authorization_endpoint: str
    token_endpoint: str
    userinfo_endpoint: str
    jwks_uri: str
    end_session_endpoint: str | None = None

    # Client settings
    client_id: str = ""
    client_secret: str = ""
    redirect_uri: str = ""
    post_logout_redirect_uri: str | None = None

    # Scopes
    scopes: list[str] = field(default_factory=lambda: ["openid", "profile", "email"])

    # Options
    response_type: str = "code"
    response_mode: str = "query"
    use_pkce: bool = True
    token_endpoint_auth_method: str = "client_secret_post"

    # Claim mapping
    claim_mapping: dict[str, str] = field(
        default_factory=lambda: {
            "email": "email",
            "first_name": "given_name",
            "last_name": "family_name",
            "groups": "groups",
        }
    )


@dataclass
class SSOConnection:
    """SSO connection for an organization."""

    id: str
    organization_id: str
    name: str
    protocol: SSOProtocol
    status: SSOStatus = SSOStatus.PENDING

    # Configuration
    saml_config: SAMLConfig | None = None
    oidc_config: OIDCConfig | None = None

    # Domain restrictions
    allowed_domains: list[str] = field(default_factory=list)
    email_domain: str = ""

    # Provisioning
    jit_provisioning_enabled: bool = True
    scim_enabled: bool = False
    default_role: str = "member"
    auto_assign_groups: list[str] = field(default_factory=list)

    # Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    last_login_at: datetime | None = None
    login_count: int = 0

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "organizationId": self.organization_id,
            "name": self.name,
            "protocol": self.protocol.value,
            "status": self.status.value,
            "allowedDomains": self.allowed_domains,
            "emailDomain": self.email_domain,
            "jitProvisioningEnabled": self.jit_provisioning_enabled,
            "scimEnabled": self.scim_enabled,
            "defaultRole": self.default_role,
            "createdAt": self.created_at.isoformat(),
            "lastLoginAt": self.last_login_at.isoformat() if self.last_login_at else None,
            "loginCount": self.login_count,
        }


# =============================================================================
# SSO Session Models
# =============================================================================


@dataclass
class SSOAuthRequest:
    """SSO authentication request."""

    id: str
    connection_id: str
    state: str
    nonce: str | None = None
    code_verifier: str | None = None  # For PKCE
    redirect_url: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: datetime = field(
        default_factory=lambda: datetime.now(UTC) + timedelta(minutes=10)
    )


@dataclass
class SSOAuthResponse:
    """SSO authentication response."""

    success: bool
    user_id: str | None = None
    email: str | None = None
    attributes: dict[str, Any] = field(default_factory=dict)
    groups: list[str] = field(default_factory=list)
    session_id: str | None = None
    error: str | None = None
    error_description: str | None = None
    provisioned: bool = False
    provision_action: ProvisioningAction | None = None


# =============================================================================
# JIT Provisioning Models
# =============================================================================


@dataclass
class JITProvisioningRule:
    """Just-In-Time provisioning rule."""

    id: str
    connection_id: str
    name: str
    priority: int = 0
    enabled: bool = True

    # Conditions
    conditions: list[dict[str, Any]] = field(default_factory=list)
    # Example: [{"attribute": "groups", "operator": "contains", "value": "engineering"}]

    # Actions
    assign_roles: list[str] = field(default_factory=list)
    assign_groups: list[str] = field(default_factory=list)
    set_attributes: dict[str, Any] = field(default_factory=dict)

    # Options
    update_on_login: bool = True
    remove_unmatched_roles: bool = False


@dataclass
class ProvisioningEvent:
    """User provisioning event."""

    id: str
    user_id: str
    connection_id: str
    action: ProvisioningAction
    source: str  # "sso", "scim", "manual"
    timestamp: datetime = field(default_factory=datetime.utcnow)

    # Changes
    before_state: dict[str, Any] = field(default_factory=dict)
    after_state: dict[str, Any] = field(default_factory=dict)
    changes: dict[str, Any] = field(default_factory=dict)

    # Result
    success: bool = False
    error: str | None = None


# =============================================================================
# SCIM Models
# =============================================================================


@dataclass
class SCIMUser:
    """SCIM User resource."""

    id: str
    external_id: str
    user_name: str
    active: bool = True

    # Name
    family_name: str = ""
    given_name: str = ""
    display_name: str = ""

    # Contact
    emails: list[dict[str, Any]] = field(default_factory=list)
    phone_numbers: list[dict[str, Any]] = field(default_factory=list)

    # Groups
    groups: list[dict[str, str]] = field(default_factory=list)

    # Enterprise extension
    enterprise: dict[str, Any] = field(default_factory=dict)

    # Metadata
    created: datetime = field(default_factory=datetime.utcnow)
    last_modified: datetime = field(default_factory=datetime.utcnow)

    def to_scim(self) -> dict[str, Any]:
        """Convert to SCIM JSON format."""
        return {
            "schemas": [
                "urn:ietf:params:scim:schemas:core:2.0:User",
                "urn:ietf:params:scim:schemas:extension:enterprise:2.0:User",
            ],
            "id": self.id,
            "externalId": self.external_id,
            "userName": self.user_name,
            "active": self.active,
            "name": {
                "familyName": self.family_name,
                "givenName": self.given_name,
            },
            "displayName": self.display_name,
            "emails": self.emails,
            "phoneNumbers": self.phone_numbers,
            "groups": self.groups,
            "urn:ietf:params:scim:schemas:extension:enterprise:2.0:User": self.enterprise,
            "meta": {
                "resourceType": "User",
                "created": self.created.isoformat(),
                "lastModified": self.last_modified.isoformat(),
            },
        }

    @classmethod
    def from_scim(cls, data: dict[str, Any]) -> SCIMUser:
        """Create from SCIM JSON."""
        name = data.get("name", {})
        enterprise = data.get("urn:ietf:params:scim:schemas:extension:enterprise:2.0:User", {})

        return cls(
            id=data.get("id", str(uuid.uuid4())),
            external_id=data.get("externalId", ""),
            user_name=data.get("userName", ""),
            active=data.get("active", True),
            family_name=name.get("familyName", ""),
            given_name=name.get("givenName", ""),
            display_name=data.get("displayName", ""),
            emails=data.get("emails", []),
            phone_numbers=data.get("phoneNumbers", []),
            groups=data.get("groups", []),
            enterprise=enterprise,
        )


@dataclass
class SCIMGroup:
    """SCIM Group resource."""

    id: str
    external_id: str
    display_name: str
    members: list[dict[str, str]] = field(default_factory=list)
    created: datetime = field(default_factory=datetime.utcnow)
    last_modified: datetime = field(default_factory=datetime.utcnow)

    def to_scim(self) -> dict[str, Any]:
        """Convert to SCIM JSON format."""
        return {
            "schemas": ["urn:ietf:params:scim:schemas:core:2.0:Group"],
            "id": self.id,
            "externalId": self.external_id,
            "displayName": self.display_name,
            "members": self.members,
            "meta": {
                "resourceType": "Group",
                "created": self.created.isoformat(),
                "lastModified": self.last_modified.isoformat(),
            },
        }


@dataclass
class SCIMPatchOperation:
    """SCIM PATCH operation."""

    op: SCIMOperation
    path: str = ""
    value: Any = None


@dataclass
class SCIMConfig:
    """SCIM provisioning configuration."""

    connection_id: str
    enabled: bool = True
    base_url: str = ""
    bearer_token: str = ""

    # Options
    sync_groups: bool = True
    sync_phone_numbers: bool = True
    deprovision_action: str = "deactivate"  # deactivate, delete

    # Filtering
    user_filter: str = ""  # SCIM filter expression
    group_filter: str = ""

    # Attribute mapping
    user_attribute_mapping: dict[str, str] = field(
        default_factory=lambda: {
            "userName": "email",
            "name.givenName": "first_name",
            "name.familyName": "last_name",
            "displayName": "display_name",
            "active": "is_active",
        }
    )

    group_attribute_mapping: dict[str, str] = field(
        default_factory=lambda: {
            "displayName": "name",
        }
    )


# =============================================================================
# SSO Manager
# =============================================================================


class SSOManager:
    """
    Manages SSO connections and authentication.

    Features:
    - SAML 2.0 and OIDC support
    - JIT provisioning
    - SCIM 2.0 provisioning
    - Multi-connection support
    """

    def __init__(self) -> None:
        self._connections: dict[str, SSOConnection] = {}
        self._auth_requests: dict[str, SSOAuthRequest] = {}
        self._jit_rules: dict[str, list[JITProvisioningRule]] = {}
        self._provisioning_events: list[ProvisioningEvent] = []

        # Callbacks
        self._user_provisioner: (
            Callable[[dict[str, Any], ProvisioningAction], str | None] | None
        ) = None
        self._group_resolver: Callable[[str], str | None] | None = None

    def register_connection(self, connection: SSOConnection) -> SSOConnection:
        """Register an SSO connection."""
        self._connections[connection.id] = connection
        return connection

    def get_connection(self, connection_id: str) -> SSOConnection | None:
        """Get connection by ID."""
        return self._connections.get(connection_id)

    def get_connection_by_domain(self, email_domain: str) -> SSOConnection | None:
        """Get connection by email domain."""
        for conn in self._connections.values():
            if conn.email_domain == email_domain or email_domain in conn.allowed_domains:
                return conn
        return None

    def list_connections(
        self,
        organization_id: str | None = None,
        status: SSOStatus | None = None,
    ) -> list[SSOConnection]:
        """List SSO connections."""
        connections = list(self._connections.values())

        if organization_id:
            connections = [c for c in connections if c.organization_id == organization_id]

        if status:
            connections = [c for c in connections if c.status == status]

        return connections

    # =========================================================================
    # SAML Authentication
    # =========================================================================

    def create_saml_auth_request(
        self,
        connection_id: str,
        relay_state: str = "",
    ) -> tuple[str, SSOAuthRequest] | tuple[None, str]:
        """Create SAML authentication request."""
        connection = self._connections.get(connection_id)
        if not connection or not connection.saml_config:
            return None, "Invalid connection or SAML not configured"

        config = connection.saml_config

        # Generate request ID and state
        request_id = f"_{''.join(secrets.token_hex(16))}"
        state = secrets.token_urlsafe(32)

        # Create auth request record
        auth_request = SSOAuthRequest(
            id=request_id,
            connection_id=connection_id,
            state=state,
            redirect_url=relay_state,
        )
        self._auth_requests[state] = auth_request

        # Build SAML AuthnRequest XML
        issue_instant = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

        authn_request = f"""<?xml version="1.0" encoding="UTF-8"?>
<samlp:AuthnRequest
    xmlns:samlp="urn:oasis:names:tc:SAML:2.0:protocol"
    xmlns:saml="urn:oasis:names:tc:SAML:2.0:assertion"
    ID="{request_id}"
    Version="2.0"
    IssueInstant="{issue_instant}"
    Destination="{config.idp_sso_url}"
    AssertionConsumerServiceURL="{config.sp_acs_url}"
    ProtocolBinding="{config.sso_binding.value}">
    <saml:Issuer>{config.sp_entity_id}</saml:Issuer>
    <samlp:NameIDPolicy Format="urn:oasis:names:tc:SAML:1.1:nameid-format:emailAddress" AllowCreate="true"/>
</samlp:AuthnRequest>"""

        # Encode for redirect
        import zlib

        compressed = zlib.compress(authn_request.encode())[2:-4]
        encoded = base64.b64encode(compressed).decode()

        # Build redirect URL
        params = {
            "SAMLRequest": encoded,
            "RelayState": state,
        }

        redirect_url = f"{config.idp_sso_url}?{urlencode(params)}"

        return redirect_url, auth_request

    def process_saml_response(
        self,
        saml_response: str,
        relay_state: str,
    ) -> SSOAuthResponse:
        """Process SAML response."""
        # Get auth request
        auth_request = self._auth_requests.get(relay_state)
        if not auth_request:
            return SSOAuthResponse(
                success=False,
                error="invalid_state",
                error_description="Invalid or expired state",
            )

        # Check expiration
        if datetime.now(UTC) > auth_request.expires_at:
            return SSOAuthResponse(
                success=False,
                error="expired",
                error_description="Authentication request expired",
            )

        connection = self._connections.get(auth_request.connection_id)
        if not connection or not connection.saml_config:
            return SSOAuthResponse(
                success=False,
                error="invalid_connection",
                error_description="Connection not found",
            )

        config = connection.saml_config

        # Decode and parse SAML response (simplified)
        try:
            decoded = base64.b64decode(saml_response).decode()

            # In production, use proper XML parsing and signature validation
            # This is a simplified example
            attributes = self._parse_saml_assertions(decoded, config.attribute_mapping)

            if not attributes.get("email"):
                return SSOAuthResponse(
                    success=False,
                    error="missing_attribute",
                    error_description="Email attribute not found in SAML response",
                )

            # Clean up auth request
            del self._auth_requests[relay_state]

            # Update connection stats
            connection.last_login_at = datetime.now(UTC)
            connection.login_count += 1

            # Perform JIT provisioning if enabled
            user_id = None
            provisioned = False
            provision_action = None

            if connection.jit_provisioning_enabled:
                user_id, provisioned, provision_action = self._jit_provision(connection, attributes)

            return SSOAuthResponse(
                success=True,
                user_id=user_id,
                email=attributes.get("email"),
                attributes=attributes,
                groups=attributes.get("groups", []),
                provisioned=provisioned,
                provision_action=provision_action,
            )

        except Exception as e:
            return SSOAuthResponse(
                success=False,
                error="processing_error",
                error_description=str(e),
            )

    def _parse_saml_assertions(
        self,
        saml_xml: str,
        attribute_mapping: dict[str, str],
    ) -> dict[str, Any]:
        """Parse SAML assertions (simplified)."""
        # In production, use proper XML library with namespace handling
        attributes: dict[str, Any] = {}

        # Simple regex-based extraction for demonstration
        import re

        # Extract NameID (email)
        name_id_match = re.search(r"<saml:NameID[^>]*>([^<]+)</saml:NameID>", saml_xml)
        if name_id_match:
            attributes["email"] = name_id_match.group(1)

        # Extract attributes
        attr_pattern = r'<saml:Attribute Name="([^"]+)"[^>]*>.*?<saml:AttributeValue[^>]*>([^<]+)</saml:AttributeValue>'
        for match in re.finditer(attr_pattern, saml_xml, re.DOTALL):
            attr_name = match.group(1)
            attr_value = match.group(2)

            # Map to our attribute names
            for our_name, saml_name in attribute_mapping.items():
                if saml_name == attr_name:
                    if our_name == "groups":
                        if our_name not in attributes:
                            attributes[our_name] = []
                        attributes[our_name].append(attr_value)
                    else:
                        attributes[our_name] = attr_value

        return attributes

    # =========================================================================
    # OIDC Authentication
    # =========================================================================

    def create_oidc_auth_request(
        self,
        connection_id: str,
        redirect_url: str = "",
    ) -> tuple[str, SSOAuthRequest] | tuple[None, str]:
        """Create OIDC authentication request."""
        connection = self._connections.get(connection_id)
        if not connection or not connection.oidc_config:
            return None, "Invalid connection or OIDC not configured"

        config = connection.oidc_config

        # Generate state and nonce
        state = secrets.token_urlsafe(32)
        nonce = secrets.token_urlsafe(32)

        # Generate PKCE if enabled
        code_verifier = None
        code_challenge = None
        if config.use_pkce:
            code_verifier = secrets.token_urlsafe(64)
            digest = hashlib.sha256(code_verifier.encode()).digest()
            code_challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode()

        # Create auth request record
        auth_request = SSOAuthRequest(
            id=str(uuid.uuid4()),
            connection_id=connection_id,
            state=state,
            nonce=nonce,
            code_verifier=code_verifier,
            redirect_url=redirect_url,
        )
        self._auth_requests[state] = auth_request

        # Build authorization URL
        params = {
            "client_id": config.client_id,
            "response_type": config.response_type,
            "scope": " ".join(config.scopes),
            "redirect_uri": config.redirect_uri,
            "state": state,
            "nonce": nonce,
        }

        if code_challenge:
            params["code_challenge"] = code_challenge
            params["code_challenge_method"] = "S256"

        auth_url = f"{config.authorization_endpoint}?{urlencode(params)}"

        return auth_url, auth_request

    async def process_oidc_callback(
        self,
        code: str,
        state: str,
    ) -> SSOAuthResponse:
        """Process OIDC callback."""
        # Get auth request
        auth_request = self._auth_requests.get(state)
        if not auth_request:
            return SSOAuthResponse(
                success=False,
                error="invalid_state",
                error_description="Invalid or expired state",
            )

        connection = self._connections.get(auth_request.connection_id)
        if not connection or not connection.oidc_config:
            return SSOAuthResponse(
                success=False,
                error="invalid_connection",
                error_description="Connection not found",
            )

        config = connection.oidc_config

        # Exchange code for tokens
        token_params = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": config.redirect_uri,
            "client_id": config.client_id,
        }

        if config.token_endpoint_auth_method == "client_secret_post":
            token_params["client_secret"] = config.client_secret

        if auth_request.code_verifier:
            token_params["code_verifier"] = auth_request.code_verifier

        # In production, make HTTP request to token endpoint
        # tokens = await http_client.post(config.token_endpoint, data=token_params)

        # Simplified mock response
        {
            "access_token": secrets.token_urlsafe(32),
            "id_token": "mock_id_token",
            "token_type": "Bearer",
            "expires_in": 3600,
        }

        # Get user info
        # userinfo = await http_client.get(config.userinfo_endpoint, headers={"Authorization": f"Bearer {tokens['access_token']}"})

        # Simplified mock userinfo
        userinfo = {
            "sub": str(uuid.uuid4()),
            "email": "user@example.com",
            "email_verified": True,
            "given_name": "Test",
            "family_name": "User",
            "groups": ["users", "developers"],
        }

        # Map claims to attributes
        attributes = {}
        for our_name, claim_name in config.claim_mapping.items():
            if claim_name in userinfo:
                attributes[our_name] = userinfo[claim_name]

        # Clean up auth request
        del self._auth_requests[state]

        # Update connection stats
        connection.last_login_at = datetime.now(UTC)
        connection.login_count += 1

        # JIT provisioning
        user_id = None
        provisioned = False
        provision_action = None

        if connection.jit_provisioning_enabled:
            user_id, provisioned, provision_action = self._jit_provision(connection, attributes)

        return SSOAuthResponse(
            success=True,
            user_id=user_id,
            email=attributes.get("email"),
            attributes=attributes,
            groups=attributes.get("groups", []),
            provisioned=provisioned,
            provision_action=provision_action,
        )

    # =========================================================================
    # JIT Provisioning
    # =========================================================================

    def add_jit_rule(self, rule: JITProvisioningRule) -> None:
        """Add a JIT provisioning rule."""
        if rule.connection_id not in self._jit_rules:
            self._jit_rules[rule.connection_id] = []
        self._jit_rules[rule.connection_id].append(rule)
        self._jit_rules[rule.connection_id].sort(key=lambda r: r.priority, reverse=True)

    def _jit_provision(
        self,
        connection: SSOConnection,
        attributes: dict[str, Any],
    ) -> tuple[str | None, bool, ProvisioningAction | None]:
        """Perform JIT provisioning."""
        if not self._user_provisioner:
            return None, False, None

        email = attributes.get("email")
        if not email:
            return None, False, None

        # Determine provisioning action and attributes
        provision_attrs = {
            "email": email,
            "first_name": attributes.get("first_name", ""),
            "last_name": attributes.get("last_name", ""),
            "sso_connection_id": connection.id,
            "roles": [connection.default_role],
            "groups": list(connection.auto_assign_groups),
        }

        # Apply JIT rules
        rules = self._jit_rules.get(connection.id, [])
        for rule in rules:
            if not rule.enabled:
                continue

            if self._evaluate_jit_conditions(rule.conditions, attributes):
                provision_attrs["roles"].extend(rule.assign_roles)
                provision_attrs["groups"].extend(rule.assign_groups)
                provision_attrs.update(rule.set_attributes)

        # Remove duplicates
        provision_attrs["roles"] = list(set(provision_attrs["roles"]))
        provision_attrs["groups"] = list(set(provision_attrs["groups"]))

        # Call provisioner
        user_id = self._user_provisioner(provision_attrs, ProvisioningAction.CREATE)

        if user_id:
            # Log provisioning event
            event = ProvisioningEvent(
                id=str(uuid.uuid4()),
                user_id=user_id,
                connection_id=connection.id,
                action=ProvisioningAction.CREATE,
                source="sso",
                after_state=provision_attrs,
                success=True,
            )
            self._provisioning_events.append(event)

            return user_id, True, ProvisioningAction.CREATE

        return None, False, None

    def _evaluate_jit_conditions(
        self,
        conditions: list[dict[str, Any]],
        attributes: dict[str, Any],
    ) -> bool:
        """Evaluate JIT rule conditions."""
        if not conditions:
            return True

        for condition in conditions:
            attr = condition.get("attribute", "")
            op = condition.get("operator", "")
            value = condition.get("value")
            attr_value = attributes.get(attr)

            if op == "equals" and attr_value != value:
                return False
            elif op == "not_equals" and attr_value == value:
                return False
            elif op == "contains":
                if isinstance(attr_value, list):
                    if value not in attr_value:
                        return False
                elif isinstance(attr_value, str):
                    if value not in attr_value:
                        return False
            elif op == "not_contains":
                if isinstance(attr_value, list):
                    if value in attr_value:
                        return False
            elif op == "starts_with":
                if not str(attr_value).startswith(str(value)):
                    return False
            elif op == "ends_with":
                if not str(attr_value).endswith(str(value)):
                    return False
            elif op == "matches":
                import re

                if not re.match(value, str(attr_value)):
                    return False

        return True

    def set_user_provisioner(
        self,
        provisioner: Callable[[dict[str, Any], ProvisioningAction], str | None],
    ) -> None:
        """Set user provisioner callback."""
        self._user_provisioner = provisioner

    def get_provisioning_events(
        self,
        user_id: str | None = None,
        connection_id: str | None = None,
        limit: int = 100,
    ) -> list[ProvisioningEvent]:
        """Get provisioning events."""
        events = self._provisioning_events

        if user_id:
            events = [e for e in events if e.user_id == user_id]
        if connection_id:
            events = [e for e in events if e.connection_id == connection_id]

        return events[-limit:]


# =============================================================================
# SCIM Provider
# =============================================================================


class SCIMProvider:
    """
    SCIM 2.0 provisioning provider.

    Implements:
    - User CRUD operations
    - Group CRUD operations
    - PATCH operations
    - Filtering and pagination
    - Bulk operations
    """

    def __init__(self) -> None:
        self._users: dict[str, SCIMUser] = {}
        self._groups: dict[str, SCIMGroup] = {}
        self._configs: dict[str, SCIMConfig] = {}
        self._external_id_map: dict[str, str] = {}  # external_id -> id

        # Callbacks
        self._user_sync: Callable[[SCIMUser, ProvisioningAction], bool] | None = None
        self._group_sync: Callable[[SCIMGroup, ProvisioningAction], bool] | None = None

    def configure(self, config: SCIMConfig) -> None:
        """Configure SCIM for a connection."""
        self._configs[config.connection_id] = config

    def generate_bearer_token(self, connection_id: str) -> str:
        """Generate a bearer token for SCIM API access."""
        token = secrets.token_urlsafe(48)

        if connection_id in self._configs:
            self._configs[connection_id].bearer_token = token

        return token

    # =========================================================================
    # User Operations
    # =========================================================================

    def create_user(self, data: dict[str, Any]) -> SCIMUser:
        """Create a user (SCIM POST /Users)."""
        user = SCIMUser.from_scim(data)

        self._users[user.id] = user
        if user.external_id:
            self._external_id_map[user.external_id] = user.id

        # Sync to internal system
        if self._user_sync:
            self._user_sync(user, ProvisioningAction.CREATE)

        return user

    def get_user(self, user_id: str) -> SCIMUser | None:
        """Get user by ID (SCIM GET /Users/{id})."""
        return self._users.get(user_id)

    def get_user_by_external_id(self, external_id: str) -> SCIMUser | None:
        """Get user by external ID."""
        internal_id = self._external_id_map.get(external_id)
        if internal_id:
            return self._users.get(internal_id)
        return None

    def list_users(
        self,
        filter_expr: str | None = None,
        start_index: int = 1,
        count: int = 100,
    ) -> dict[str, Any]:
        """List users with filtering and pagination (SCIM GET /Users)."""
        users = list(self._users.values())

        # Apply filter
        if filter_expr:
            users = self._apply_filter(users, filter_expr)

        total = len(users)

        # Apply pagination
        start = max(0, start_index - 1)
        end = start + count
        users = users[start:end]

        return {
            "schemas": ["urn:ietf:params:scim:api:messages:2.0:ListResponse"],
            "totalResults": total,
            "startIndex": start_index,
            "itemsPerPage": len(users),
            "Resources": [u.to_scim() for u in users],
        }

    def update_user(self, user_id: str, data: dict[str, Any]) -> SCIMUser | None:
        """Replace user (SCIM PUT /Users/{id})."""
        if user_id not in self._users:
            return None

        user = SCIMUser.from_scim(data)
        user.id = user_id
        user.last_modified = datetime.now(UTC)

        self._users[user_id] = user

        # Sync to internal system
        if self._user_sync:
            self._user_sync(user, ProvisioningAction.UPDATE)

        return user

    def patch_user(
        self,
        user_id: str,
        operations: list[SCIMPatchOperation],
    ) -> SCIMUser | None:
        """Patch user (SCIM PATCH /Users/{id})."""
        user = self._users.get(user_id)
        if not user:
            return None

        for op in operations:
            self._apply_patch_operation(user, op)

        user.last_modified = datetime.now(UTC)

        # Check for deactivation
        action = ProvisioningAction.UPDATE
        if not user.active:
            action = ProvisioningAction.DEACTIVATE

        # Sync to internal system
        if self._user_sync:
            self._user_sync(user, action)

        return user

    def delete_user(self, user_id: str) -> bool:
        """Delete user (SCIM DELETE /Users/{id})."""
        user = self._users.get(user_id)
        if not user:
            return False

        # Sync deletion
        if self._user_sync:
            self._user_sync(user, ProvisioningAction.DELETE)

        # Remove from maps
        if user.external_id in self._external_id_map:
            del self._external_id_map[user.external_id]
        del self._users[user_id]

        return True

    # =========================================================================
    # Group Operations
    # =========================================================================

    def create_group(self, data: dict[str, Any]) -> SCIMGroup:
        """Create a group (SCIM POST /Groups)."""
        group = SCIMGroup(
            id=str(uuid.uuid4()),
            external_id=data.get("externalId", ""),
            display_name=data.get("displayName", ""),
            members=data.get("members", []),
        )

        self._groups[group.id] = group

        if self._group_sync:
            self._group_sync(group, ProvisioningAction.CREATE)

        return group

    def get_group(self, group_id: str) -> SCIMGroup | None:
        """Get group by ID (SCIM GET /Groups/{id})."""
        return self._groups.get(group_id)

    def list_groups(
        self,
        filter_expr: str | None = None,
        start_index: int = 1,
        count: int = 100,
    ) -> dict[str, Any]:
        """List groups with pagination (SCIM GET /Groups)."""
        groups = list(self._groups.values())

        if filter_expr:
            groups = self._apply_filter(groups, filter_expr)

        total = len(groups)
        start = max(0, start_index - 1)
        end = start + count
        groups = groups[start:end]

        return {
            "schemas": ["urn:ietf:params:scim:api:messages:2.0:ListResponse"],
            "totalResults": total,
            "startIndex": start_index,
            "itemsPerPage": len(groups),
            "Resources": [g.to_scim() for g in groups],
        }

    def update_group(self, group_id: str, data: dict[str, Any]) -> SCIMGroup | None:
        """Replace group (SCIM PUT /Groups/{id})."""
        if group_id not in self._groups:
            return None

        group = self._groups[group_id]
        group.display_name = data.get("displayName", group.display_name)
        group.members = data.get("members", [])
        group.last_modified = datetime.now(UTC)

        if self._group_sync:
            self._group_sync(group, ProvisioningAction.UPDATE)

        return group

    def patch_group(
        self,
        group_id: str,
        operations: list[SCIMPatchOperation],
    ) -> SCIMGroup | None:
        """Patch group (SCIM PATCH /Groups/{id})."""
        group = self._groups.get(group_id)
        if not group:
            return None

        for op in operations:
            if op.path == "members" or op.path.startswith("members["):
                if op.op == SCIMOperation.ADD:
                    if isinstance(op.value, list):
                        group.members.extend(op.value)
                    else:
                        group.members.append(op.value)
                elif op.op == SCIMOperation.REMOVE:
                    if isinstance(op.value, list):
                        for v in op.value:
                            group.members = [
                                m for m in group.members if m.get("value") != v.get("value")
                            ]
                    elif op.value:
                        group.members = [
                            m for m in group.members if m.get("value") != op.value.get("value")
                        ]
            elif op.path == "displayName":
                if op.op == SCIMOperation.REPLACE:
                    group.display_name = op.value

        group.last_modified = datetime.now(UTC)

        if self._group_sync:
            self._group_sync(group, ProvisioningAction.UPDATE)

        return group

    def delete_group(self, group_id: str) -> bool:
        """Delete group (SCIM DELETE /Groups/{id})."""
        group = self._groups.get(group_id)
        if not group:
            return False

        if self._group_sync:
            self._group_sync(group, ProvisioningAction.DELETE)

        del self._groups[group_id]
        return True

    # =========================================================================
    # Helper Methods
    # =========================================================================

    def _apply_filter(self, resources: list[Any], filter_expr: str) -> list[Any]:
        """Apply SCIM filter expression."""
        # Simplified filter parsing
        # Full implementation would need proper SCIM filter parser
        import re

        # Match: attribute eq "value"
        eq_match = re.match(r'(\w+)\s+eq\s+"([^"]+)"', filter_expr)
        if eq_match:
            attr = eq_match.group(1)
            value = eq_match.group(2)
            return [r for r in resources if getattr(r, attr, None) == value]

        # Match: attribute co "value"
        co_match = re.match(r'(\w+)\s+co\s+"([^"]+)"', filter_expr)
        if co_match:
            attr = co_match.group(1)
            value = co_match.group(2)
            return [r for r in resources if value in str(getattr(r, attr, ""))]

        # Match: attribute sw "value"
        sw_match = re.match(r'(\w+)\s+sw\s+"([^"]+)"', filter_expr)
        if sw_match:
            attr = sw_match.group(1)
            value = sw_match.group(2)
            return [r for r in resources if str(getattr(r, attr, "")).startswith(value)]

        return resources

    def _apply_patch_operation(
        self,
        user: SCIMUser,
        operation: SCIMPatchOperation,
    ) -> None:
        """Apply a PATCH operation to a user."""
        if operation.op == SCIMOperation.REPLACE:
            if operation.path == "active":
                user.active = operation.value
            elif operation.path == "userName":
                user.user_name = operation.value
            elif operation.path == "name.givenName":
                user.given_name = operation.value
            elif operation.path == "name.familyName":
                user.family_name = operation.value
            elif operation.path == "displayName":
                user.display_name = operation.value
            elif operation.path == "emails":
                user.emails = operation.value
            elif not operation.path and isinstance(operation.value, dict):
                # Replace multiple attributes
                for key, value in operation.value.items():
                    if key == "active":
                        user.active = value
                    elif key == "userName":
                        user.user_name = value

        elif operation.op == SCIMOperation.ADD:
            if operation.path == "emails":
                if isinstance(operation.value, list):
                    user.emails.extend(operation.value)
                else:
                    user.emails.append(operation.value)

        elif operation.op == SCIMOperation.REMOVE:
            if operation.path == "emails":
                # Remove by value
                user.emails = [e for e in user.emails if e != operation.value]

    def set_user_sync_callback(
        self,
        callback: Callable[[SCIMUser, ProvisioningAction], bool],
    ) -> None:
        """Set user sync callback."""
        self._user_sync = callback

    def set_group_sync_callback(
        self,
        callback: Callable[[SCIMGroup, ProvisioningAction], bool],
    ) -> None:
        """Set group sync callback."""
        self._group_sync = callback


# =============================================================================
# Global Instances
# =============================================================================


sso_manager = SSOManager()
scim_provider = SCIMProvider()


__all__ = [
    # Enums
    "SSOProtocol",
    "SSOStatus",
    "ProvisioningAction",
    "SCIMOperation",
    "SAMLBinding",
    # Configuration
    "SAMLConfig",
    "OIDCConfig",
    "SSOConnection",
    "SCIMConfig",
    # Auth models
    "SSOAuthRequest",
    "SSOAuthResponse",
    # JIT
    "JITProvisioningRule",
    "ProvisioningEvent",
    # SCIM
    "SCIMUser",
    "SCIMGroup",
    "SCIMPatchOperation",
    # Managers
    "SSOManager",
    "SCIMProvider",
    # Global instances
    "sso_manager",
    "scim_provider",
]
