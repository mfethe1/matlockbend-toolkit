"""
Secrets management with encryption for sensitive data.
"""

import base64
import hashlib
import os
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

import structlog
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from pydantic import BaseModel, Field

from jiraflow.core.config import settings

logger = structlog.get_logger()


class EncryptedSecret(BaseModel):
    """An encrypted secret with metadata."""

    id: str
    name: str
    encrypted_value: str
    salt: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class SecretsManager:
    """
    Secure secrets management with encryption at rest.

    Features:
    - AES-256 encryption using Fernet
    - Key derivation using PBKDF2
    - Automatic key rotation support
    - Secure secret storage and retrieval
    - Audit logging for secret access
    """

    def __init__(self, master_key: str | None = None):
        self._master_key = master_key or getattr(
            settings, "secret_key", "default-secret-key-change-in-production"
        )
        self._fernet: Fernet | None = None
        self._secrets_cache: dict[str, EncryptedSecret] = {}

    def _derive_key(self, salt: bytes) -> bytes:
        """Derive encryption key from master key using PBKDF2."""
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(self._master_key.encode()))
        return key

    def _get_fernet(self, salt: bytes) -> Fernet:
        """Get Fernet instance for encryption/decryption."""
        key = self._derive_key(salt)
        return Fernet(key)

    def encrypt(self, value: str) -> tuple[str, str]:
        """
        Encrypt a value.

        Args:
            value: Plain text value to encrypt

        Returns:
            Tuple of (encrypted_value, salt) as base64 strings
        """
        salt = os.urandom(16)
        fernet = self._get_fernet(salt)

        encrypted = fernet.encrypt(value.encode())

        return (
            base64.urlsafe_b64encode(encrypted).decode(),
            base64.urlsafe_b64encode(salt).decode(),
        )

    def decrypt(self, encrypted_value: str, salt: str) -> str:
        """
        Decrypt a value.

        Args:
            encrypted_value: Base64-encoded encrypted value
            salt: Base64-encoded salt

        Returns:
            Decrypted plain text value
        """
        salt_bytes = base64.urlsafe_b64decode(salt.encode())
        encrypted_bytes = base64.urlsafe_b64decode(encrypted_value.encode())

        fernet = self._get_fernet(salt_bytes)
        decrypted = fernet.decrypt(encrypted_bytes)

        return decrypted.decode()

    async def store_secret(
        self,
        name: str,
        value: str,
        organization_id: UUID | None = None,
        expires_at: datetime | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> EncryptedSecret:
        """
        Store an encrypted secret.

        Args:
            name: Secret name/identifier
            value: Secret value to store
            organization_id: Optional organization scope
            expires_at: Optional expiration time
            metadata: Optional metadata

        Returns:
            EncryptedSecret object
        """
        encrypted_value, salt = self.encrypt(value)

        secret_id = self._generate_secret_id(name, organization_id)

        secret = EncryptedSecret(
            id=secret_id,
            name=name,
            encrypted_value=encrypted_value,
            salt=salt,
            expires_at=expires_at,
            metadata=metadata or {},
        )

        # Store in cache and database
        self._secrets_cache[secret_id] = secret
        await self._persist_secret(secret, organization_id)

        logger.info(
            "secret_stored",
            secret_id=secret_id,
            name=name,
            organization_id=str(organization_id) if organization_id else None,
        )

        return secret

    async def get_secret(
        self,
        name: str,
        organization_id: UUID | None = None,
    ) -> str | None:
        """
        Retrieve and decrypt a secret.

        Args:
            name: Secret name
            organization_id: Optional organization scope

        Returns:
            Decrypted secret value or None if not found
        """
        secret_id = self._generate_secret_id(name, organization_id)

        # Check cache
        secret = self._secrets_cache.get(secret_id)

        if not secret:
            # Load from database
            secret = await self._load_secret(secret_id)
            if secret:
                self._secrets_cache[secret_id] = secret

        if not secret:
            return None

        # Check expiration
        if secret.expires_at and secret.expires_at < datetime.now(UTC):
            logger.warning("secret_expired", secret_id=secret_id)
            await self.delete_secret(name, organization_id)
            return None

        # Decrypt and return
        try:
            value = self.decrypt(secret.encrypted_value, secret.salt)

            logger.debug(
                "secret_accessed",
                secret_id=secret_id,
                name=name,
            )

            return value
        except Exception as e:
            logger.error(
                "secret_decryption_failed",
                secret_id=secret_id,
                error=str(e),
            )
            return None

    async def delete_secret(
        self,
        name: str,
        organization_id: UUID | None = None,
    ) -> bool:
        """
        Delete a secret.

        Args:
            name: Secret name
            organization_id: Optional organization scope

        Returns:
            True if deleted, False if not found
        """
        secret_id = self._generate_secret_id(name, organization_id)

        # Remove from cache
        self._secrets_cache.pop(secret_id, None)

        # Remove from database
        deleted = await self._delete_from_db(secret_id)

        if deleted:
            logger.info("secret_deleted", secret_id=secret_id)

        return deleted

    async def rotate_secret(
        self,
        name: str,
        new_value: str,
        organization_id: UUID | None = None,
    ) -> EncryptedSecret:
        """
        Rotate a secret with a new value.

        Args:
            name: Secret name
            new_value: New secret value
            organization_id: Optional organization scope

        Returns:
            New EncryptedSecret
        """
        # Get old secret for metadata preservation
        secret_id = self._generate_secret_id(name, organization_id)
        old_secret = self._secrets_cache.get(secret_id)

        metadata = old_secret.metadata.copy() if old_secret else {}
        metadata["rotated_at"] = datetime.now(UTC).isoformat()
        metadata["rotation_count"] = metadata.get("rotation_count", 0) + 1

        # Store new secret
        new_secret = await self.store_secret(
            name=name,
            value=new_value,
            organization_id=organization_id,
            metadata=metadata,
        )

        logger.info(
            "secret_rotated",
            secret_id=secret_id,
            rotation_count=metadata["rotation_count"],
        )

        return new_secret

    def _generate_secret_id(self, name: str, organization_id: UUID | None) -> str:
        """Generate a unique secret ID."""
        if organization_id:
            return f"org:{organization_id}:{name}"
        return f"global:{name}"

    async def _persist_secret(
        self,
        secret: EncryptedSecret,
        organization_id: UUID | None,
    ) -> None:
        """Persist secret to database."""
        # Would insert/update in database
        pass

    async def _load_secret(self, secret_id: str) -> EncryptedSecret | None:
        """Load secret from database."""
        # Would query from database
        return None

    async def _delete_from_db(self, secret_id: str) -> bool:
        """Delete secret from database."""
        # Would delete from database
        return True

    def hash_value(self, value: str) -> str:
        """
        Hash a value for comparison without decryption.

        Args:
            value: Value to hash

        Returns:
            Hex-encoded hash
        """
        return hashlib.sha256(value.encode()).hexdigest()

    async def verify_secret(
        self,
        name: str,
        value: str,
        organization_id: UUID | None = None,
    ) -> bool:
        """
        Verify a secret value without exposing the stored value.

        Args:
            name: Secret name
            value: Value to verify
            organization_id: Optional organization scope

        Returns:
            True if value matches stored secret
        """
        stored = await self.get_secret(name, organization_id)
        if not stored:
            return False

        # Constant-time comparison
        import hmac

        return hmac.compare_digest(stored, value)


# Global secrets manager
secrets_manager = SecretsManager()
