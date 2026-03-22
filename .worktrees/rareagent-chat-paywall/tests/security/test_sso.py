# SPDX-License-Identifier: MIT
"""Tests for Enterprise SSO module."""

from datetime import UTC, datetime

from jiraflow.security.sso import (
    # JIT
    JITProvisioningRule,
    OIDCConfig,
    ProvisioningAction,
    SAMLBinding,
    # Configuration
    SAMLConfig,
    SCIMConfig,
    SCIMGroup,
    SCIMOperation,
    SCIMPatchOperation,
    SCIMProvider,
    SCIMUser,
    # Auth models
    SSOAuthRequest,
    SSOAuthResponse,
    SSOConnection,
    # Managers
    SSOManager,
    # Enums
    SSOProtocol,
    SSOStatus,
)


class TestSSOProtocol:
    """Tests for SSOProtocol enum."""

    def test_protocols_exist(self):
        """Test all protocols are defined."""
        assert SSOProtocol.SAML_2_0.value == "saml_2_0"
        assert SSOProtocol.OIDC.value == "oidc"
        assert SSOProtocol.OAUTH2.value == "oauth2"
        assert SSOProtocol.LDAP.value == "ldap"


class TestSSOStatus:
    """Tests for SSOStatus enum."""

    def test_statuses_exist(self):
        """Test all statuses are defined."""
        assert SSOStatus.ACTIVE.value == "active"
        assert SSOStatus.INACTIVE.value == "inactive"
        assert SSOStatus.PENDING.value == "pending"
        assert SSOStatus.FAILED.value == "failed"


class TestSAMLConfig:
    """Tests for SAMLConfig."""

    def test_create_saml_config(self):
        """Test creating SAML configuration."""
        config = SAMLConfig(
            idp_entity_id="https://idp.example.com",
            idp_sso_url="https://idp.example.com/sso",
            idp_certificate="CERT_DATA",
        )

        assert config.idp_entity_id == "https://idp.example.com"
        assert config.sign_requests is True
        assert config.sso_binding == SAMLBinding.HTTP_POST

    def test_saml_config_defaults(self):
        """Test SAML config default values."""
        config = SAMLConfig(
            idp_entity_id="https://idp.example.com",
            idp_sso_url="https://idp.example.com/sso",
        )

        assert config.want_signed_response is True
        assert config.want_signed_assertions is True
        assert config.encrypt_assertions is False
        assert "email" in config.attribute_mapping


class TestOIDCConfig:
    """Tests for OIDCConfig."""

    def test_create_oidc_config(self):
        """Test creating OIDC configuration."""
        config = OIDCConfig(
            issuer="https://auth.example.com",
            authorization_endpoint="https://auth.example.com/authorize",
            token_endpoint="https://auth.example.com/token",
            userinfo_endpoint="https://auth.example.com/userinfo",
            jwks_uri="https://auth.example.com/.well-known/jwks.json",
            client_id="client123",
            client_secret="secret456",
        )

        assert config.issuer == "https://auth.example.com"
        assert config.client_id == "client123"
        assert config.use_pkce is True

    def test_oidc_config_scopes(self):
        """Test OIDC config default scopes."""
        config = OIDCConfig(
            issuer="https://auth.example.com",
            authorization_endpoint="",
            token_endpoint="",
            userinfo_endpoint="",
            jwks_uri="",
        )

        assert "openid" in config.scopes
        assert "profile" in config.scopes
        assert "email" in config.scopes


class TestSSOConnection:
    """Tests for SSOConnection."""

    def test_create_connection(self):
        """Test creating an SSO connection."""
        conn = SSOConnection(
            id="conn-1",
            organization_id="org-1",
            name="Okta SSO",
            protocol=SSOProtocol.OIDC,
        )

        assert conn.id == "conn-1"
        assert conn.status == SSOStatus.PENDING
        assert conn.jit_provisioning_enabled is True

    def test_connection_to_dict(self):
        """Test connection serialization."""
        conn = SSOConnection(
            id="conn-1",
            organization_id="org-1",
            name="Okta",
            protocol=SSOProtocol.SAML_2_0,
            status=SSOStatus.ACTIVE,
            email_domain="example.com",
        )

        data = conn.to_dict()

        assert data["id"] == "conn-1"
        assert data["protocol"] == "saml_2_0"
        assert data["status"] == "active"
        assert data["emailDomain"] == "example.com"


class TestSSOAuthRequest:
    """Tests for SSOAuthRequest."""

    def test_create_auth_request(self):
        """Test creating an auth request."""
        request = SSOAuthRequest(
            id="req-1",
            connection_id="conn-1",
            state="random_state",
            nonce="random_nonce",
        )

        assert request.id == "req-1"
        assert request.state == "random_state"
        assert request.expires_at > datetime.now(UTC)


class TestSSOAuthResponse:
    """Tests for SSOAuthResponse."""

    def test_successful_response(self):
        """Test successful auth response."""
        response = SSOAuthResponse(
            success=True,
            user_id="user-1",
            email="user@example.com",
            attributes={"first_name": "John"},
            groups=["developers"],
        )

        assert response.success is True
        assert response.error is None

    def test_failed_response(self):
        """Test failed auth response."""
        response = SSOAuthResponse(
            success=False,
            error="invalid_grant",
            error_description="The authorization code has expired",
        )

        assert response.success is False
        assert response.error == "invalid_grant"


class TestJITProvisioningRule:
    """Tests for JITProvisioningRule."""

    def test_create_rule(self):
        """Test creating a JIT provisioning rule."""
        rule = JITProvisioningRule(
            id="rule-1",
            connection_id="conn-1",
            name="Developer Rule",
            priority=10,
            conditions=[{"attribute": "groups", "operator": "contains", "value": "developers"}],
            assign_roles=["developer"],
            assign_groups=["engineering"],
        )

        assert rule.id == "rule-1"
        assert rule.priority == 10
        assert len(rule.conditions) == 1


class TestSCIMUser:
    """Tests for SCIMUser."""

    def test_create_user(self):
        """Test creating a SCIM user."""
        user = SCIMUser(
            id="user-1",
            external_id="ext-user-1",
            user_name="jdoe@example.com",
            given_name="John",
            family_name="Doe",
            display_name="John Doe",
            emails=[{"value": "jdoe@example.com", "primary": True}],
        )

        assert user.id == "user-1"
        assert user.active is True
        assert user.user_name == "jdoe@example.com"

    def test_user_to_scim(self):
        """Test SCIM user serialization."""
        user = SCIMUser(
            id="user-1",
            external_id="ext-1",
            user_name="jdoe@example.com",
            given_name="John",
            family_name="Doe",
        )

        scim = user.to_scim()

        assert "schemas" in scim
        assert "urn:ietf:params:scim:schemas:core:2.0:User" in scim["schemas"]
        assert scim["id"] == "user-1"
        assert scim["userName"] == "jdoe@example.com"
        assert scim["name"]["givenName"] == "John"

    def test_user_from_scim(self):
        """Test SCIM user deserialization."""
        data = {
            "externalId": "ext-1",
            "userName": "jdoe@example.com",
            "active": True,
            "name": {
                "givenName": "John",
                "familyName": "Doe",
            },
            "displayName": "John Doe",
            "emails": [{"value": "jdoe@example.com", "primary": True}],
        }

        user = SCIMUser.from_scim(data)

        assert user.external_id == "ext-1"
        assert user.user_name == "jdoe@example.com"
        assert user.given_name == "John"
        assert user.family_name == "Doe"


class TestSCIMGroup:
    """Tests for SCIMGroup."""

    def test_create_group(self):
        """Test creating a SCIM group."""
        group = SCIMGroup(
            id="group-1",
            external_id="ext-group-1",
            display_name="Developers",
            members=[
                {"value": "user-1", "display": "John Doe"},
                {"value": "user-2", "display": "Jane Doe"},
            ],
        )

        assert group.id == "group-1"
        assert group.display_name == "Developers"
        assert len(group.members) == 2

    def test_group_to_scim(self):
        """Test SCIM group serialization."""
        group = SCIMGroup(
            id="group-1",
            external_id="ext-1",
            display_name="Engineering",
        )

        scim = group.to_scim()

        assert "schemas" in scim
        assert scim["displayName"] == "Engineering"
        assert "meta" in scim


class TestSCIMPatchOperation:
    """Tests for SCIMPatchOperation."""

    def test_create_patch_operation(self):
        """Test creating a PATCH operation."""
        op = SCIMPatchOperation(
            op=SCIMOperation.REPLACE,
            path="active",
            value=False,
        )

        assert op.op == SCIMOperation.REPLACE
        assert op.path == "active"
        assert op.value is False


class TestSSOManager:
    """Tests for SSOManager."""

    def test_create_manager(self):
        """Test creating an SSO manager."""
        manager = SSOManager()

        assert manager is not None

    def test_register_connection(self):
        """Test registering a connection."""
        manager = SSOManager()
        conn = SSOConnection(
            id="conn-1",
            organization_id="org-1",
            name="Test SSO",
            protocol=SSOProtocol.OIDC,
        )

        result = manager.register_connection(conn)

        assert result.id == "conn-1"
        assert manager.get_connection("conn-1") is not None

    def test_get_connection_by_domain(self):
        """Test getting connection by email domain."""
        manager = SSOManager()
        conn = SSOConnection(
            id="conn-1",
            organization_id="org-1",
            name="Test",
            protocol=SSOProtocol.OIDC,
            email_domain="example.com",
            allowed_domains=["example.org"],
        )
        manager.register_connection(conn)

        # By email_domain
        result = manager.get_connection_by_domain("example.com")
        assert result is not None
        assert result.id == "conn-1"

        # By allowed_domains
        result = manager.get_connection_by_domain("example.org")
        assert result is not None

        # Not found
        result = manager.get_connection_by_domain("other.com")
        assert result is None

    def test_list_connections(self):
        """Test listing connections."""
        manager = SSOManager()
        manager.register_connection(
            SSOConnection(
                id="c1",
                organization_id="org-1",
                name="C1",
                protocol=SSOProtocol.OIDC,
                status=SSOStatus.ACTIVE,
            )
        )
        manager.register_connection(
            SSOConnection(
                id="c2",
                organization_id="org-1",
                name="C2",
                protocol=SSOProtocol.SAML_2_0,
                status=SSOStatus.PENDING,
            )
        )
        manager.register_connection(
            SSOConnection(
                id="c3",
                organization_id="org-2",
                name="C3",
                protocol=SSOProtocol.OIDC,
                status=SSOStatus.ACTIVE,
            )
        )

        all_conns = manager.list_connections()
        assert len(all_conns) == 3

        org1_conns = manager.list_connections(organization_id="org-1")
        assert len(org1_conns) == 2

        active_conns = manager.list_connections(status=SSOStatus.ACTIVE)
        assert len(active_conns) == 2

    def test_create_saml_auth_request(self):
        """Test creating SAML auth request."""
        manager = SSOManager()
        conn = SSOConnection(
            id="conn-1",
            organization_id="org-1",
            name="SAML SSO",
            protocol=SSOProtocol.SAML_2_0,
            saml_config=SAMLConfig(
                idp_entity_id="https://idp.example.com",
                idp_sso_url="https://idp.example.com/sso",
                sp_entity_id="https://app.example.com",
                sp_acs_url="https://app.example.com/acs",
            ),
        )
        manager.register_connection(conn)

        result = manager.create_saml_auth_request("conn-1")

        assert result[0] is not None  # URL
        assert result[1] is not None  # Auth request
        assert "SAMLRequest" in result[0]

    def test_create_saml_auth_request_invalid(self):
        """Test creating SAML auth request for invalid connection."""
        manager = SSOManager()

        result = manager.create_saml_auth_request("nonexistent")

        assert result[0] is None
        assert "Invalid" in result[1]

    def test_create_oidc_auth_request(self):
        """Test creating OIDC auth request."""
        manager = SSOManager()
        conn = SSOConnection(
            id="conn-1",
            organization_id="org-1",
            name="OIDC SSO",
            protocol=SSOProtocol.OIDC,
            oidc_config=OIDCConfig(
                issuer="https://auth.example.com",
                authorization_endpoint="https://auth.example.com/authorize",
                token_endpoint="https://auth.example.com/token",
                userinfo_endpoint="https://auth.example.com/userinfo",
                jwks_uri="https://auth.example.com/jwks",
                client_id="client123",
                client_secret="secret",
                redirect_uri="https://app.example.com/callback",
            ),
        )
        manager.register_connection(conn)

        result = manager.create_oidc_auth_request("conn-1")

        assert result[0] is not None  # URL
        assert result[1] is not None  # Auth request
        assert "client_id=client123" in result[0]
        assert "state=" in result[0]

    def test_add_jit_rule(self):
        """Test adding JIT provisioning rule."""
        manager = SSOManager()
        rule = JITProvisioningRule(
            id="rule-1",
            connection_id="conn-1",
            name="Admin Rule",
            priority=100,
            conditions=[{"attribute": "groups", "operator": "contains", "value": "admins"}],
            assign_roles=["admin"],
        )

        manager.add_jit_rule(rule)

        # Rules should be sorted by priority
        assert len(manager._jit_rules.get("conn-1", [])) == 1

    def test_set_user_provisioner(self):
        """Test setting user provisioner callback."""
        manager = SSOManager()

        def mock_provisioner(attrs, action):
            return "user-123"

        manager.set_user_provisioner(mock_provisioner)

        assert manager._user_provisioner is not None


class TestSCIMProvider:
    """Tests for SCIMProvider."""

    def test_create_provider(self):
        """Test creating SCIM provider."""
        provider = SCIMProvider()

        assert provider is not None

    def test_configure_scim(self):
        """Test configuring SCIM."""
        provider = SCIMProvider()
        config = SCIMConfig(
            connection_id="conn-1",
            enabled=True,
            base_url="https://app.example.com/scim",
        )

        provider.configure(config)

        assert "conn-1" in provider._configs

    def test_generate_bearer_token(self):
        """Test generating bearer token."""
        provider = SCIMProvider()
        provider.configure(
            SCIMConfig(
                connection_id="conn-1",
                enabled=True,
            )
        )

        token = provider.generate_bearer_token("conn-1")

        assert len(token) > 20
        assert provider._configs["conn-1"].bearer_token == token

    def test_create_user(self):
        """Test SCIM user creation."""
        provider = SCIMProvider()

        user = provider.create_user(
            {
                "externalId": "ext-1",
                "userName": "jdoe@example.com",
                "name": {"givenName": "John", "familyName": "Doe"},
                "emails": [{"value": "jdoe@example.com", "primary": True}],
            }
        )

        assert user.id is not None
        assert user.user_name == "jdoe@example.com"
        assert provider.get_user(user.id) is not None

    def test_get_user_by_external_id(self):
        """Test getting user by external ID."""
        provider = SCIMProvider()
        provider.create_user(
            {
                "externalId": "ext-user-1",
                "userName": "jdoe@example.com",
            }
        )

        user = provider.get_user_by_external_id("ext-user-1")

        assert user is not None
        assert user.user_name == "jdoe@example.com"

    def test_list_users(self):
        """Test listing users."""
        provider = SCIMProvider()
        provider.create_user({"externalId": "e1", "userName": "user1@example.com"})
        provider.create_user({"externalId": "e2", "userName": "user2@example.com"})
        provider.create_user({"externalId": "e3", "userName": "admin@example.com"})

        result = provider.list_users()

        assert result["totalResults"] == 3
        assert len(result["Resources"]) == 3

    def test_list_users_with_filter(self):
        """Test listing users with filter."""
        provider = SCIMProvider()
        provider.create_user({"externalId": "e1", "userName": "user1@example.com"})
        provider.create_user({"externalId": "e2", "userName": "admin@example.com"})

        result = provider.list_users(filter_expr='user_name eq "admin@example.com"')

        assert result["totalResults"] == 1
        assert result["Resources"][0]["userName"] == "admin@example.com"

    def test_list_users_pagination(self):
        """Test users pagination."""
        provider = SCIMProvider()
        for i in range(10):
            provider.create_user({"externalId": f"e{i}", "userName": f"user{i}@example.com"})

        result = provider.list_users(start_index=3, count=3)

        assert result["totalResults"] == 10
        assert result["startIndex"] == 3
        assert result["itemsPerPage"] == 3

    def test_update_user(self):
        """Test updating user."""
        provider = SCIMProvider()
        user = provider.create_user(
            {
                "externalId": "e1",
                "userName": "old@example.com",
                "name": {"givenName": "Old", "familyName": "Name"},
            }
        )

        updated = provider.update_user(
            user.id,
            {
                "userName": "new@example.com",
                "name": {"givenName": "New", "familyName": "Name"},
            },
        )

        assert updated is not None
        assert updated.user_name == "new@example.com"
        assert updated.given_name == "New"

    def test_patch_user(self):
        """Test patching user."""
        provider = SCIMProvider()
        user = provider.create_user(
            {
                "externalId": "e1",
                "userName": "user@example.com",
                "active": True,
            }
        )

        patched = provider.patch_user(
            user.id, [SCIMPatchOperation(op=SCIMOperation.REPLACE, path="active", value=False)]
        )

        assert patched is not None
        assert patched.active is False

    def test_delete_user(self):
        """Test deleting user."""
        provider = SCIMProvider()
        user = provider.create_user(
            {
                "externalId": "e1",
                "userName": "user@example.com",
            }
        )

        deleted = provider.delete_user(user.id)

        assert deleted is True
        assert provider.get_user(user.id) is None

    def test_create_group(self):
        """Test SCIM group creation."""
        provider = SCIMProvider()

        group = provider.create_group(
            {
                "externalId": "ext-group-1",
                "displayName": "Engineering",
                "members": [],
            }
        )

        assert group.id is not None
        assert group.display_name == "Engineering"
        assert provider.get_group(group.id) is not None

    def test_list_groups(self):
        """Test listing groups."""
        provider = SCIMProvider()
        provider.create_group({"externalId": "g1", "displayName": "Group 1"})
        provider.create_group({"externalId": "g2", "displayName": "Group 2"})

        result = provider.list_groups()

        assert result["totalResults"] == 2

    def test_update_group(self):
        """Test updating group."""
        provider = SCIMProvider()
        group = provider.create_group(
            {
                "externalId": "g1",
                "displayName": "Old Name",
            }
        )

        updated = provider.update_group(
            group.id,
            {
                "displayName": "New Name",
                "members": [{"value": "user-1"}],
            },
        )

        assert updated is not None
        assert updated.display_name == "New Name"
        assert len(updated.members) == 1

    def test_patch_group_add_members(self):
        """Test patching group to add members."""
        provider = SCIMProvider()
        group = provider.create_group(
            {
                "externalId": "g1",
                "displayName": "Team",
                "members": [],
            }
        )

        patched = provider.patch_group(
            group.id,
            [
                SCIMPatchOperation(
                    op=SCIMOperation.ADD,
                    path="members",
                    value=[{"value": "user-1"}, {"value": "user-2"}],
                )
            ],
        )

        assert patched is not None
        assert len(patched.members) == 2

    def test_patch_group_remove_members(self):
        """Test patching group to remove members."""
        provider = SCIMProvider()
        group = provider.create_group(
            {
                "externalId": "g1",
                "displayName": "Team",
                "members": [{"value": "user-1"}, {"value": "user-2"}],
            }
        )

        patched = provider.patch_group(
            group.id,
            [
                SCIMPatchOperation(
                    op=SCIMOperation.REMOVE, path="members", value=[{"value": "user-1"}]
                )
            ],
        )

        assert patched is not None
        assert len(patched.members) == 1

    def test_delete_group(self):
        """Test deleting group."""
        provider = SCIMProvider()
        group = provider.create_group(
            {
                "externalId": "g1",
                "displayName": "To Delete",
            }
        )

        deleted = provider.delete_group(group.id)

        assert deleted is True
        assert provider.get_group(group.id) is None

    def test_set_sync_callbacks(self):
        """Test setting sync callbacks."""
        provider = SCIMProvider()
        user_syncs = []
        group_syncs = []

        def user_sync(user, action):
            user_syncs.append((user.id, action))
            return True

        def group_sync(group, action):
            group_syncs.append((group.id, action))
            return True

        provider.set_user_sync_callback(user_sync)
        provider.set_group_sync_callback(group_sync)

        # Create should trigger sync
        user = provider.create_user({"userName": "test@example.com"})
        group = provider.create_group({"displayName": "Test"})

        assert len(user_syncs) == 1
        assert user_syncs[0][1] == ProvisioningAction.CREATE
        assert len(group_syncs) == 1
        assert group_syncs[0][1] == ProvisioningAction.CREATE


class TestJITConditionEvaluation:
    """Tests for JIT condition evaluation."""

    def test_evaluate_equals_condition(self):
        """Test equals condition."""
        manager = SSOManager()
        conditions = [{"attribute": "email_domain", "operator": "equals", "value": "example.com"}]

        assert manager._evaluate_jit_conditions(conditions, {"email_domain": "example.com"}) is True
        assert manager._evaluate_jit_conditions(conditions, {"email_domain": "other.com"}) is False

    def test_evaluate_contains_condition_list(self):
        """Test contains condition with list attribute."""
        manager = SSOManager()
        conditions = [{"attribute": "groups", "operator": "contains", "value": "admins"}]

        assert manager._evaluate_jit_conditions(conditions, {"groups": ["users", "admins"]}) is True
        assert manager._evaluate_jit_conditions(conditions, {"groups": ["users"]}) is False

    def test_evaluate_contains_condition_string(self):
        """Test contains condition with string attribute."""
        manager = SSOManager()
        conditions = [{"attribute": "email", "operator": "contains", "value": "@admin"}]

        assert manager._evaluate_jit_conditions(conditions, {"email": "user@admin.com"}) is True
        assert manager._evaluate_jit_conditions(conditions, {"email": "user@example.com"}) is False

    def test_evaluate_starts_with_condition(self):
        """Test starts_with condition."""
        manager = SSOManager()
        conditions = [{"attribute": "department", "operator": "starts_with", "value": "Eng"}]

        assert manager._evaluate_jit_conditions(conditions, {"department": "Engineering"}) is True
        assert manager._evaluate_jit_conditions(conditions, {"department": "Marketing"}) is False

    def test_evaluate_empty_conditions(self):
        """Test empty conditions always match."""
        manager = SSOManager()

        assert manager._evaluate_jit_conditions([], {}) is True
        assert manager._evaluate_jit_conditions([], {"any": "data"}) is True

    def test_evaluate_multiple_conditions(self):
        """Test multiple conditions (all must match)."""
        manager = SSOManager()
        conditions = [
            {"attribute": "department", "operator": "equals", "value": "Engineering"},
            {"attribute": "level", "operator": "equals", "value": "Senior"},
        ]

        assert (
            manager._evaluate_jit_conditions(
                conditions, {"department": "Engineering", "level": "Senior"}
            )
            is True
        )
        assert (
            manager._evaluate_jit_conditions(
                conditions, {"department": "Engineering", "level": "Junior"}
            )
            is False
        )
