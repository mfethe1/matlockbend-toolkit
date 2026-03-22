from uuid import UUID

import pyotp
import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from jiraflow.auth.password import generate_backup_codes
from jiraflow.core.models import UserModel

logger = structlog.get_logger()


def generate_totp_secret() -> str:
    return pyotp.random_base32()


def normalize_backup_code(code: str) -> str:
    """Normalize a user-provided backup code into the canonical hash form.

    We accept either the formatted style (XXXX-XXXX-XXXX) or unformatted.
    """
    return code.strip().upper().replace("-", "")


def hash_backup_code(code: str) -> str:
    import hashlib

    normalized = normalize_backup_code(code)
    return hashlib.sha256(normalized.encode()).hexdigest()


def verify_totp(secret: str, code: str) -> bool:
    totp = pyotp.TOTP(secret)
    return totp.verify(code, valid_window=1)


def get_totp_uri(secret: str, email: str, issuer: str = "JiraFlow") -> str:
    totp = pyotp.TOTP(secret)
    return totp.provisioning_uri(email, issuer_name=issuer)


async def setup_mfa(
    session: AsyncSession,
    user_id: UUID,
) -> tuple[str, str, list[str]]:
    """
    Initialize MFA setup for a user.

    Returns: (secret, qr_uri, backup_codes)
    """
    result = await session.execute(select(UserModel).where(UserModel.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise ValueError("User not found")

    if user.mfa_enabled:
        raise ValueError("MFA is already enabled")

    secret = generate_totp_secret()
    backup_codes = generate_backup_codes()

    user.mfa_secret = secret
    user.mfa_backup_codes = [hash_backup_code(code) for code in backup_codes]

    await session.flush()

    uri = get_totp_uri(secret, user.email)

    logger.info("mfa_setup_initiated", user_id=str(user_id))

    return secret, uri, backup_codes


async def verify_and_enable_mfa(
    session: AsyncSession,
    user_id: UUID,
    code: str,
) -> bool:
    result = await session.execute(select(UserModel).where(UserModel.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise ValueError("User not found")

    if user.mfa_enabled:
        raise ValueError("MFA is already enabled")

    if not user.mfa_secret:
        raise ValueError("MFA setup not initiated")

    if not verify_totp(user.mfa_secret, code):
        logger.warning("mfa_verification_failed", user_id=str(user_id))
        return False

    user.mfa_enabled = True
    await session.flush()

    logger.info("mfa_enabled", user_id=str(user_id))
    return True


async def verify_mfa_code(
    session: AsyncSession,
    user_id: UUID,
    code: str,
) -> bool:
    result = await session.execute(select(UserModel).where(UserModel.id == user_id))
    user = result.scalar_one_or_none()

    if not user or not user.mfa_enabled or not user.mfa_secret:
        return False

    if verify_totp(user.mfa_secret, code):
        return True

    code_hash = hash_backup_code(code)
    if code_hash in user.mfa_backup_codes:
        user.mfa_backup_codes = [c for c in user.mfa_backup_codes if c != code_hash]
        await session.flush()
        logger.info("mfa_backup_code_used", user_id=str(user_id))
        return True

    return False


async def disable_mfa(
    session: AsyncSession,
    user_id: UUID,
    code: str,
) -> bool:
    if not await verify_mfa_code(session, user_id, code):
        return False

    result = await session.execute(select(UserModel).where(UserModel.id == user_id))
    user = result.scalar_one_or_none()

    if user:
        user.mfa_enabled = False
        user.mfa_secret = None
        user.mfa_backup_codes = []
        await session.flush()
        logger.info("mfa_disabled", user_id=str(user_id))
        return True

    return False
