"""
Password Hashing and Verification
Uses Argon2id for enterprise-grade security.
"""

import secrets
import string

from passlib.context import CryptContext

from jiraflow.core.config import settings

# Argon2id is the recommended password hashing algorithm
# Falls back to bcrypt for compatibility
pwd_context = CryptContext(
    schemes=["argon2", "bcrypt"],
    deprecated="auto",
    argon2__time_cost=3,
    argon2__memory_cost=65536,
    argon2__parallelism=4,
)


def hash_password(password: str) -> str:
    """
    Hash a password using Argon2id.

    Args:
        password: Plain text password

    Returns:
        Hashed password string
    """
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a password against its hash.

    Args:
        plain_password: Plain text password to verify
        hashed_password: Stored hash to compare against

    Returns:
        True if password matches, False otherwise
    """
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except Exception:
        return False


def needs_rehash(hashed_password: str) -> bool:
    """
    Check if a password hash needs to be upgraded.

    Args:
        hashed_password: Stored hash to check

    Returns:
        True if hash should be upgraded
    """
    return pwd_context.needs_update(hashed_password)


def validate_password_strength(password: str) -> tuple[bool, list[str]]:
    """
    Validate password meets security requirements.

    Requirements:
    - Minimum length (configurable, default 12)
    - At least one uppercase letter
    - At least one lowercase letter
    - At least one digit
    - At least one special character
    - Not a common password

    Args:
        password: Password to validate

    Returns:
        Tuple of (is_valid, list_of_issues)
    """
    issues = []
    min_length = settings.auth.password_min_length

    if len(password) < min_length:
        issues.append(f"Password must be at least {min_length} characters")

    if not any(c.isupper() for c in password):
        issues.append("Password must contain at least one uppercase letter")

    if not any(c.islower() for c in password):
        issues.append("Password must contain at least one lowercase letter")

    if not any(c.isdigit() for c in password):
        issues.append("Password must contain at least one digit")

    special_chars = set("!@#$%^&*()_+-=[]{}|;:',.<>?/`~")
    if not any(c in special_chars for c in password):
        issues.append("Password must contain at least one special character")

    # Check against common passwords (simplified - in production, use a full list)
    common_passwords = {
        "password123",
        "admin123",
        "letmein123",
        "welcome123",
        "qwerty123",
        "abc123456",
        "password1!",
        "admin@123",
    }
    if password.lower() in common_passwords:
        issues.append("Password is too common")

    return (len(issues) == 0, issues)


def generate_secure_password(length: int = 16) -> str:
    """
    Generate a cryptographically secure random password.

    Args:
        length: Password length (minimum 12)

    Returns:
        Random password meeting security requirements
    """
    if length < 12:
        length = 12

    # Ensure at least one of each required character type
    password = [
        secrets.choice(string.ascii_uppercase),
        secrets.choice(string.ascii_lowercase),
        secrets.choice(string.digits),
        secrets.choice("!@#$%^&*()_+-="),
    ]

    # Fill remaining with random characters
    all_chars = string.ascii_letters + string.digits + "!@#$%^&*()_+-="
    password.extend(secrets.choice(all_chars) for _ in range(length - 4))

    # Shuffle to avoid predictable positions
    secrets.SystemRandom().shuffle(password)

    return "".join(password)


def generate_backup_codes(count: int = 10) -> list[str]:
    """
    Generate MFA backup codes.

    Args:
        count: Number of codes to generate

    Returns:
        List of backup codes
    """
    codes = []
    for _ in range(count):
        # Format: XXXX-XXXX-XXXX (12 alphanumeric chars)
        code = "".join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(12))
        formatted = f"{code[:4]}-{code[4:8]}-{code[8:12]}"
        codes.append(formatted)
    return codes


def generate_api_key() -> tuple[str, str]:
    """
    Generate an API key with prefix for identification.

    Returns:
        Tuple of (full_key, key_hash)
    """
    # Prefix for easy identification
    prefix = "jf_live_" if settings.environment == "production" else "jf_test_"

    # Generate random key material
    key_suffix = secrets.token_urlsafe(32)

    full_key = f"{prefix}{key_suffix}"

    # Hash for storage (we never store the actual key)
    key_hash = hash_password(full_key)

    return (full_key, key_hash)
