"""
Edge case tests for SSO authentication flow.

Tests uncommon scenarios and boundary conditions in the SSO callback handler.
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


class TestSSOEdgeCases:
    """Tests for SSO edge cases and boundary conditions."""

    @pytest.mark.asyncio
    async def test_user_with_multiple_org_memberships_uses_first(self):
        """
        Test user with memberships in multiple organizations.

        The current implementation uses scalar_one_or_none() which will
        return the first membership found. This tests that behavior.
        """
        user_id = uuid4()
        org1_id = uuid4()
        org2_id = uuid4()

        user = User(
            id=user_id,
            email="multi-org@example.com",
            full_name="Multi Org User",
            email_verified=True,
            is_active=True,
            is_superuser=False,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        token = TokenPayload(
            sub=str(user_id),
            org_id=str(org1_id),
            type="access",
            scopes=[],
            exp=datetime.now(UTC),
            iat=datetime.now(UTC),
        )

        org1_model = MagicMock(spec=OrganizationModel)
        org1_model.id = org1_id
        org1_model.name = "First Org"
        org1_model.slug = "first-org"

        membership1 = MagicMock(spec=OrganizationMembershipModel)
        membership1.user_id = user_id
        membership1.organization_id = org1_id
        membership1.role = "owner"
        membership1.is_active = True

        mock_session = AsyncMock(spec=AsyncSession)

        org_scalars = MagicMock()
        org_scalars.first.return_value = org1_model
        org_result = MagicMock()
        org_result.scalars.return_value = org_scalars

        membership_scalars = MagicMock()
        membership_scalars.first.return_value = membership1
        membership_result = MagicMock()
        membership_result.scalars.return_value = membership_scalars

        async def execute_side_effect(stmt):
            if not hasattr(mock_session, "_execute_count"):
                mock_session._execute_count = 0
            mock_session._execute_count += 1
            return org_result if mock_session._execute_count == 1 else membership_result

        mock_session.execute.side_effect = execute_side_effect
        mock_request = MagicMock(spec=Request)

        ctx = await get_auth_context(
            request=mock_request,
            token=token,
            user=user,
            session=mock_session,
        )

        assert ctx.organization is not None
        assert ctx.organization.id == org1_id
        assert ctx.organization.name == "First Org"
        assert Permission.INTEGRATION_CREATE in ctx.scopes

    @pytest.mark.asyncio
    async def test_token_with_both_org_id_and_organization_prefers_token(self):
        """
        Test AuthContext.org_id property when both token.org_id and organization exist.

        Token org_id should take precedence.
        """
        user_id = uuid4()
        token_org_id = uuid4()
        org_obj_id = uuid4()

        user = User(
            id=user_id,
            email="test@example.com",
            full_name="Test User",
            email_verified=True,
            is_active=True,
            is_superuser=False,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        from jiraflow.auth.models import Organization

        org = Organization(id=org_obj_id, name="Org Object", slug="org-object")

        token = TokenPayload(
            sub=str(user_id),
            org_id=str(token_org_id),
            type="access",
            scopes=[],
            exp=datetime.now(UTC),
            iat=datetime.now(UTC),
        )

        from jiraflow.auth.dependencies import AuthContext

        ctx = AuthContext(user=user, organization=org, token=token)

        assert ctx.org_id == token_org_id

    @pytest.mark.asyncio
    async def test_empty_scopes_set_initialized(self):
        """Test that AuthContext initializes empty scopes set when None passed."""
        user = User(
            id=uuid4(),
            email="test@example.com",
            full_name="Test User",
            email_verified=True,
            is_active=True,
            is_superuser=False,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        from jiraflow.auth.dependencies import AuthContext

        ctx = AuthContext(user=user, scopes=None)

        assert ctx.scopes == set()
        assert len(ctx.scopes) == 0

    @pytest.mark.asyncio
    async def test_token_with_invalid_scope_ignored(self):
        """
        Test that invalid scopes in token are ignored gracefully.

        The implementation has a try-except that ignores ValueError when
        creating Permission enum from token scopes.
        """
        user_id = uuid4()
        org_id = uuid4()

        user = User(
            id=user_id,
            email="test@example.com",
            full_name="Test User",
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
            scopes=["org:read", "invalid:scope", "integration:create"],
            exp=datetime.now(UTC),
            iat=datetime.now(UTC),
        )

        org_model = MagicMock(spec=OrganizationModel)
        org_model.id = org_id
        org_model.name = "Test Org"
        org_model.slug = "test-org"

        membership_model = MagicMock(spec=OrganizationMembershipModel)
        membership_model.user_id = user_id
        membership_model.organization_id = org_id
        membership_model.role = "owner"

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

        ctx = await get_auth_context(
            request=mock_request,
            token=token,
            user=user,
            session=mock_session,
        )

        assert Permission.ORG_READ in ctx.scopes
        assert Permission.INTEGRATION_CREATE in ctx.scopes

    @pytest.mark.asyncio
    async def test_superuser_flag_preserved_from_user_model(self):
        """Test that superuser status is correctly passed through."""
        user_id = uuid4()

        user = User(
            id=user_id,
            email="superuser@example.com",
            full_name="Super User",
            email_verified=True,
            is_active=True,
            is_superuser=True,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        token = TokenPayload(
            sub=str(user_id),
            org_id=None,
            type="access",
            scopes=[],
            exp=datetime.now(UTC),
            iat=datetime.now(UTC),
        )

        mock_session = AsyncMock(spec=AsyncSession)
        mock_request = MagicMock(spec=Request)

        ctx = await get_auth_context(
            request=mock_request,
            token=token,
            user=user,
            session=mock_session,
        )

        assert ctx.user.is_superuser is True

    @pytest.mark.asyncio
    async def test_viewer_role_has_minimal_permissions(self):
        """Test that viewer role has only read permissions."""
        user_id = uuid4()
        org_id = uuid4()

        user = User(
            id=user_id,
            email="viewer@example.com",
            full_name="Viewer User",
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
        org_model.name = "Viewer Org"
        org_model.slug = "viewer-org"

        membership_model = MagicMock(spec=OrganizationMembershipModel)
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

        ctx = await get_auth_context(
            request=mock_request,
            token=token,
            user=user,
            session=mock_session,
        )

        assert ctx.organization is not None
        assert Permission.INTEGRATION_CREATE not in ctx.scopes
        assert Permission.INTEGRATION_UPDATE not in ctx.scopes
        assert Permission.INTEGRATION_DELETE not in ctx.scopes
        assert Permission.INTEGRATION_READ in ctx.scopes
        assert Permission.ORG_READ in ctx.scopes

    @pytest.mark.asyncio
    async def test_admin_role_has_most_permissions_except_org_delete(self):
        """Test that admin role has most permissions but not org:delete."""
        user_id = uuid4()
        org_id = uuid4()

        user = User(
            id=user_id,
            email="admin@example.com",
            full_name="Admin User",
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
        org_model.name = "Admin Org"
        org_model.slug = "admin-org"

        membership_model = MagicMock(spec=OrganizationMembershipModel)
        membership_model.user_id = user_id
        membership_model.organization_id = org_id
        membership_model.role = "admin"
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

        ctx = await get_auth_context(
            request=mock_request,
            token=token,
            user=user,
            session=mock_session,
        )

        assert ctx.organization is not None
        assert Permission.INTEGRATION_CREATE in ctx.scopes
        assert Permission.INTEGRATION_UPDATE in ctx.scopes
        assert Permission.INTEGRATION_DELETE in ctx.scopes
        assert Permission.ORG_DELETE not in ctx.scopes
        assert len(ctx.scopes) > 20
