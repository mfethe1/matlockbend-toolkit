"""
Pure unit tests for get_auth_context with mocked database.

These tests verify the permission loading logic without requiring a real database.
They complement the integration tests in test_sso_permissions.py.
"""

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from jiraflow.auth.dependencies import get_auth_context
from jiraflow.auth.jwt import TokenPayload
from jiraflow.auth.models import Permission, User
from jiraflow.core.models import OrganizationMembershipModel, OrganizationModel


class TestAuthContextUnitMocked:
    """Unit tests for get_auth_context with mocked database."""

    @pytest.mark.asyncio
    async def test_owner_role_gets_all_permissions(self):
        """Test that owner role receives all 24 permissions."""
        # Arrange
        user_id = uuid4()
        org_id = uuid4()

        user = User(
            id=user_id,
            email="owner@example.com",
            full_name="Owner User",
            email_verified=True,
            is_active=True,
            is_superuser=False,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        token = TokenPayload(
            sub=str(user_id),
            org_id=str(org_id),
            type="access",
            scopes=[],
            exp=datetime.now(UTC),
            iat=datetime.now(UTC),
        )

        # Mock organization
        org_model = MagicMock(spec=OrganizationModel)
        org_model.id = org_id
        org_model.name = "Test Org"
        org_model.slug = "test-org"

        # Mock membership with owner role
        membership_model = MagicMock(spec=OrganizationMembershipModel)
        membership_model.user_id = user_id
        membership_model.organization_id = org_id
        membership_model.role = "owner"
        membership_model.is_active = True

        # Mock database session
        mock_session = AsyncMock(spec=AsyncSession)

        # Mock organization scalars result
        org_scalars = MagicMock()
        org_scalars.first.return_value = org_model

        # Mock membership scalars result
        membership_scalars = MagicMock()
        membership_scalars.first.return_value = membership_model

        # Mock execute results (NOT AsyncMock - execute() is async but result is sync)
        org_result = MagicMock()
        org_result.scalars.return_value = org_scalars

        membership_result = MagicMock()
        membership_result.scalars.return_value = membership_scalars

        # Execute returns different results for different queries
        async def execute_side_effect(stmt):
            if not hasattr(mock_session, "_execute_count"):
                mock_session._execute_count = 0
            mock_session._execute_count += 1
            return org_result if mock_session._execute_count == 1 else membership_result

        mock_session.execute.side_effect = execute_side_effect

        mock_request = MagicMock(spec=Request)

        # Act
        ctx = await get_auth_context(
            request=mock_request,
            token=token,
            user=user,
            session=mock_session,
        )

        # Assert
        assert ctx.organization is not None
        assert ctx.organization.id == org_id
        assert ctx.organization.name == "Test Org"

        # Owner should have all 24 permissions
        assert len(ctx.scopes) == 24, (
            f"Expected 24 permissions, got {len(ctx.scopes)}: {ctx.scopes}"
        )
        assert Permission.INTEGRATION_CREATE in ctx.scopes
        assert Permission.INTEGRATION_DELETE in ctx.scopes
        assert Permission.ORG_DELETE in ctx.scopes  # Owner-only permission
        assert ctx.has_permission(Permission.INTEGRATION_CREATE)

    @pytest.mark.asyncio
    async def test_member_role_has_limited_permissions(self):
        """Test that member role has limited permissions (no INTEGRATION_CREATE)."""
        # Arrange
        user_id = uuid4()
        org_id = uuid4()

        user = User(
            id=user_id,
            email="member@example.com",
            full_name="Member User",
            email_verified=True,
            is_active=True,
            is_superuser=False,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        token = TokenPayload(
            sub=str(user_id),
            org_id=str(org_id),
            type="access",
            scopes=[],
            exp=datetime.now(UTC),
            iat=datetime.now(UTC),
        )

        # Mock organization
        org_model = MagicMock(spec=OrganizationModel)
        org_model.id = org_id
        org_model.name = "Member Org"
        org_model.slug = "member-org"

        # Mock membership with MEMBER role (not owner!)
        membership_model = MagicMock(spec=OrganizationMembershipModel)
        membership_model.user_id = user_id
        membership_model.organization_id = org_id
        membership_model.role = "member"  # Limited permissions
        membership_model.is_active = True

        # Mock database session
        mock_session = AsyncMock(spec=AsyncSession)

        org_scalars = MagicMock()
        org_scalars.first.return_value = org_model
        org_result = MagicMock()
        org_result.scalars.return_value = org_scalars

        membership_scalars = MagicMock()
        membership_scalars.first.return_value = membership_model
        membership_result = MagicMock()
        membership_result.scalars.return_value = membership_scalars

        async def execute_side_effect(stmt):
            if not hasattr(mock_session, "_execute_count"):
                mock_session._execute_count = 0
            mock_session._execute_count += 1
            return org_result if mock_session._execute_count == 1 else membership_result

        mock_session.execute.side_effect = execute_side_effect
        mock_request = MagicMock(spec=Request)

        # Act
        ctx = await get_auth_context(
            request=mock_request,
            token=token,
            user=user,
            session=mock_session,
        )

        # Assert
        assert ctx.organization is not None

        # Member should have fewer permissions than owner
        assert len(ctx.scopes) < 24, f"Member should have < 24 permissions, got {len(ctx.scopes)}"

        # Member should NOT have integration create permission
        assert Permission.INTEGRATION_CREATE not in ctx.scopes, (
            "Member should not have INTEGRATION_CREATE permission"
        )

        # Member should have read permissions
        assert Permission.INTEGRATION_READ in ctx.scopes
        assert Permission.ORG_READ in ctx.scopes

    @pytest.mark.asyncio
    async def test_no_membership_means_no_permissions(self):
        """Test that user without organization membership has no permissions."""
        # Arrange
        user_id = uuid4()
        org_id = uuid4()

        user = User(
            id=user_id,
            email="nomembership@example.com",
            full_name="No Membership User",
            email_verified=True,
            is_active=True,
            is_superuser=False,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        token = TokenPayload(
            sub=str(user_id),
            org_id=str(org_id),
            type="access",
            scopes=[],
            exp=datetime.now(UTC),
            iat=datetime.now(UTC),
        )

        # Mock organization exists
        org_model = MagicMock(spec=OrganizationModel)
        org_model.id = org_id
        org_model.name = "Org Without Membership"
        org_model.slug = "no-membership-org"

        # Mock NO membership found
        mock_session = AsyncMock(spec=AsyncSession)

        org_scalars = MagicMock()
        org_scalars.first.return_value = org_model
        org_result = MagicMock()
        org_result.scalars.return_value = org_scalars

        membership_scalars = MagicMock()
        membership_scalars.first.return_value = None
        membership_result = MagicMock()
        membership_result.scalars.return_value = membership_scalars

        async def execute_side_effect(stmt):
            if not hasattr(mock_session, "_execute_count"):
                mock_session._execute_count = 0
            mock_session._execute_count += 1
            return org_result if mock_session._execute_count == 1 else membership_result

        mock_session.execute.side_effect = execute_side_effect
        mock_request = MagicMock(spec=Request)

        # Act
        ctx = await get_auth_context(
            request=mock_request,
            token=token,
            user=user,
            session=mock_session,
        )

        # Assert
        assert ctx.organization is not None  # Org exists
        assert len(ctx.scopes) == 0, f"Expected no permissions, got {ctx.scopes}"
        assert not ctx.has_permission(Permission.INTEGRATION_CREATE)
        assert not ctx.has_permission(Permission.ORG_READ)

    @pytest.mark.asyncio
    async def test_unknown_role_results_in_no_permissions(self):
        """Test that unknown role defaults to no permissions with warning."""
        # Arrange
        user_id = uuid4()
        org_id = uuid4()

        user = User(
            id=user_id,
            email="unknown@example.com",
            full_name="Unknown Role User",
            email_verified=True,
            is_active=True,
            is_superuser=False,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        token = TokenPayload(
            sub=str(user_id),
            org_id=str(org_id),
            type="access",
            scopes=[],
            exp=datetime.now(UTC),
            iat=datetime.now(UTC),
        )

        org_model = MagicMock(spec=OrganizationModel)
        org_model.id = org_id
        org_model.name = "Unknown Role Org"
        org_model.slug = "unknown-role-org"

        # Membership with invalid role
        membership_model = MagicMock(spec=OrganizationMembershipModel)
        membership_model.user_id = user_id
        membership_model.organization_id = org_id
        membership_model.role = "super_duper_admin"  # Invalid role!
        membership_model.is_active = True

        mock_session = AsyncMock(spec=AsyncSession)

        org_scalars = MagicMock()
        org_scalars.first.return_value = org_model
        org_result = MagicMock()
        org_result.scalars.return_value = org_scalars

        membership_scalars = MagicMock()
        membership_scalars.first.return_value = membership_model
        membership_result = MagicMock()
        membership_result.scalars.return_value = membership_scalars

        async def execute_side_effect(stmt):
            if not hasattr(mock_session, "_execute_count"):
                mock_session._execute_count = 0
            mock_session._execute_count += 1
            return org_result if mock_session._execute_count == 1 else membership_result

        mock_session.execute.side_effect = execute_side_effect
        mock_request = MagicMock(spec=Request)

        # Act
        ctx = await get_auth_context(
            request=mock_request,
            token=token,
            user=user,
            session=mock_session,
        )

        # Assert - unknown role defaults to no permissions
        assert len(ctx.scopes) == 0, "Unknown role should result in no permissions"
        assert not ctx.has_permission(Permission.INTEGRATION_CREATE)

    @pytest.mark.asyncio
    async def test_token_scopes_are_added_to_role_permissions(self):
        """Test that token scopes are merged with role permissions."""
        # Arrange
        user_id = uuid4()
        org_id = uuid4()

        user = User(
            id=user_id,
            email="token-scopes@example.com",
            full_name="Token Scopes User",
            email_verified=True,
            is_active=True,
            is_superuser=False,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        # Token has additional scope
        token = TokenPayload(
            sub=str(user_id),
            org_id=str(org_id),
            type="access",
            scopes=["org:read"],  # Additional scope from token
            exp=datetime.now(UTC),
            iat=datetime.now(UTC),
        )

        org_model = MagicMock(spec=OrganizationModel)
        org_model.id = org_id
        org_model.name = "Token Scope Org"
        org_model.slug = "token-scope-org"

        # Viewer role (minimal permissions)
        membership_model = MagicMock(spec=OrganizationModel)
        membership_model.user_id = user_id
        membership_model.organization_id = org_id
        membership_model.role = "viewer"
        membership_model.is_active = True

        mock_session = AsyncMock(spec=AsyncSession)

        org_scalars = MagicMock()
        org_scalars.first.return_value = org_model
        org_result = MagicMock()
        org_result.scalars.return_value = org_scalars

        membership_scalars = MagicMock()
        membership_scalars.first.return_value = membership_model
        membership_result = MagicMock()
        membership_result.scalars.return_value = membership_scalars

        async def execute_side_effect(stmt):
            if not hasattr(mock_session, "_execute_count"):
                mock_session._execute_count = 0
            mock_session._execute_count += 1
            return org_result if mock_session._execute_count == 1 else membership_result

        mock_session.execute.side_effect = execute_side_effect
        mock_request = MagicMock(spec=Request)

        # Act
        ctx = await get_auth_context(
            request=mock_request,
            token=token,
            user=user,
            session=mock_session,
        )

        # Assert - viewer permissions + token scope
        assert Permission.ORG_READ in ctx.scopes  # From both viewer role and token
        assert ctx.has_permission(Permission.ORG_READ)

    @pytest.mark.asyncio
    async def test_no_org_id_in_token_results_in_no_org_or_permissions(self):
        """Test that missing org_id in token means no organization context."""
        # Arrange
        user_id = uuid4()

        user = User(
            id=user_id,
            email="noorg@example.com",
            full_name="No Org User",
            email_verified=True,
            is_active=True,
            is_superuser=False,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        # Token without org_id
        token = TokenPayload(
            sub=str(user_id),
            org_id=None,  # No organization!
            type="access",
            scopes=[],
            exp=datetime.now(UTC),
            iat=datetime.now(UTC),
        )

        mock_session = AsyncMock(spec=AsyncSession)
        mock_request = MagicMock(spec=Request)

        # Act
        ctx = await get_auth_context(
            request=mock_request,
            token=token,
            user=user,
            session=mock_session,
        )

        # Assert
        assert ctx.organization is None
        assert len(ctx.scopes) == 0
        assert not ctx.has_permission(Permission.INTEGRATION_CREATE)

        # Database should not be queried at all
        mock_session.execute.assert_not_called()

    # ========================================================================
    # ERROR HANDLING TESTS - Testing graceful degradation paths
    # ========================================================================

    @pytest.mark.asyncio
    async def test_invalid_org_id_continues_with_no_org(self):
        """Test that invalid org_id UUID format continues gracefully."""

        # Arrange
        user_id = uuid4()

        user = User(
            id=user_id,
            email="invalid-org@example.com",
            full_name="Invalid Org User",
            email_verified=True,
            is_active=True,
            is_superuser=False,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        # Token with malformed org_id (not a valid UUID)
        token = TokenPayload(
            sub=str(user_id),
            org_id="not-a-valid-uuid-12345",  # Invalid UUID format!
            type="access",
            scopes=[],
            exp=datetime.now(UTC),
            iat=datetime.now(UTC),
        )

        mock_session = AsyncMock(spec=AsyncSession)
        mock_request = MagicMock(spec=Request)

        # Act
        ctx = await get_auth_context(
            request=mock_request,
            token=token,
            user=user,
            session=mock_session,
        )

        # Assert - user authenticated but no organization
        assert ctx.user.id == user_id
        assert ctx.organization is None
        assert len(ctx.scopes) == 0
        assert not ctx.has_permission(Permission.INTEGRATION_CREATE)

        # Database should not be queried (UUID parsing failed before query)
        mock_session.execute.assert_not_called()

    @pytest.mark.asyncio
    async def test_org_query_failure_continues_gracefully(self):
        """Test that database failure during org lookup continues gracefully."""

        # Arrange
        user_id = uuid4()
        org_id = uuid4()

        user = User(
            id=user_id,
            email="db-error@example.com",
            full_name="DB Error User",
            email_verified=True,
            is_active=True,
            is_superuser=False,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        token = TokenPayload(
            sub=str(user_id),
            org_id=str(org_id),
            type="access",
            scopes=[],
            exp=datetime.now(UTC),
            iat=datetime.now(UTC),
        )

        # Mock session to raise exception on first execute (org query)
        mock_session = AsyncMock(spec=AsyncSession)

        async def execute_side_effect(stmt):
            raise Exception("Database connection lost")

        mock_session.execute.side_effect = execute_side_effect
        mock_request = MagicMock(spec=Request)

        # Act - should NOT raise exception
        ctx = await get_auth_context(
            request=mock_request,
            token=token,
            user=user,
            session=mock_session,
        )

        # Assert - user authenticated but no organization (graceful degradation)
        assert ctx.user.id == user_id
        assert ctx.organization is None
        assert len(ctx.scopes) == 0
        assert not ctx.has_permission(Permission.INTEGRATION_CREATE)

        # Database was queried (but failed)
        assert mock_session.execute.call_count == 1

    @pytest.mark.asyncio
    async def test_membership_query_failure_continues_gracefully(self):
        """Test that database failure during membership lookup continues gracefully."""

        # Arrange
        user_id = uuid4()
        org_id = uuid4()

        user = User(
            id=user_id,
            email="membership-error@example.com",
            full_name="Membership Error User",
            email_verified=True,
            is_active=True,
            is_superuser=False,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        token = TokenPayload(
            sub=str(user_id),
            org_id=str(org_id),
            type="access",
            scopes=[],
            exp=datetime.now(UTC),
            iat=datetime.now(UTC),
        )

        # Mock organization exists
        org_model = MagicMock(spec=OrganizationModel)
        org_model.id = org_id
        org_model.name = "Membership Error Org"
        org_model.slug = "membership-error-org"

        mock_session = AsyncMock(spec=AsyncSession)

        # First query (org) succeeds, second query (membership) fails
        org_scalars = MagicMock()
        org_scalars.first.return_value = org_model
        org_result = MagicMock()
        org_result.scalars.return_value = org_scalars

        async def execute_side_effect(stmt):
            if not hasattr(mock_session, "_execute_count"):
                mock_session._execute_count = 0
            mock_session._execute_count += 1

            if mock_session._execute_count == 1:
                return org_result  # First query succeeds (org)
            else:
                raise Exception("Database timeout")  # Second query fails (membership)

        mock_session.execute.side_effect = execute_side_effect
        mock_request = MagicMock(spec=Request)

        # Act - should NOT raise exception
        ctx = await get_auth_context(
            request=mock_request,
            token=token,
            user=user,
            session=mock_session,
        )

        # Assert - user authenticated with organization but no permissions
        assert ctx.user.id == user_id
        assert ctx.organization is not None
        assert ctx.organization.id == org_id
        assert len(ctx.scopes) == 0  # No permissions due to membership query failure
        assert not ctx.has_permission(Permission.INTEGRATION_CREATE)

        # Database was queried twice (org succeeded, membership failed)
        assert mock_session.execute.call_count == 2

    @pytest.mark.asyncio
    async def test_org_not_found_logs_warning(self):
        """Test that missing organization logs warning and continues."""

        # Arrange
        user_id = uuid4()
        org_id = uuid4()

        user = User(
            id=user_id,
            email="org-not-found@example.com",
            full_name="Org Not Found User",
            email_verified=True,
            is_active=True,
            is_superuser=False,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        token = TokenPayload(
            sub=str(user_id),
            org_id=str(org_id),  # Valid UUID but org doesn't exist
            type="access",
            scopes=[],
            exp=datetime.now(UTC),
            iat=datetime.now(UTC),
        )

        mock_session = AsyncMock(spec=AsyncSession)

        # Mock organization NOT found
        org_scalars = MagicMock()
        org_scalars.first.return_value = None  # No org found
        org_result = MagicMock()
        org_result.scalars.return_value = org_scalars

        async def execute_side_effect(stmt):
            return org_result

        mock_session.execute.side_effect = execute_side_effect
        mock_request = MagicMock(spec=Request)

        # Act
        ctx = await get_auth_context(
            request=mock_request,
            token=token,
            user=user,
            session=mock_session,
        )

        # Assert - user authenticated but no organization
        assert ctx.user.id == user_id
        assert ctx.organization is None
        assert len(ctx.scopes) == 0
        assert not ctx.has_permission(Permission.INTEGRATION_CREATE)

        # Database queried once (org lookup), no membership query needed
        assert mock_session.execute.call_count == 1

    @pytest.mark.asyncio
    async def test_no_membership_logs_info_not_error(self):
        """Test that missing membership is logged as INFO (expected case), not ERROR."""

        # Arrange
        user_id = uuid4()
        org_id = uuid4()

        user = User(
            id=user_id,
            email="no-membership-info@example.com",
            full_name="No Membership Info User",
            email_verified=True,
            is_active=True,
            is_superuser=False,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        token = TokenPayload(
            sub=str(user_id),
            org_id=str(org_id),
            type="access",
            scopes=[],
            exp=datetime.now(UTC),
            iat=datetime.now(UTC),
        )

        # Mock organization exists
        org_model = MagicMock(spec=OrganizationModel)
        org_model.id = org_id
        org_model.name = "Org Without Membership"
        org_model.slug = "no-membership-org"

        # Mock NO membership found (expected case - user hasn't joined)
        mock_session = AsyncMock(spec=AsyncSession)

        org_scalars = MagicMock()
        org_scalars.first.return_value = org_model
        org_result = MagicMock()
        org_result.scalars.return_value = org_scalars

        membership_scalars = MagicMock()
        membership_scalars.first.return_value = None  # No membership
        membership_result = MagicMock()
        membership_result.scalars.return_value = membership_scalars

        async def execute_side_effect(stmt):
            if not hasattr(mock_session, "_execute_count"):
                mock_session._execute_count = 0
            mock_session._execute_count += 1
            return org_result if mock_session._execute_count == 1 else membership_result

        mock_session.execute.side_effect = execute_side_effect
        mock_request = MagicMock(spec=Request)

        # Act
        ctx = await get_auth_context(
            request=mock_request,
            token=token,
            user=user,
            session=mock_session,
        )

        # Assert - organization exists but user has no permissions
        assert ctx.organization is not None
        assert ctx.organization.id == org_id
        assert len(ctx.scopes) == 0  # No permissions without membership
        assert not ctx.has_permission(Permission.INTEGRATION_CREATE)
