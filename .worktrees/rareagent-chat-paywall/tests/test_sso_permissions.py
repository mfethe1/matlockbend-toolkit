"""
Tests for SSO authentication and permission system.
"""

from uuid import UUID

import pytest
from httpx import AsyncClient

from jiraflow.core.database import db


@pytest.mark.asyncio
async def test_sso_callback_creates_user_and_org(async_client: AsyncClient, db_init):
    """Test that SSO callback creates user with organization and correct membership."""
    response = await async_client.post(
        "/api/v1/auth/sso/callback",
        json={
            "provider": "google",
            "email": "sso_test_user@example.com",
            "name": "SSO Test User",
        },
    )

    assert response.status_code == 200, f"SSO callback failed: {response.text}"

    data = response.json()

    assert "tokens" in data
    assert "user" in data
    assert "organization" in data

    assert "access_token" in data["tokens"]
    assert "refresh_token" in data["tokens"]

    assert data["user"]["email"] == "sso_test_user@example.com"
    assert data["user"]["full_name"] == "SSO Test User"

    assert data["organization"] is not None
    assert "id" in data["organization"]
    assert "name" in data["organization"]


@pytest.mark.asyncio
async def test_sso_user_gets_valid_tokens(async_client: AsyncClient, db_init):
    """Test that SSO user gets valid tokens."""
    sso_response = await async_client.post(
        "/api/v1/auth/sso/callback",
        json={
            "provider": "google",
            "email": "owner_test@example.com",
            "name": "Owner Test",
        },
    )

    assert sso_response.status_code == 200
    data = sso_response.json()

    assert "tokens" in data
    assert "access_token" in data["tokens"]
    assert "organization" in data
    assert data["organization"] is not None


@pytest.mark.asyncio
async def test_membership_role_is_owner(async_client: AsyncClient, db_init):
    """Test that SSO-created user has owner role in membership."""
    from sqlalchemy import select

    from jiraflow.core.models import OrganizationMembershipModel

    sso_response = await async_client.post(
        "/api/v1/auth/sso/callback",
        json={
            "provider": "google",
            "email": "membership_test@example.com",
            "name": "Membership Test",
        },
    )

    assert sso_response.status_code == 200
    data = sso_response.json()

    user_id = data["user"]["id"]
    org_id = data["organization"]["id"]

    async with db.session() as session:
        result = await session.execute(
            select(OrganizationMembershipModel).where(
                OrganizationMembershipModel.user_id == UUID(user_id),
                OrganizationMembershipModel.organization_id == UUID(org_id),
            )
        )
        membership = result.scalars().first()

        assert membership is not None, "No membership found!"
        assert membership.role == "owner", f"Expected role 'owner', got '{membership.role}'"


@pytest.mark.asyncio
async def test_permission_lookup_returns_owner_permissions():
    """Test that the auth context properly loads owner permissions."""
    from jiraflow.auth.models import ROLE_PERMISSIONS, Permission, UserRole

    # Verify owner role has integration:create permission
    owner_permissions = ROLE_PERMISSIONS.get(UserRole.OWNER)
    assert owner_permissions is not None, "Owner role not found in ROLE_PERMISSIONS"
    assert Permission.INTEGRATION_CREATE in owner_permissions, (
        f"Owner role missing INTEGRATION_CREATE permission. Has: {owner_permissions}"
    )


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
