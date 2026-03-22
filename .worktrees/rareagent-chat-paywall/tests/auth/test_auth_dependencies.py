"""
Tests for auth dependencies and AuthContext.

Tests the other functions in dependencies.py that aren't covered
by test_auth_context_unit.py (which focuses on get_auth_context).
"""

from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from jiraflow.auth.dependencies import AuthContext, get_current_user
from jiraflow.auth.jwt import TokenPayload
from jiraflow.auth.models import Organization, Permission, User
from jiraflow.core.models import UserModel


class TestAuthContext:
    """Tests for AuthContext class properties and methods."""

    def test_user_id_property(self):
        """Test that user_id property returns user's ID."""
        user_id = uuid4()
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

        ctx = AuthContext(user=user)

        assert ctx.user_id == user_id

    def test_org_id_property_from_token(self):
        """Test that org_id property extracts from token."""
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
            scopes=[],
            exp=datetime.now(UTC),
            iat=datetime.now(UTC),
        )

        ctx = AuthContext(user=user, token=token)

        assert ctx.org_id == org_id

    def test_org_id_property_from_organization(self):
        """Test that org_id property falls back to organization."""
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

        org = Organization(id=org_id, name="Test Org", slug="test-org")

        ctx = AuthContext(user=user, organization=org)

        assert ctx.org_id == org_id

    def test_org_id_property_returns_none_when_no_org(self):
        """Test that org_id property returns None when no org."""
        user_id = uuid4()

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

        ctx = AuthContext(user=user)

        assert ctx.org_id is None

    def test_has_permission_returns_true_when_permission_present(self):
        """Test that has_permission returns True when permission exists."""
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

        scopes = {Permission.INTEGRATION_CREATE, Permission.ORG_READ}
        ctx = AuthContext(user=user, scopes=scopes)

        assert ctx.has_permission(Permission.INTEGRATION_CREATE) is True
        assert ctx.has_permission(Permission.ORG_READ) is True

    def test_has_permission_returns_false_when_permission_missing(self):
        """Test that has_permission returns False when permission missing."""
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

        scopes = {Permission.ORG_READ}
        ctx = AuthContext(user=user, scopes=scopes)

        assert ctx.has_permission(Permission.INTEGRATION_CREATE) is False

    def test_require_permission_raises_when_permission_missing(self):
        """Test that require_permission raises HTTPException when permission missing."""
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

        scopes = {Permission.ORG_READ}
        ctx = AuthContext(user=user, scopes=scopes)

        with pytest.raises(HTTPException) as exc_info:
            ctx.require_permission(Permission.INTEGRATION_CREATE)

        assert exc_info.value.status_code == 403
        assert "Permission required: integration:create" in exc_info.value.detail

    def test_require_permission_succeeds_when_permission_present(self):
        """Test that require_permission succeeds when permission present."""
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

        scopes = {Permission.INTEGRATION_CREATE, Permission.ORG_READ}
        ctx = AuthContext(user=user, scopes=scopes)

        ctx.require_permission(Permission.INTEGRATION_CREATE)


class TestGetCurrentUser:
    """Tests for get_current_user dependency."""

    @pytest.mark.asyncio
    async def test_user_not_found_raises_401(self):
        """Test that get_current_user raises 401 when user not found."""
        user_id = uuid4()

        token = TokenPayload(
            sub=str(user_id),
            org_id=None,
            type="access",
            scopes=[],
            exp=datetime.now(UTC),
            iat=datetime.now(UTC),
        )

        mock_session = AsyncMock(spec=AsyncSession)

        user_scalars = MagicMock()
        user_scalars.first.return_value = None
        user_result = MagicMock()
        user_result.scalars.return_value = user_scalars

        async def execute_side_effect(stmt):
            return user_result

        mock_session.execute.side_effect = execute_side_effect

        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(token=token, session=mock_session)

        assert exc_info.value.status_code == 401
        assert "User not found" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_inactive_user_raises_403(self):
        """Test that get_current_user raises 403 when user is inactive."""
        user_id = uuid4()

        token = TokenPayload(
            sub=str(user_id),
            org_id=None,
            type="access",
            scopes=[],
            exp=datetime.now(UTC),
            iat=datetime.now(UTC),
        )

        user_model = MagicMock(spec=UserModel)
        user_model.id = user_id
        user_model.email = "inactive@example.com"
        user_model.email_verified = True
        user_model.full_name = "Inactive User"
        user_model.avatar_url = None
        user_model.timezone = "UTC"
        user_model.is_active = False
        user_model.is_superuser = False
        user_model.created_at = datetime.now(UTC)
        user_model.updated_at = datetime.now(UTC)

        mock_session = AsyncMock(spec=AsyncSession)

        user_scalars = MagicMock()
        user_scalars.first.return_value = user_model
        user_result = MagicMock()
        user_result.scalars.return_value = user_scalars

        async def execute_side_effect(stmt):
            return user_result

        mock_session.execute.side_effect = execute_side_effect

        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(token=token, session=mock_session)

        assert exc_info.value.status_code == 403
        assert "User account is disabled" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_active_user_returns_user(self):
        """Test that get_current_user returns User for active user."""
        user_id = uuid4()

        token = TokenPayload(
            sub=str(user_id),
            org_id=None,
            type="access",
            scopes=[],
            exp=datetime.now(UTC),
            iat=datetime.now(UTC),
        )

        user_model = MagicMock(spec=UserModel)
        user_model.id = user_id
        user_model.email = "active@example.com"
        user_model.email_verified = True
        user_model.full_name = "Active User"
        user_model.avatar_url = None
        user_model.timezone = "UTC"
        user_model.is_active = True
        user_model.is_superuser = False
        user_model.created_at = datetime.now(UTC)
        user_model.updated_at = datetime.now(UTC)

        mock_session = AsyncMock(spec=AsyncSession)

        user_scalars = MagicMock()
        user_scalars.first.return_value = user_model
        user_result = MagicMock()
        user_result.scalars.return_value = user_scalars

        async def execute_side_effect(stmt):
            return user_result

        mock_session.execute.side_effect = execute_side_effect

        user = await get_current_user(token=token, session=mock_session)

        assert user.id == user_id
        assert user.email == "active@example.com"
        assert user.is_active is True
