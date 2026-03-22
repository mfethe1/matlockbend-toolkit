# SPDX-License-Identifier: MIT
"""Tests for SSO and SCIM API routes."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from jiraflow.auth.dependencies import AuthContext, get_auth_context
from jiraflow.auth.models import Organization, PlanTier, User
from jiraflow.billing.premium import FeatureCheckResult, PremiumFeature, RequirePremiumFeature
from jiraflow.security.sso import scim_provider, sso_manager


async def mock_auth_context():
    """Mock auth context with Team plan for SSO access."""
    from uuid import uuid4

    org = Organization(
        id=uuid4(),
        name="Test Org",
        slug="test-org",
        plan=PlanTier.TEAM,
    )
    user = User(
        id=uuid4(),
        email="test@example.com",
        organization_ids=[str(org.id)],
    )
    return AuthContext(user=user, organization=org)


@pytest.fixture
def app():
    """Create test application with mocked auth context."""
    from jiraflow.api.routes.sso import router, scim_router

    app = FastAPI()
    app.include_router(router)
    app.include_router(scim_router)
    app.dependency_overrides[get_auth_context] = mock_auth_context
    return app


@pytest.fixture
def client(app):
    """Create test client."""
    return TestClient(app)


@pytest.fixture(autouse=True)
def clear_state():
    """Clear SSO state before each test."""
    sso_manager._connections.clear()
    sso_manager._auth_requests.clear()
    sso_manager._jit_rules.clear()
    scim_provider._users.clear()
    scim_provider._groups.clear()
    scim_provider._external_id_map.clear()
    yield


class TestSSOConnections:
    """Tests for SSO connection management."""

    def test_list_connections_empty(self, client):
        """Test listing connections when none exist."""
        response = client.get("/sso/connections?organization_id=org-1")

        assert response.status_code == 200
        assert response.json() == []

    def test_create_oidc_connection(self, client):
        """Test creating an OIDC connection."""
        response = client.post(
            "/sso/connections?organization_id=org-1",
            json={
                "name": "Okta SSO",
                "protocol": "oidc",
                "email_domain": "example.com",
                "jit_provisioning_enabled": True,
                "default_role": "member",
                "oidc_config": {
                    "issuer": "https://auth.example.com",
                    "authorization_endpoint": "https://auth.example.com/authorize",
                    "token_endpoint": "https://auth.example.com/token",
                    "userinfo_endpoint": "https://auth.example.com/userinfo",
                    "jwks_uri": "https://auth.example.com/jwks",
                    "client_id": "client123",
                    "client_secret": "secret456",
                },
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Okta SSO"
        assert data["protocol"] == "oidc"
        assert "id" in data

    def test_create_saml_connection(self, client):
        """Test creating a SAML connection."""
        response = client.post(
            "/sso/connections?organization_id=org-1",
            json={
                "name": "SAML SSO",
                "protocol": "saml_2_0",
                "email_domain": "company.com",
                "saml_config": {
                    "idp_entity_id": "https://idp.company.com",
                    "idp_sso_url": "https://idp.company.com/sso",
                    "idp_certificate": "CERT_DATA",
                },
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["protocol"] == "saml_2_0"

    def test_get_connection(self, client):
        """Test getting a connection by ID."""
        # Create connection
        create_response = client.post(
            "/sso/connections?organization_id=org-1",
            json={
                "name": "Test SSO",
                "protocol": "oidc",
                "email_domain": "test.com",
                "oidc_config": {
                    "issuer": "https://auth.test.com",
                    "authorization_endpoint": "https://auth.test.com/authorize",
                    "token_endpoint": "https://auth.test.com/token",
                    "userinfo_endpoint": "https://auth.test.com/userinfo",
                    "jwks_uri": "https://auth.test.com/jwks",
                    "client_id": "client",
                    "client_secret": "secret",
                },
            },
        )
        connection_id = create_response.json()["id"]

        response = client.get(f"/sso/connections/{connection_id}")

        assert response.status_code == 200
        assert response.json()["id"] == connection_id

    def test_get_connection_not_found(self, client):
        """Test getting nonexistent connection."""
        response = client.get("/sso/connections/nonexistent")

        assert response.status_code == 404

    def test_delete_connection(self, client):
        """Test deleting a connection."""
        # Create connection
        create_response = client.post(
            "/sso/connections?organization_id=org-1",
            json={
                "name": "To Delete",
                "protocol": "oidc",
                "email_domain": "delete.com",
                "oidc_config": {
                    "issuer": "https://auth.delete.com",
                    "authorization_endpoint": "https://auth.delete.com/authorize",
                    "token_endpoint": "https://auth.delete.com/token",
                    "userinfo_endpoint": "https://auth.delete.com/userinfo",
                    "jwks_uri": "https://auth.delete.com/jwks",
                    "client_id": "client",
                    "client_secret": "secret",
                },
            },
        )
        connection_id = create_response.json()["id"]

        response = client.delete(f"/sso/connections/{connection_id}")

        assert response.status_code == 204

    def test_list_connections_with_filter(self, client):
        """Test listing connections with status filter."""
        # Create active connection
        client.post(
            "/sso/connections?organization_id=org-1",
            json={
                "name": "Active SSO",
                "protocol": "oidc",
                "email_domain": "active.com",
                "oidc_config": {
                    "issuer": "https://auth.active.com",
                    "authorization_endpoint": "https://auth.active.com/authorize",
                    "token_endpoint": "https://auth.active.com/token",
                    "userinfo_endpoint": "https://auth.active.com/userinfo",
                    "jwks_uri": "https://auth.active.com/jwks",
                    "client_id": "client",
                    "client_secret": "secret",
                },
            },
        )

        response = client.get("/sso/connections?organization_id=org-1&status=pending")

        assert response.status_code == 200


class TestSSOAuthFlows:
    """Tests for SSO authentication flows."""

    def test_initiate_oidc_login(self, client):
        """Test initiating OIDC login."""
        # Create OIDC connection
        create_response = client.post(
            "/sso/connections?organization_id=org-1",
            json={
                "name": "OIDC",
                "protocol": "oidc",
                "email_domain": "oidc.com",
                "oidc_config": {
                    "issuer": "https://auth.oidc.com",
                    "authorization_endpoint": "https://auth.oidc.com/authorize",
                    "token_endpoint": "https://auth.oidc.com/token",
                    "userinfo_endpoint": "https://auth.oidc.com/userinfo",
                    "jwks_uri": "https://auth.oidc.com/jwks",
                    "client_id": "client123",
                    "client_secret": "secret456",
                },
            },
        )
        connection_id = create_response.json()["id"]

        response = client.get(f"/sso/auth/{connection_id}/login")

        assert response.status_code == 200
        data = response.json()
        assert "redirect_url" in data
        assert "state" in data
        assert "client_id=client123" in data["redirect_url"]

    def test_initiate_saml_login(self, client):
        """Test initiating SAML login."""
        # Create SAML connection
        create_response = client.post(
            "/sso/connections?organization_id=org-1",
            json={
                "name": "SAML",
                "protocol": "saml_2_0",
                "email_domain": "saml.com",
                "saml_config": {
                    "idp_entity_id": "https://idp.saml.com",
                    "idp_sso_url": "https://idp.saml.com/sso",
                    "idp_certificate": "CERT",
                },
            },
        )
        connection_id = create_response.json()["id"]

        response = client.get(f"/sso/auth/{connection_id}/login")

        assert response.status_code == 200
        data = response.json()
        assert "redirect_url" in data
        assert "SAMLRequest" in data["redirect_url"]

    def test_initiate_login_not_found(self, client):
        """Test initiating login for nonexistent connection."""
        response = client.get("/sso/auth/nonexistent/login")

        assert response.status_code == 404


class TestJITRules:
    """Tests for JIT provisioning rules."""

    def test_list_jit_rules_empty(self, client):
        """Test listing JIT rules when none exist."""
        response = client.get("/sso/connections/conn-1/jit-rules")

        assert response.status_code == 200
        assert response.json() == []

    def test_create_jit_rule(self, client):
        """Test creating a JIT provisioning rule."""
        # Create connection first
        create_response = client.post(
            "/sso/connections?organization_id=org-1",
            json={
                "name": "JIT Test",
                "protocol": "oidc",
                "email_domain": "jit.com",
                "oidc_config": {
                    "issuer": "https://auth.jit.com",
                    "authorization_endpoint": "https://auth.jit.com/authorize",
                    "token_endpoint": "https://auth.jit.com/token",
                    "userinfo_endpoint": "https://auth.jit.com/userinfo",
                    "jwks_uri": "https://auth.jit.com/jwks",
                    "client_id": "client",
                    "client_secret": "secret",
                },
            },
        )
        connection_id = create_response.json()["id"]

        response = client.post(
            f"/sso/connections/{connection_id}/jit-rules",
            json={
                "name": "Admin Rule",
                "priority": 100,
                "conditions": [{"attribute": "groups", "operator": "contains", "value": "admins"}],
                "assign_roles": ["admin"],
                "assign_groups": ["administrators"],
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Admin Rule"
        assert data["priority"] == 100


class TestSCIMUsers:
    """Tests for SCIM user endpoints."""

    @pytest.fixture
    def auth_header(self):
        """Provide auth header for SCIM requests."""
        return {"Authorization": "Bearer test-token"}

    def test_list_users_empty(self, client, auth_header):
        """Test listing users when none exist."""
        response = client.get("/scim/v2/Users", headers=auth_header)

        assert response.status_code == 200
        data = response.json()
        assert data["totalResults"] == 0
        assert data["Resources"] == []

    def test_create_user(self, client, auth_header):
        """Test creating a SCIM user."""
        response = client.post(
            "/scim/v2/Users",
            headers=auth_header,
            json={
                "userName": "jdoe@example.com",
                "name": {
                    "givenName": "John",
                    "familyName": "Doe",
                },
                "emails": [{"value": "jdoe@example.com", "primary": True}],
                "active": True,
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["userName"] == "jdoe@example.com"
        assert "id" in data

    def test_get_user(self, client, auth_header):
        """Test getting a SCIM user."""
        # Create user
        create_response = client.post(
            "/scim/v2/Users",
            headers=auth_header,
            json={
                "userName": "test@example.com",
                "name": {"givenName": "Test", "familyName": "User"},
            },
        )
        user_id = create_response.json()["id"]

        response = client.get(f"/scim/v2/Users/{user_id}", headers=auth_header)

        assert response.status_code == 200
        assert response.json()["userName"] == "test@example.com"

    def test_get_user_not_found(self, client, auth_header):
        """Test getting nonexistent user."""
        response = client.get("/scim/v2/Users/nonexistent", headers=auth_header)

        assert response.status_code == 404

    def test_update_user(self, client, auth_header):
        """Test replacing a SCIM user."""
        # Create user
        create_response = client.post(
            "/scim/v2/Users",
            headers=auth_header,
            json={
                "userName": "original@example.com",
                "name": {"givenName": "Original", "familyName": "User"},
            },
        )
        user_id = create_response.json()["id"]

        response = client.put(
            f"/scim/v2/Users/{user_id}",
            headers=auth_header,
            json={
                "userName": "updated@example.com",
                "name": {"givenName": "Updated", "familyName": "User"},
            },
        )

        assert response.status_code == 200
        assert response.json()["userName"] == "updated@example.com"

    def test_patch_user(self, client, auth_header):
        """Test patching a SCIM user."""
        # Create user
        create_response = client.post(
            "/scim/v2/Users",
            headers=auth_header,
            json={
                "userName": "patch@example.com",
                "active": True,
            },
        )
        user_id = create_response.json()["id"]

        response = client.patch(
            f"/scim/v2/Users/{user_id}",
            headers=auth_header,
            json={
                "schemas": ["urn:ietf:params:scim:api:messages:2.0:PatchOp"],
                "Operations": [{"op": "replace", "path": "active", "value": False}],
            },
        )

        assert response.status_code == 200
        assert response.json()["active"] is False

    def test_delete_user(self, client, auth_header):
        """Test deleting a SCIM user."""
        # Create user
        create_response = client.post(
            "/scim/v2/Users",
            headers=auth_header,
            json={"userName": "delete@example.com"},
        )
        user_id = create_response.json()["id"]

        response = client.delete(f"/scim/v2/Users/{user_id}", headers=auth_header)

        assert response.status_code == 204

    def test_list_users_with_filter(self, client, auth_header):
        """Test listing users with filter."""
        # Create users
        client.post(
            "/scim/v2/Users",
            headers=auth_header,
            json={"userName": "admin@example.com"},
        )
        client.post(
            "/scim/v2/Users",
            headers=auth_header,
            json={"userName": "user@example.com"},
        )

        response = client.get(
            '/scim/v2/Users?filter=user_name eq "admin@example.com"',
            headers=auth_header,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["totalResults"] == 1

    def test_unauthorized_request(self, client):
        """Test request without auth header."""
        response = client.get("/scim/v2/Users")

        assert response.status_code == 422  # Missing header


class TestSCIMGroups:
    """Tests for SCIM group endpoints."""

    @pytest.fixture
    def auth_header(self):
        """Provide auth header for SCIM requests."""
        return {"Authorization": "Bearer test-token"}

    def test_list_groups_empty(self, client, auth_header):
        """Test listing groups when none exist."""
        response = client.get("/scim/v2/Groups", headers=auth_header)

        assert response.status_code == 200
        data = response.json()
        assert data["totalResults"] == 0

    def test_create_group(self, client, auth_header):
        """Test creating a SCIM group."""
        response = client.post(
            "/scim/v2/Groups",
            headers=auth_header,
            json={
                "displayName": "Engineering",
                "members": [],
            },
        )

        assert response.status_code == 201
        data = response.json()
        assert data["displayName"] == "Engineering"

    def test_get_group(self, client, auth_header):
        """Test getting a SCIM group."""
        # Create group
        create_response = client.post(
            "/scim/v2/Groups",
            headers=auth_header,
            json={"displayName": "Test Group"},
        )
        group_id = create_response.json()["id"]

        response = client.get(f"/scim/v2/Groups/{group_id}", headers=auth_header)

        assert response.status_code == 200
        assert response.json()["displayName"] == "Test Group"

    def test_patch_group_add_members(self, client, auth_header):
        """Test adding members to a group."""
        # Create group
        create_response = client.post(
            "/scim/v2/Groups",
            headers=auth_header,
            json={"displayName": "Team"},
        )
        group_id = create_response.json()["id"]

        response = client.patch(
            f"/scim/v2/Groups/{group_id}",
            headers=auth_header,
            json={
                "schemas": ["urn:ietf:params:scim:api:messages:2.0:PatchOp"],
                "Operations": [
                    {
                        "op": "add",
                        "path": "members",
                        "value": [{"value": "user-1"}, {"value": "user-2"}],
                    }
                ],
            },
        )

        assert response.status_code == 200
        assert len(response.json()["members"]) == 2

    def test_delete_group(self, client, auth_header):
        """Test deleting a SCIM group."""
        # Create group
        create_response = client.post(
            "/scim/v2/Groups",
            headers=auth_header,
            json={"displayName": "To Delete"},
        )
        group_id = create_response.json()["id"]

        response = client.delete(f"/scim/v2/Groups/{group_id}", headers=auth_header)

        assert response.status_code == 204


class TestSCIMMetaEndpoints:
    """Tests for SCIM metadata endpoints."""

    @pytest.fixture
    def auth_header(self):
        """Provide auth header for SCIM requests."""
        return {"Authorization": "Bearer test-token"}

    def test_service_provider_config(self, client):
        """Test SCIM service provider config endpoint."""
        response = client.get("/scim/v2/ServiceProviderConfig")

        assert response.status_code == 200
        data = response.json()
        assert "schemas" in data
        assert data["patch"]["supported"] is True
        assert data["filter"]["supported"] is True

    def test_resource_types(self, client):
        """Test SCIM resource types endpoint."""
        response = client.get("/scim/v2/ResourceTypes")

        assert response.status_code == 200
        data = response.json()
        assert data["totalResults"] == 2
        resource_names = [r["name"] for r in data["Resources"]]
        assert "User" in resource_names
        assert "Group" in resource_names

    def test_schemas(self, client):
        """Test SCIM schemas endpoint."""
        response = client.get("/scim/v2/Schemas")

        assert response.status_code == 200
        data = response.json()
        assert data["totalResults"] == 2
