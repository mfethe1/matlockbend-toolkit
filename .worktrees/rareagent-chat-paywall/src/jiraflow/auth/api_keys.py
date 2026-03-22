import hashlib
import secrets
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from jiraflow.core.models import APIKeyModel, UserModel


def generate_api_key() -> str:
    """Generate a secure random API key."""
    return f"jf_{secrets.token_urlsafe(32)}"


def hash_api_key(key: str) -> str:
    """Hash an API key using SHA-256."""
    return hashlib.sha256(key.encode()).hexdigest()


async def create_api_key(
    session: AsyncSession,
    user_id: UUID,
    organization_id: UUID,
    name: str,
    scopes: list[str] | None = None,
    expires_days: int | None = None,
) -> tuple[APIKeyModel, str]:
    """
    Create a new API key for a user.

    Returns:
        Tuple of (APIKeyModel, plaintext_key)
        The plaintext key is only available at creation time.
    """
    plaintext_key = generate_api_key()
    key_hash = hash_api_key(plaintext_key)

    expires_at = None
    if expires_days:
        expires_at = datetime.utcnow() + timedelta(days=expires_days)

    api_key = APIKeyModel(
        user_id=user_id,
        organization_id=organization_id,
        name=name,
        key_hash=key_hash,
        scopes=scopes or [],
        expires_at=expires_at,
    )

    session.add(api_key)
    await session.flush()

    return api_key, plaintext_key


async def validate_api_key(
    session: AsyncSession,
    key: str,
) -> tuple[UserModel, APIKeyModel] | None:
    """
    Validate an API key and return associated user and key model.

    Returns None if key is invalid, expired, or revoked.
    """
    key_hash = hash_api_key(key)

    stmt = (
        select(APIKeyModel, UserModel)
        .join(UserModel, APIKeyModel.user_id == UserModel.id)
        .where(APIKeyModel.key_hash == key_hash)
        .where(APIKeyModel.revoked_at.is_(None))
    )

    result = await session.execute(stmt)
    row = result.first()

    if not row:
        return None

    api_key, user = row

    if api_key.expires_at and api_key.expires_at < datetime.utcnow():
        return None

    if not user.is_active:
        return None

    api_key.last_used_at = datetime.utcnow()
    await session.flush()

    return user, api_key


async def revoke_api_key(
    session: AsyncSession,
    key_id: UUID,
    user_id: UUID,
) -> bool:
    """
    Revoke an API key.

    Returns True if key was found and revoked, False otherwise.
    """
    stmt = select(APIKeyModel).where(
        APIKeyModel.id == key_id,
        APIKeyModel.user_id == user_id,
        APIKeyModel.revoked_at.is_(None),
    )

    result = await session.execute(stmt)
    api_key = result.scalar_one_or_none()

    if not api_key:
        return False

    api_key.revoked_at = datetime.utcnow()
    await session.flush()

    return True


async def list_api_keys(
    session: AsyncSession,
    user_id: UUID,
    organization_id: UUID | None = None,
    include_revoked: bool = False,
) -> list[APIKeyModel]:
    """List all API keys for a user."""
    stmt = select(APIKeyModel).where(APIKeyModel.user_id == user_id)

    if organization_id:
        stmt = stmt.where(APIKeyModel.organization_id == organization_id)

    if not include_revoked:
        stmt = stmt.where(APIKeyModel.revoked_at.is_(None))

    stmt = stmt.order_by(APIKeyModel.created_at.desc())

    result = await session.execute(stmt)
    return list(result.scalars().all())
