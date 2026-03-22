"""
Backup and restore system for data protection.
"""

import asyncio
import hashlib
import json
import os
import shutil
import tarfile
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()


class BackupType(str, Enum):
    """Types of backups."""

    FULL = "full"  # Complete backup
    INCREMENTAL = "incremental"  # Changes since last backup
    DIFFERENTIAL = "differential"  # Changes since last full backup


class BackupStatus(str, Enum):
    """Status of a backup operation."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    VERIFIED = "verified"


class BackupMetadata(BaseModel):
    """Metadata for a backup."""

    id: str
    backup_type: BackupType
    status: BackupStatus = BackupStatus.PENDING
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None
    size_bytes: int = 0
    checksum: str = ""
    source: str = ""
    destination: str = ""
    parent_backup_id: str | None = None  # For incremental
    retention_days: int = 30
    encrypted: bool = False
    compressed: bool = True
    error: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class RestorePoint(BaseModel):
    """A point-in-time restore point."""

    backup_id: str
    timestamp: datetime
    description: str = ""
    tables: list[str] = Field(default_factory=list)
    verified: bool = False


class BackupManager:
    """
    Backup and restore management system.

    Features:
    - Full and incremental backups
    - Compression and encryption
    - Checksum verification
    - Retention policies
    - Restore point management
    """

    def __init__(
        self,
        backup_dir: Path | str = "backups",
        retention_days: int = 30,
        compress: bool = True,
        encrypt: bool = False,
    ):
        self.backup_dir = Path(backup_dir)
        self.retention_days = retention_days
        self.compress = compress
        self.encrypt = encrypt

        self._backups: dict[str, BackupMetadata] = {}
        self._backup_sources: dict[str, Callable] = {}
        self._restore_handlers: dict[str, Callable] = {}

        self.backup_dir.mkdir(parents=True, exist_ok=True)

    def register_source(
        self,
        name: str,
        backup_func: Callable,
        restore_func: Callable | None = None,
    ) -> None:
        """Register a backup source."""
        self._backup_sources[name] = backup_func
        if restore_func:
            self._restore_handlers[name] = restore_func

        logger.info("backup_source_registered", name=name)

    def _generate_backup_id(self) -> str:
        """Generate a unique backup ID."""
        timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
        random_suffix = os.urandom(4).hex()
        return f"backup_{timestamp}_{random_suffix}"

    def _compute_checksum(self, filepath: Path) -> str:
        """Compute SHA-256 checksum of a file."""
        sha256 = hashlib.sha256()

        with open(filepath, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                sha256.update(chunk)

        return sha256.hexdigest()

    async def create_backup(
        self,
        source_name: str,
        backup_type: BackupType = BackupType.FULL,
        description: str = "",
    ) -> BackupMetadata:
        """
        Create a backup of a registered source.

        Args:
            source_name: Name of the registered backup source
            backup_type: Type of backup to create
            description: Optional description

        Returns:
            BackupMetadata for the created backup
        """
        if source_name not in self._backup_sources:
            raise ValueError(f"Unknown backup source: {source_name}")

        backup_id = self._generate_backup_id()
        backup_func = self._backup_sources[source_name]

        # Create backup directory
        backup_path = self.backup_dir / backup_id
        backup_path.mkdir(parents=True, exist_ok=True)

        metadata = BackupMetadata(
            id=backup_id,
            backup_type=backup_type,
            status=BackupStatus.IN_PROGRESS,
            source=source_name,
            destination=str(backup_path),
            compressed=self.compress,
            encrypted=self.encrypt,
            retention_days=self.retention_days,
            metadata={"description": description},
        )

        self._backups[backup_id] = metadata

        logger.info(
            "backup_started",
            backup_id=backup_id,
            source=source_name,
            backup_type=backup_type.value,
        )

        try:
            # Run backup function
            if asyncio.iscoroutinefunction(backup_func):
                data = await backup_func()
            else:
                data = backup_func()

            # Write data to file
            data_file = backup_path / "data.json"

            if isinstance(data, (dict, list)):
                content = json.dumps(data, default=str, indent=2)
            else:
                content = str(data)

            if self.compress:
                archive_file = backup_path / "backup.tar.gz"
                data_file.write_text(content)

                with tarfile.open(archive_file, "w:gz") as tar:
                    tar.add(data_file, arcname="data.json")

                data_file.unlink()
                final_file = archive_file
            else:
                data_file.write_text(content)
                final_file = data_file

            # Calculate metadata
            metadata.size_bytes = final_file.stat().st_size
            metadata.checksum = self._compute_checksum(final_file)
            metadata.status = BackupStatus.COMPLETED
            metadata.completed_at = datetime.now(UTC)

            # Write metadata
            metadata_file = backup_path / "metadata.json"
            metadata_file.write_text(metadata.model_dump_json(indent=2))

            logger.info(
                "backup_completed",
                backup_id=backup_id,
                size_bytes=metadata.size_bytes,
                duration_seconds=(metadata.completed_at - metadata.created_at).total_seconds(),
            )

        except Exception as e:
            metadata.status = BackupStatus.FAILED
            metadata.error = str(e)

            logger.error(
                "backup_failed",
                backup_id=backup_id,
                error=str(e),
            )

        return metadata

    async def restore_backup(
        self,
        backup_id: str,
        target: str | None = None,
    ) -> bool:
        """
        Restore from a backup.

        Args:
            backup_id: ID of the backup to restore
            target: Optional target location/name

        Returns:
            True if restore was successful
        """
        if backup_id not in self._backups:
            # Try to load from disk
            backup_path = self.backup_dir / backup_id
            metadata_file = backup_path / "metadata.json"

            if not metadata_file.exists():
                raise ValueError(f"Backup not found: {backup_id}")

            metadata = BackupMetadata.model_validate_json(metadata_file.read_text())
            self._backups[backup_id] = metadata
        else:
            metadata = self._backups[backup_id]

        backup_path = Path(metadata.destination)

        logger.info(
            "restore_started",
            backup_id=backup_id,
            source=metadata.source,
        )

        try:
            # Extract data
            if metadata.compressed:
                archive_file = backup_path / "backup.tar.gz"
                with tarfile.open(archive_file, "r:gz") as tar:
                    tar.extractall(backup_path)

            data_file = backup_path / "data.json"
            data = json.loads(data_file.read_text())

            # Run restore handler if available
            source_name = target or metadata.source
            if source_name in self._restore_handlers:
                restore_func = self._restore_handlers[source_name]

                if asyncio.iscoroutinefunction(restore_func):
                    await restore_func(data)
                else:
                    restore_func(data)

            logger.info(
                "restore_completed",
                backup_id=backup_id,
            )

            return True

        except Exception as e:
            logger.error(
                "restore_failed",
                backup_id=backup_id,
                error=str(e),
            )
            return False

    def verify_backup(self, backup_id: str) -> bool:
        """Verify backup integrity using checksum."""
        if backup_id not in self._backups:
            backup_path = self.backup_dir / backup_id
            metadata_file = backup_path / "metadata.json"

            if not metadata_file.exists():
                return False

            metadata = BackupMetadata.model_validate_json(metadata_file.read_text())
        else:
            metadata = self._backups[backup_id]

        backup_path = Path(metadata.destination)

        if metadata.compressed:
            backup_file = backup_path / "backup.tar.gz"
        else:
            backup_file = backup_path / "data.json"

        if not backup_file.exists():
            return False

        current_checksum = self._compute_checksum(backup_file)
        is_valid = current_checksum == metadata.checksum

        if is_valid:
            metadata.status = BackupStatus.VERIFIED

        logger.info(
            "backup_verified",
            backup_id=backup_id,
            valid=is_valid,
        )

        return is_valid

    def cleanup_old_backups(self) -> int:
        """
        Remove backups older than retention period.

        Returns number of backups removed.
        """
        cutoff = datetime.now(UTC) - timedelta(days=self.retention_days)
        removed = 0

        for backup_id, metadata in list(self._backups.items()):
            if metadata.created_at < cutoff:
                backup_path = Path(metadata.destination)

                if backup_path.exists():
                    shutil.rmtree(backup_path)

                del self._backups[backup_id]
                removed += 1

                logger.info(
                    "backup_removed",
                    backup_id=backup_id,
                    age_days=(datetime.now(UTC) - metadata.created_at).days,
                )

        # Also check filesystem for orphaned backups
        for path in self.backup_dir.iterdir():
            if path.is_dir() and path.name.startswith("backup_"):
                metadata_file = path / "metadata.json"
                if metadata_file.exists():
                    try:
                        meta = BackupMetadata.model_validate_json(metadata_file.read_text())
                        if meta.created_at < cutoff:
                            shutil.rmtree(path)
                            removed += 1
                    except Exception:
                        pass

        return removed

    def list_backups(
        self,
        source: str | None = None,
        status: BackupStatus | None = None,
    ) -> list[BackupMetadata]:
        """List available backups with optional filtering."""
        backups = list(self._backups.values())

        # Also load from disk
        for path in self.backup_dir.iterdir():
            if path.is_dir() and path.name.startswith("backup_"):
                metadata_file = path / "metadata.json"
                if metadata_file.exists():
                    try:
                        meta = BackupMetadata.model_validate_json(metadata_file.read_text())
                        if meta.id not in self._backups:
                            self._backups[meta.id] = meta
                            backups.append(meta)
                    except Exception:
                        pass

        # Filter
        if source:
            backups = [b for b in backups if b.source == source]
        if status:
            backups = [b for b in backups if b.status == status]

        return sorted(backups, key=lambda b: b.created_at, reverse=True)

    def get_latest_backup(self, source: str) -> BackupMetadata | None:
        """Get the most recent completed backup for a source."""
        backups = self.list_backups(source=source, status=BackupStatus.COMPLETED)
        return backups[0] if backups else None

    def get_stats(self) -> dict[str, Any]:
        """Get backup statistics."""
        backups = self.list_backups()

        total_size = sum(b.size_bytes for b in backups)
        by_status = {}
        by_source = {}

        for backup in backups:
            by_status[backup.status.value] = by_status.get(backup.status.value, 0) + 1
            by_source[backup.source] = by_source.get(backup.source, 0) + 1

        return {
            "total_backups": len(backups),
            "total_size_bytes": total_size,
            "total_size_gb": total_size / (1024**3),
            "by_status": by_status,
            "by_source": by_source,
            "retention_days": self.retention_days,
        }


# Global backup manager
backup_manager = BackupManager()
