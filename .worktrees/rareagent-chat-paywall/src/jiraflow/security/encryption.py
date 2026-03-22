"""
End-to-end encryption and key management.
"""

import base64
import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any
from uuid import uuid4

import structlog
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM, ChaCha20Poly1305
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from pydantic import BaseModel, Field

logger = structlog.get_logger()


class KeyType(str, Enum):
    """Types of cryptographic keys."""

    SYMMETRIC = "symmetric"
    ASYMMETRIC_RSA = "asymmetric_rsa"
    ASYMMETRIC_EC = "asymmetric_ec"


class KeyPurpose(str, Enum):
    """Purpose of cryptographic keys."""

    ENCRYPTION = "encryption"
    SIGNING = "signing"
    KEY_WRAPPING = "key_wrapping"
    AUTHENTICATION = "authentication"


class KeyStatus(str, Enum):
    """Status of a key."""

    ACTIVE = "active"
    DISABLED = "disabled"
    SCHEDULED_DESTRUCTION = "scheduled_destruction"
    DESTROYED = "destroyed"


class EncryptionAlgorithm(str, Enum):
    """Supported encryption algorithms."""

    AES_256_GCM = "aes-256-gcm"
    CHACHA20_POLY1305 = "chacha20-poly1305"
    FERNET = "fernet"
    RSA_OAEP = "rsa-oaep"


class KeyMetadata(BaseModel):
    """Metadata for a cryptographic key."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    name: str
    type: KeyType
    purpose: KeyPurpose
    algorithm: str
    status: KeyStatus = KeyStatus.ACTIVE
    version: int = 1
    created_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime | None = None
    rotated_at: datetime | None = None
    last_used: datetime | None = None
    use_count: int = 0
    labels: dict[str, str] = Field(default_factory=dict)


class EncryptedData(BaseModel):
    """Container for encrypted data."""

    ciphertext: str  # Base64 encoded
    key_id: str
    algorithm: EncryptionAlgorithm
    nonce: str | None = None  # Base64 encoded
    tag: str | None = None  # Base64 encoded
    aad: str | None = None  # Additional authenticated data
    encrypted_at: datetime = Field(default_factory=datetime.utcnow)


class KeyRotationPolicy(BaseModel):
    """Key rotation policy."""

    key_id: str
    rotation_period_days: int = 90
    auto_rotate: bool = True
    notify_before_days: int = 7
    destroy_old_after_days: int = 30
    last_rotation: datetime | None = None
    next_rotation: datetime | None = None


class KeyManager:
    """
    Cryptographic key management system.

    Features:
    - Symmetric key generation (AES-256, ChaCha20)
    - Asymmetric key generation (RSA, ECDSA)
    - Key rotation and versioning
    - Key derivation (HKDF, PBKDF2)
    - Key wrapping
    - Hardware security module (HSM) integration ready
    """

    def __init__(self, master_key: bytes | None = None):
        self._master_key = master_key or self._generate_master_key()
        self._keys: dict[str, tuple[KeyMetadata, bytes]] = {}
        self._key_versions: dict[str, list[str]] = {}  # key_name -> [key_ids]
        self._rotation_policies: dict[str, KeyRotationPolicy] = {}

    def _generate_master_key(self) -> bytes:
        """Generate a master key for key wrapping."""
        return secrets.token_bytes(32)  # 256 bits

    def generate_symmetric_key(
        self,
        name: str,
        algorithm: EncryptionAlgorithm = EncryptionAlgorithm.AES_256_GCM,
        purpose: KeyPurpose = KeyPurpose.ENCRYPTION,
        expires_days: int | None = None,
    ) -> KeyMetadata:
        """Generate a new symmetric key."""
        if algorithm == EncryptionAlgorithm.FERNET:
            key = Fernet.generate_key()
        else:
            key = secrets.token_bytes(32)  # 256 bits for AES/ChaCha20

        metadata = KeyMetadata(
            name=name,
            type=KeyType.SYMMETRIC,
            purpose=purpose,
            algorithm=algorithm.value,
            expires_at=(
                datetime.now(UTC) + timedelta(days=expires_days) if expires_days else None
            ),
        )

        # Encrypt key with master key before storage
        wrapped_key = self._wrap_key(key)
        self._keys[metadata.id] = (metadata, wrapped_key)

        # Track versions
        if name not in self._key_versions:
            self._key_versions[name] = []
        self._key_versions[name].append(metadata.id)

        logger.info(
            "symmetric_key_generated",
            key_id=metadata.id,
            name=name,
            algorithm=algorithm.value,
        )

        return metadata

    def generate_asymmetric_key(
        self,
        name: str,
        key_type: KeyType = KeyType.ASYMMETRIC_RSA,
        key_size: int = 4096,
        purpose: KeyPurpose = KeyPurpose.ENCRYPTION,
    ) -> tuple[KeyMetadata, bytes]:
        """Generate an asymmetric key pair."""
        if key_type == KeyType.ASYMMETRIC_RSA:
            private_key = rsa.generate_private_key(
                public_exponent=65537,
                key_size=key_size,
            )
            algorithm = "RSA-OAEP"
        elif key_type == KeyType.ASYMMETRIC_EC:
            private_key = ec.generate_private_key(ec.SECP384R1())
            algorithm = "ECDSA-P384"
        else:
            raise ValueError(f"Unsupported key type: {key_type}")

        # Serialize keys
        private_bytes = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )

        public_key = private_key.public_key()
        public_bytes = public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )

        metadata = KeyMetadata(
            name=name,
            type=key_type,
            purpose=purpose,
            algorithm=algorithm,
        )

        # Store wrapped private key
        wrapped_key = self._wrap_key(private_bytes)
        self._keys[metadata.id] = (metadata, wrapped_key)

        if name not in self._key_versions:
            self._key_versions[name] = []
        self._key_versions[name].append(metadata.id)

        logger.info(
            "asymmetric_key_generated",
            key_id=metadata.id,
            name=name,
            type=key_type.value,
        )

        return metadata, public_bytes

    def _wrap_key(self, key: bytes) -> bytes:
        """Wrap a key with the master key."""
        fernet = Fernet(base64.urlsafe_b64encode(self._master_key))
        return fernet.encrypt(key)

    def _unwrap_key(self, wrapped_key: bytes) -> bytes:
        """Unwrap a key with the master key."""
        fernet = Fernet(base64.urlsafe_b64encode(self._master_key))
        return fernet.decrypt(wrapped_key)

    def get_key(self, key_id: str) -> tuple[KeyMetadata, bytes] | None:
        """Get a key by ID."""
        if key_id not in self._keys:
            return None

        metadata, wrapped_key = self._keys[key_id]

        if metadata.status != KeyStatus.ACTIVE:
            logger.warning("inactive_key_access", key_id=key_id, status=metadata.status.value)
            return None

        if metadata.expires_at and metadata.expires_at < datetime.now(UTC):
            logger.warning("expired_key_access", key_id=key_id)
            return None

        # Unwrap and return
        key = self._unwrap_key(wrapped_key)

        # Update usage
        metadata.last_used = datetime.now(UTC)
        metadata.use_count += 1

        return metadata, key

    def get_current_key(self, name: str) -> tuple[KeyMetadata, bytes] | None:
        """Get the current (latest) version of a named key."""
        versions = self._key_versions.get(name)
        if not versions:
            return None

        return self.get_key(versions[-1])

    def rotate_key(self, name: str) -> KeyMetadata | None:
        """Rotate a key to a new version."""
        versions = self._key_versions.get(name)
        if not versions:
            return None

        old_metadata, _ = self._keys.get(versions[-1], (None, None))
        if not old_metadata:
            return None

        # Generate new key with same parameters
        if old_metadata.type == KeyType.SYMMETRIC:
            new_metadata = self.generate_symmetric_key(
                name=name,
                algorithm=EncryptionAlgorithm(old_metadata.algorithm),
                purpose=old_metadata.purpose,
            )
        else:
            new_metadata, _ = self.generate_asymmetric_key(
                name=name,
                key_type=old_metadata.type,
                purpose=old_metadata.purpose,
            )

        new_metadata.version = old_metadata.version + 1
        new_metadata.rotated_at = datetime.now(UTC)

        logger.info(
            "key_rotated",
            name=name,
            old_key_id=old_metadata.id,
            new_key_id=new_metadata.id,
            version=new_metadata.version,
        )

        return new_metadata

    def disable_key(self, key_id: str) -> bool:
        """Disable a key."""
        if key_id not in self._keys:
            return False

        metadata, wrapped_key = self._keys[key_id]
        metadata.status = KeyStatus.DISABLED

        logger.info("key_disabled", key_id=key_id)
        return True

    def destroy_key(self, key_id: str) -> bool:
        """Securely destroy a key."""
        if key_id not in self._keys:
            return False

        metadata, _ = self._keys[key_id]
        metadata.status = KeyStatus.DESTROYED

        # Overwrite key material
        self._keys[key_id] = (metadata, secrets.token_bytes(64))

        logger.info("key_destroyed", key_id=key_id)
        return True

    def derive_key(
        self,
        master_secret: bytes,
        salt: bytes | None = None,
        info: bytes = b"",
        length: int = 32,
        algorithm: str = "hkdf",
    ) -> tuple[bytes, bytes]:
        """Derive a key from a master secret."""
        salt = salt or secrets.token_bytes(16)

        if algorithm == "hkdf":
            hkdf = HKDF(
                algorithm=hashes.SHA256(),
                length=length,
                salt=salt,
                info=info,
            )
            derived_key = hkdf.derive(master_secret)
        elif algorithm == "pbkdf2":
            kdf = PBKDF2HMAC(
                algorithm=hashes.SHA256(),
                length=length,
                salt=salt,
                iterations=480000,
            )
            derived_key = kdf.derive(master_secret)
        else:
            raise ValueError(f"Unsupported KDF: {algorithm}")

        return derived_key, salt

    def set_rotation_policy(self, policy: KeyRotationPolicy) -> None:
        """Set key rotation policy."""
        policy.next_rotation = datetime.now(UTC) + timedelta(
            days=policy.rotation_period_days
        )
        self._rotation_policies[policy.key_id] = policy

    def check_rotation_needed(self) -> list[str]:
        """Check which keys need rotation."""
        needs_rotation = []
        now = datetime.now(UTC)

        for key_id, policy in self._rotation_policies.items():
            if policy.auto_rotate and policy.next_rotation:
                if now >= policy.next_rotation:
                    needs_rotation.append(key_id)

        return needs_rotation


class EncryptionService:
    """
    End-to-end encryption service.

    Features:
    - AES-256-GCM encryption
    - ChaCha20-Poly1305 encryption
    - Fernet (symmetric) encryption
    - RSA-OAEP encryption
    - Envelope encryption
    - Field-level encryption
    """

    def __init__(self, key_manager: KeyManager):
        self.key_manager = key_manager

    def encrypt(
        self,
        plaintext: bytes,
        key_name: str,
        algorithm: EncryptionAlgorithm | None = None,
        aad: bytes | None = None,
    ) -> EncryptedData:
        """Encrypt data using a named key."""
        result = self.key_manager.get_current_key(key_name)
        if not result:
            raise ValueError(f"Key not found: {key_name}")

        metadata, key = result
        algorithm = algorithm or EncryptionAlgorithm(metadata.algorithm)

        if algorithm == EncryptionAlgorithm.AES_256_GCM:
            nonce = secrets.token_bytes(12)
            aesgcm = AESGCM(key)
            ciphertext = aesgcm.encrypt(nonce, plaintext, aad)

            return EncryptedData(
                ciphertext=base64.b64encode(ciphertext).decode(),
                key_id=metadata.id,
                algorithm=algorithm,
                nonce=base64.b64encode(nonce).decode(),
                aad=base64.b64encode(aad).decode() if aad else None,
            )

        elif algorithm == EncryptionAlgorithm.CHACHA20_POLY1305:
            nonce = secrets.token_bytes(12)
            chacha = ChaCha20Poly1305(key)
            ciphertext = chacha.encrypt(nonce, plaintext, aad)

            return EncryptedData(
                ciphertext=base64.b64encode(ciphertext).decode(),
                key_id=metadata.id,
                algorithm=algorithm,
                nonce=base64.b64encode(nonce).decode(),
                aad=base64.b64encode(aad).decode() if aad else None,
            )

        elif algorithm == EncryptionAlgorithm.FERNET:
            fernet = Fernet(key)
            ciphertext = fernet.encrypt(plaintext)

            return EncryptedData(
                ciphertext=base64.b64encode(ciphertext).decode(),
                key_id=metadata.id,
                algorithm=algorithm,
            )

        else:
            raise ValueError(f"Unsupported algorithm: {algorithm}")

    def decrypt(self, encrypted: EncryptedData) -> bytes:
        """Decrypt data."""
        result = self.key_manager.get_key(encrypted.key_id)
        if not result:
            raise ValueError(f"Key not found: {encrypted.key_id}")

        metadata, key = result
        ciphertext = base64.b64decode(encrypted.ciphertext)

        if encrypted.algorithm == EncryptionAlgorithm.AES_256_GCM:
            nonce = base64.b64decode(encrypted.nonce) if encrypted.nonce else None
            aad = base64.b64decode(encrypted.aad) if encrypted.aad else None

            aesgcm = AESGCM(key)
            return aesgcm.decrypt(nonce, ciphertext, aad)

        elif encrypted.algorithm == EncryptionAlgorithm.CHACHA20_POLY1305:
            nonce = base64.b64decode(encrypted.nonce) if encrypted.nonce else None
            aad = base64.b64decode(encrypted.aad) if encrypted.aad else None

            chacha = ChaCha20Poly1305(key)
            return chacha.decrypt(nonce, ciphertext, aad)

        elif encrypted.algorithm == EncryptionAlgorithm.FERNET:
            fernet = Fernet(key)
            return fernet.decrypt(ciphertext)

        else:
            raise ValueError(f"Unsupported algorithm: {encrypted.algorithm}")

    def encrypt_string(
        self,
        plaintext: str,
        key_name: str,
        algorithm: EncryptionAlgorithm | None = None,
    ) -> str:
        """Encrypt a string and return base64-encoded result."""
        encrypted = self.encrypt(
            plaintext.encode("utf-8"),
            key_name,
            algorithm,
        )
        return encrypted.model_dump_json()

    def decrypt_string(self, encrypted_json: str) -> str:
        """Decrypt a string from encrypted JSON."""
        encrypted = EncryptedData.model_validate_json(encrypted_json)
        return self.decrypt(encrypted).decode("utf-8")

    def envelope_encrypt(
        self,
        plaintext: bytes,
        master_key_name: str,
    ) -> dict[str, Any]:
        """
        Envelope encryption - encrypt data with a DEK,
        then encrypt the DEK with a KEK.
        """
        # Generate data encryption key (DEK)
        dek = secrets.token_bytes(32)
        nonce = secrets.token_bytes(12)

        # Encrypt data with DEK
        aesgcm = AESGCM(dek)
        ciphertext = aesgcm.encrypt(nonce, plaintext, None)

        # Encrypt DEK with master key (KEK)
        encrypted_dek = self.encrypt(dek, master_key_name)

        return {
            "ciphertext": base64.b64encode(ciphertext).decode(),
            "nonce": base64.b64encode(nonce).decode(),
            "encrypted_dek": encrypted_dek.model_dump(),
        }

    def envelope_decrypt(self, envelope: dict[str, Any]) -> bytes:
        """Decrypt envelope-encrypted data."""
        # Decrypt DEK
        encrypted_dek = EncryptedData(**envelope["encrypted_dek"])
        dek = self.decrypt(encrypted_dek)

        # Decrypt data
        ciphertext = base64.b64decode(envelope["ciphertext"])
        nonce = base64.b64decode(envelope["nonce"])

        aesgcm = AESGCM(dek)
        return aesgcm.decrypt(nonce, ciphertext, None)

    def encrypt_field(
        self,
        data: dict[str, Any],
        fields: list[str],
        key_name: str,
    ) -> dict[str, Any]:
        """Encrypt specific fields in a dictionary."""
        result = data.copy()

        for field in fields:
            if field in result and result[field] is not None:
                value = result[field]
                if isinstance(value, str):
                    encrypted = self.encrypt(value.encode(), key_name)
                    result[field] = encrypted.model_dump()
                elif isinstance(value, bytes):
                    encrypted = self.encrypt(value, key_name)
                    result[field] = encrypted.model_dump()

        return result

    def decrypt_field(
        self,
        data: dict[str, Any],
        fields: list[str],
    ) -> dict[str, Any]:
        """Decrypt specific fields in a dictionary."""
        result = data.copy()

        for field in fields:
            if field in result and isinstance(result[field], dict):
                try:
                    encrypted = EncryptedData(**result[field])
                    result[field] = self.decrypt(encrypted).decode()
                except Exception:
                    pass  # Field wasn't encrypted

        return result


class SigningService:
    """
    Digital signature service.

    Features:
    - HMAC signatures
    - RSA signatures
    - ECDSA signatures
    - Message authentication
    """

    def __init__(self, key_manager: KeyManager):
        self.key_manager = key_manager

    def sign_hmac(
        self,
        message: bytes,
        key_name: str,
        algorithm: str = "sha256",
    ) -> str:
        """Sign a message using HMAC."""
        result = self.key_manager.get_current_key(key_name)
        if not result:
            raise ValueError(f"Key not found: {key_name}")

        _, key = result

        if algorithm == "sha256":
            signature = hmac.new(key, message, hashlib.sha256).digest()
        elif algorithm == "sha512":
            signature = hmac.new(key, message, hashlib.sha512).digest()
        else:
            raise ValueError(f"Unsupported algorithm: {algorithm}")

        return base64.b64encode(signature).decode()

    def verify_hmac(
        self,
        message: bytes,
        signature: str,
        key_name: str,
        algorithm: str = "sha256",
    ) -> bool:
        """Verify an HMAC signature."""
        expected = self.sign_hmac(message, key_name, algorithm)
        return hmac.compare_digest(signature, expected)

    def sign_rsa(
        self,
        message: bytes,
        key_name: str,
    ) -> str:
        """Sign a message using RSA."""
        result = self.key_manager.get_current_key(key_name)
        if not result:
            raise ValueError(f"Key not found: {key_name}")

        _, key_bytes = result
        private_key = serialization.load_pem_private_key(key_bytes, password=None)

        signature = private_key.sign(
            message,
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH,
            ),
            hashes.SHA256(),
        )

        return base64.b64encode(signature).decode()

    def verify_rsa(
        self,
        message: bytes,
        signature: str,
        public_key_bytes: bytes,
    ) -> bool:
        """Verify an RSA signature."""
        try:
            public_key = serialization.load_pem_public_key(public_key_bytes)
            public_key.verify(
                base64.b64decode(signature),
                message,
                padding.PSS(
                    mgf=padding.MGF1(hashes.SHA256()),
                    salt_length=padding.PSS.MAX_LENGTH,
                ),
                hashes.SHA256(),
            )
            return True
        except Exception:
            return False

    def sign_ecdsa(
        self,
        message: bytes,
        key_name: str,
    ) -> str:
        """Sign a message using ECDSA."""
        result = self.key_manager.get_current_key(key_name)
        if not result:
            raise ValueError(f"Key not found: {key_name}")

        _, key_bytes = result
        private_key = serialization.load_pem_private_key(key_bytes, password=None)

        signature = private_key.sign(
            message,
            ec.ECDSA(hashes.SHA256()),
        )

        return base64.b64encode(signature).decode()

    def verify_ecdsa(
        self,
        message: bytes,
        signature: str,
        public_key_bytes: bytes,
    ) -> bool:
        """Verify an ECDSA signature."""
        try:
            public_key = serialization.load_pem_public_key(public_key_bytes)
            public_key.verify(
                base64.b64decode(signature),
                message,
                ec.ECDSA(hashes.SHA256()),
            )
            return True
        except Exception:
            return False


# Global instances
key_manager = KeyManager()
encryption_service = EncryptionService(key_manager)
signing_service = SigningService(key_manager)
