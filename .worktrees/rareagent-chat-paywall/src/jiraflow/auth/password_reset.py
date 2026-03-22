import secrets
from datetime import datetime, timedelta
from uuid import UUID

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from jiraflow.core.models import UserModel

logger = structlog.get_logger()

TOKEN_EXPIRY_HOURS = 24

_token_store: dict[str, tuple[UUID, datetime]] = {}


def generate_reset_token() -> str:
    return secrets.token_urlsafe(32)


async def create_password_reset_token(
    session: AsyncSession,
    email: str,
) -> str | None:
    result = await session.execute(select(UserModel).where(UserModel.email == email))
    user = result.scalar_one_or_none()

    if not user:
        return None

    if not user.password_hash:
        return None

    token = generate_reset_token()
    expiry = datetime.utcnow() + timedelta(hours=TOKEN_EXPIRY_HOURS)

    _token_store[token] = (user.id, expiry)

    logger.info("password_reset_token_created", user_id=str(user.id))

    return token


async def validate_reset_token(token: str) -> UUID | None:
    if token not in _token_store:
        return None

    user_id, expiry = _token_store[token]

    if datetime.utcnow() > expiry:
        del _token_store[token]
        return None

    return user_id


async def reset_password(
    session: AsyncSession,
    token: str,
    new_password_hash: str,
) -> bool:
    user_id = await validate_reset_token(token)

    if not user_id:
        return False

    result = await session.execute(select(UserModel).where(UserModel.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        return False

    user.password_hash = new_password_hash
    user.failed_login_attempts = 0
    user.locked_until = None

    del _token_store[token]

    await session.flush()

    logger.info("password_reset_completed", user_id=str(user_id))

    return True


def cleanup_expired_tokens() -> int:
    now = datetime.utcnow()
    expired = [token for token, (_, expiry) in _token_store.items() if now > expiry]
    for token in expired:
        del _token_store[token]
    return len(expired)
