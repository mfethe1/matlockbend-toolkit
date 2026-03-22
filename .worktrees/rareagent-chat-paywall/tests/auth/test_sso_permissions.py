"""
Tests for SSO user permissions.

These tests verify that users created via SSO callback have proper permissions
based on their organization membership role.

Critical Bug Fix Tests:
- SSO users with "owner" role should have all permissions
- SSO users should be able to access integration endpoints
- Permission lookup from database should work correctly

NOTE: These tests require a running test database. For live integration testing,
use the test_sso_permissions_live.py script instead.
"""

from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from httpx import AsyncClient

# Skip all tests in this module if test database is not available
pytestmark = pytest.mark.skipif(
    True,  # Skip by default - use test_sso_permissions_live.py for integration testing
    reason="Use test_sso_permissions_live.py for live integration testing",
)


class TestSSOUserPermissions:
    """Tests for SSO user permission assignment and verification."""

    @pytest.mark.asyncio
    async def test_sso_callback_creates_user_with_org(self, async_client: AsyncClient):
        """Test that SSO callback creates a user with organization."""
        email = f"test-sso-{uuid4().hex[:8]}@example.com"

        response = await async_client.post(
            "/api/v1/auth/sso/callback",
            json={
                "provider": "google",
                "email": email,
                "name": "Test SSO User",
            },
        )

        assert response.status_code == 200
        data = response.json()

        # Verify tokens returned
        assert "tokens" in data
        assert "access_token" in data["tokens"]
        assert "refresh_token" in data["tokens"]

        # Verify user created
        assert "user" in data
        assert data["user"]["email"] == email

        # Verify organization created
        assert "organization" in data
        assert data["organization"] is not None
        assert "id" in data["organization"]

    @pytest.mark.asyncio
    async def test_sso_user_can_access_jira_auth_url(self, async_client: AsyncClient):
        """Test that SSO user with owner role can access Jira auth URL endpoint."""
        # Create SSO user
        email = f"test-jira-{uuid4().hex[:8]}@example.com"

        sso_response = await async_client.post(
            "/api/v1/auth/sso/callback",
            json={
                "provider": "google",
                "email": email,
                "name": "Test Jira User",
            },
        )

        assert sso_response.status_code == 200
        data = sso_response.json()

        access_token = data["tokens"]["access_token"]
        org_id = data["organization"]["id"]

        # Now try to access the Jira auth URL endpoint
        jira_response = await async_client.get(
            "/api/v1/integrations/jira/auth-url",
            params={
                "org_id": org_id,
                "redirect_uri": "http://localhost:3000/callback",
            },
            headers={"Authorization": f"Bearer {access_token}"},
        )

        # This should succeed now that permissions are properly loaded
        assert jira_response.status_code == 200, (
            f"Expected 200, got {jira_response.status_code}: {jira_response.text}"
        )

        jira_data = jira_response.json()
        assert "url" in jira_data
        assert "state" in jira_data

    @pytest.mark.asyncio
    async def test_sso_user_can_access_github_auth_url(self, async_client: AsyncClient):
        """Test that SSO user with owner role can access GitHub auth URL endpoint."""
        # Create SSO user
        email = f"test-github-{uuid4().hex[:8]}@example.com"

        sso_response = await async_client.post(
            "/api/v1/auth/sso/callback",
            json={
                "provider": "google",
                "email": email,
                "name": "Test GitHub User",
            },
        )

        assert sso_response.status_code == 200
        data = sso_response.json()

        access_token = data["tokens"]["access_token"]
        org_id = data["organization"]["id"]

        # Now try to access the GitHub auth URL endpoint
        github_response = await async_client.get(
            "/api/v1/integrations/github/auth-url",
            params={
                "org_id": org_id,
                "redirect_uri": "http://localhost:3000/callback",
            },
            headers={"Authorization": f"Bearer {access_token}"},
        )

        # Should succeed with proper permissions
        assert github_response.status_code == 200, (
            f"Expected 200, got {github_response.status_code}: {github_response.text}"
        )

    @pytest.mark.asyncio
    async def test_existing_sso_user_retains_permissions(self, async_client: AsyncClient):
        """Test that existing SSO user keeps their organization and permissions."""
        email = f"test-existing-{uuid4().hex[:8]}@example.com"

        # First login creates user
        first_response = await async_client.post(
            "/api/v1/auth/sso/callback",
            json={
                "provider": "google",
                "email": email,
                "name": "Existing User",
            },
        )

        assert first_response.status_code == 200
        first_org_id = first_response.json()["organization"]["id"]

        # Second login returns same user
        second_response = await async_client.post(
            "/api/v1/auth/sso/callback",
            json={
                "provider": "google",
                "email": email,
                "name": "Existing User",
            },
        )

        assert second_response.status_code == 200
        second_data = second_response.json()

        # Organization should be the same
        assert second_data["organization"]["id"] == first_org_id

        # Permissions should still work
        access_token = second_data["tokens"]["access_token"]
        org_id = second_data["organization"]["id"]

        jira_response = await async_client.get(
            "/api/v1/integrations/jira/auth-url",
            params={
                "org_id": org_id,
                "redirect_uri": "http://localhost:3000/callback",
            },
            headers={"Authorization": f"Bearer {access_token}"},
        )

        assert jira_response.status_code == 200


class TestAuthContextPermissions:
    """Unit tests for AuthContext permission loading from database."""

    @pytest.mark.asyncio
    async def test_auth_context_loads_owner_permissions(self):
        """Test that get_auth_context loads all permissions for owner role."""
        from unittest.mock import MagicMock

        from fastapi import Request

        from jiraflow.auth.dependencies import get_auth_context
        from jiraflow.auth.jwt import TokenPayload
        from jiraflow.auth.models import Permission, User
        from jiraflow.core.database import db
        from jiraflow.core.models import OrganizationMembershipModel, OrganizationModel, UserModel

        # Create test data in database
        async with db.session() as session:
            # Create user
            user_id = uuid4()
            user = UserModel(
                id=user_id,
                email=f"test-ctx-{uuid4().hex[:8]}@example.com",
                full_name="Test Context User",
                is_active=True,
                email_verified=True,
            )
            session.add(user)

            # Create organization
            org_id = uuid4()
            org = OrganizationModel(
                id=org_id,
                name="Test Org",
                slug=f"test-org-{uuid4().hex[:8]}",
            )
            session.add(org)

            # Create membership with owner role
            membership = OrganizationMembershipModel(
                user_id=user_id,
                organization_id=org_id,
                role="owner",
                is_active=True,
            )
            session.add(membership)
            await session.commit()

            # Create token payload
            token = TokenPayload(
                sub=str(user_id),
                org_id=str(org_id),
                type="access",
                scopes=[],
                exp=datetime.now(UTC),
                iat=datetime.now(UTC),
            )

            # Create user model for auth context
            pydantic_user = User(
                id=user_id,
                email=user.email,
                full_name=user.full_name,
                email_verified=True,
                is_active=True,
                is_superuser=False,
                created_at=datetime.now(UTC),
                updated_at=datetime.now(UTC),
            )

            # Mock request
            mock_request = MagicMock(spec=Request)

            # Call get_auth_context directly
            ctx = await get_auth_context(
                request=mock_request,
                token=token,
                user=pydantic_user,
                session=session,
            )

            # Verify owner has all permissions
            assert len(ctx.scopes) == 24, (
                f"Expected 24 permissions for owner, got {len(ctx.scopes)}"
            )
            assert Permission.INTEGRATION_CREATE in ctx.scopes
            assert Permission.INTEGRATION_READ in ctx.scopes
            assert Permission.INTEGRATION_UPDATE in ctx.scopes
            assert Permission.INTEGRATION_DELETE in ctx.scopes
            assert ctx.has_permission(Permission.INTEGRATION_CREATE)

    @pytest.mark.asyncio
    async def test_auth_context_loads_member_permissions(self):
        """Test that get_auth_context loads limited permissions for member role."""
        from unittest.mock import MagicMock

        from fastapi import Request

        from jiraflow.auth.dependencies import get_auth_context
        from jiraflow.auth.jwt import TokenPayload
        from jiraflow.auth.models import Permission, User
        from jiraflow.core.database import db
        from jiraflow.core.models import OrganizationMembershipModel, OrganizationModel, UserModel

        async with db.session() as session:
            # Create user
            user_id = uuid4()
            user = UserModel(
                id=user_id,
                email=f"test-member-{uuid4().hex[:8]}@example.com",
                full_name="Test Member User",
                is_active=True,
                email_verified=True,
            )
            session.add(user)

            # Create organization
            org_id = uuid4()
            org = OrganizationModel(
                id=org_id,
                name="Test Member Org",
                slug=f"test-member-org-{uuid4().hex[:8]}",
            )
            session.add(org)

            # Create membership with MEMBER role
            membership = OrganizationMembershipModel(
                user_id=user_id,
                organization_id=org_id,
                role="member",  # Member, not owner
                is_active=True,
            )
            session.add(membership)
            await session.commit()

            token = TokenPayload(
                sub=str(user_id),
                org_id=str(org_id),
                type="access",
                scopes=[],
                exp=datetime.now(UTC),
                iat=datetime.now(UTC),
            )

            pydantic_user = User(
                id=user_id,
                email=user.email,
                full_name=user.full_name,
                email_verified=True,
                is_active=True,
                is_superuser=False,
                created_at=datetime.now(UTC),
                updated_at=datetime.now(UTC),
            )

            mock_request = MagicMock(spec=Request)

            ctx = await get_auth_context(
                request=mock_request,
                token=token,
                user=pydantic_user,
                session=session,
            )

            # Member should have limited permissions
            assert len(ctx.scopes) < 24, "Member should have fewer than 24 permissions"

            # Member can read integrations but not create
            assert Permission.INTEGRATION_READ in ctx.scopes
            assert Permission.INTEGRATION_CREATE not in ctx.scopes
            assert not ctx.has_permission(Permission.INTEGRATION_CREATE)


class TestPermissionDenied:
    """Tests for permission denied scenarios."""

    @pytest.mark.asyncio
    async def test_viewer_cannot_create_integration(self, async_client: AsyncClient):
        """Test that viewer role cannot create integrations."""
        from sqlalchemy import update

        from jiraflow.core.database import db
        from jiraflow.core.models import OrganizationMembershipModel

        # Create SSO user (gets owner role by default)
        email = f"test-viewer-{uuid4().hex[:8]}@example.com"

        sso_response = await async_client.post(
            "/api/v1/auth/sso/callback",
            json={
                "provider": "google",
                "email": email,
                "name": "Test Viewer",
            },
        )

        assert sso_response.status_code == 200
        data = sso_response.json()
        user_id = UUID(data["user"]["id"])
        org_id = UUID(data["organization"]["id"])

        # Downgrade to viewer role
        async with db.session() as session:
            stmt = (
                update(OrganizationMembershipModel)
                .where(
                    OrganizationMembershipModel.user_id == user_id,
                    OrganizationMembershipModel.organization_id == org_id,
                )
                .values(role="viewer")
            )
            await session.execute(stmt)
            await session.commit()

        # Get new token (needs to re-login to get fresh token)
        new_sso = await async_client.post(
            "/api/v1/auth/sso/callback",
            json={
                "provider": "google",
                "email": email,
                "name": "Test Viewer",
            },
        )

        new_token = new_sso.json()["tokens"]["access_token"]

        # Try to access Jira auth URL - should be denied
        jira_response = await async_client.get(
            "/api/v1/integrations/jira/auth-url",
            params={
                "org_id": str(org_id),
                "redirect_uri": "http://localhost:3000/callback",
            },
            headers={"Authorization": f"Bearer {new_token}"},
        )

        # Viewer should NOT have INTEGRATION_CREATE permission
        assert jira_response.status_code == 403, (
            f"Expected 403 for viewer, got {jira_response.status_code}"
        )
        assert "integration:create" in jira_response.text.lower()

    @pytest.mark.asyncio
    async def test_no_membership_no_permissions(self, async_client: AsyncClient):
        """Test that user without membership has no permissions."""
        from sqlalchemy import delete

        from jiraflow.core.database import db
        from jiraflow.core.models import OrganizationMembershipModel

        email = f"test-nomember-{uuid4().hex[:8]}@example.com"

        sso_response = await async_client.post(
            "/api/v1/auth/sso/callback",
            json={
                "provider": "google",
                "email": email,
                "name": "Test No Member",
            },
        )

        assert sso_response.status_code == 200
        data = sso_response.json()
        user_id = UUID(data["user"]["id"])
        org_id = UUID(data["organization"]["id"])
        access_token = data["tokens"]["access_token"]

        # Delete membership
        async with db.session() as session:
            stmt = delete(OrganizationMembershipModel).where(
                OrganizationMembershipModel.user_id == user_id,
            )
            await session.execute(stmt)
            await session.commit()

        # Try to access Jira auth URL - should be denied
        jira_response = await async_client.get(
            "/api/v1/integrations/jira/auth-url",
            params={
                "org_id": str(org_id),
                "redirect_uri": "http://localhost:3000/callback",
            },
            headers={"Authorization": f"Bearer {access_token}"},
        )

        assert jira_response.status_code == 403
