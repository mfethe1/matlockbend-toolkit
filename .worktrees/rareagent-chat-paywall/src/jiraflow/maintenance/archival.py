"""
Data archival and retention management.
"""

import asyncio
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from enum import Enum
from typing import Any

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()


class RetentionPeriod(str, Enum):
    """Standard retention periods."""

    DAYS_7 = "7d"
    DAYS_30 = "30d"
    DAYS_90 = "90d"
    DAYS_180 = "180d"
    DAYS_365 = "365d"
    YEARS_2 = "2y"
    YEARS_5 = "5y"
    YEARS_7 = "7y"
    FOREVER = "forever"


class ArchiveStatus(str, Enum):
    """Status of archived data."""

    ACTIVE = "active"  # In primary storage
    ARCHIVED = "archived"  # Moved to archive storage
    EXPIRED = "expired"  # Past retention, pending deletion
    DELETED = "deleted"  # Permanently removed


class DataClassification(str, Enum):
    """Data classification for compliance."""

    PUBLIC = "public"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"
    PII = "pii"  # Personally Identifiable Information
    PHI = "phi"  # Protected Health Information
    PCI = "pci"  # Payment Card Industry


class RetentionPolicy(BaseModel):
    """Retention policy for a data type."""

    name: str
    data_type: str
    classification: DataClassification = DataClassification.INTERNAL
    active_retention: str = "90d"  # Keep in primary storage
    archive_retention: str = "365d"  # Keep in archive
    total_retention: str = "7y"  # Total retention before deletion
    archive_after_days: int = 90
    delete_after_days: int = 2555  # ~7 years
    legal_hold: bool = False
    gdpr_applicable: bool = False
    hipaa_applicable: bool = False


class ArchiveRecord(BaseModel):
    """Record of archived data."""

    id: str
    data_type: str
    original_id: str
    archived_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime | None = None
    status: ArchiveStatus = ArchiveStatus.ARCHIVED
    storage_location: str = ""
    size_bytes: int = 0
    checksum: str = ""
    policy_name: str = ""
    metadata: dict[str, Any] = Field(default_factory=dict)


class ArchiveStats(BaseModel):
    """Statistics for archival operations."""

    total_archived: int = 0
    total_deleted: int = 0
    total_size_bytes: int = 0
    by_data_type: dict[str, int] = Field(default_factory=dict)
    by_status: dict[str, int] = Field(default_factory=dict)
    last_archive_run: datetime | None = None
    last_cleanup_run: datetime | None = None


class RetentionManager:
    """
    Data retention and archival management system.

    Features:
    - Configurable retention policies
    - Automatic archival
    - Compliance support (GDPR, HIPAA)
    - Legal hold management
    - Audit trail
    """

    def __init__(self):
        self._policies: dict[str, RetentionPolicy] = {}
        self._archives: dict[str, ArchiveRecord] = {}
        self._archive_handlers: dict[str, Callable] = {}
        self._delete_handlers: dict[str, Callable] = {}
        self._stats = ArchiveStats()

    def _parse_duration(self, duration: str) -> timedelta:
        """Parse duration string to timedelta."""
        if duration == "forever":
            return timedelta(days=36500)  # ~100 years

        value = int(duration[:-1])
        unit = duration[-1]

        if unit == "d":
            return timedelta(days=value)
        elif unit == "y":
            return timedelta(days=value * 365)
        else:
            return timedelta(days=value)

    def register_policy(self, policy: RetentionPolicy) -> None:
        """Register a retention policy."""
        self._policies[policy.name] = policy

        logger.info(
            "retention_policy_registered",
            name=policy.name,
            data_type=policy.data_type,
            archive_after_days=policy.archive_after_days,
            delete_after_days=policy.delete_after_days,
        )

    def register_handler(
        self,
        data_type: str,
        archive_func: Callable,
        delete_func: Callable | None = None,
    ) -> None:
        """Register archive/delete handlers for a data type."""
        self._archive_handlers[data_type] = archive_func
        if delete_func:
            self._delete_handlers[data_type] = delete_func

    def get_policy(self, name: str) -> RetentionPolicy | None:
        """Get a retention policy by name."""
        return self._policies.get(name)

    def get_policy_for_data_type(self, data_type: str) -> RetentionPolicy | None:
        """Get retention policy for a data type."""
        for policy in self._policies.values():
            if policy.data_type == data_type:
                return policy
        return None

    async def archive_data(
        self,
        data_type: str,
        data_id: str,
        data: Any,
        metadata: dict[str, Any] | None = None,
    ) -> ArchiveRecord | None:
        """
        Archive a piece of data.

        Args:
            data_type: Type of data being archived
            data_id: Original ID of the data
            data: The data to archive
            metadata: Optional metadata

        Returns:
            ArchiveRecord if successful
        """
        policy = self.get_policy_for_data_type(data_type)
        if not policy:
            logger.warning(
                "no_retention_policy",
                data_type=data_type,
            )
            return None

        # Check for legal hold
        if policy.legal_hold:
            logger.info(
                "legal_hold_active",
                data_type=data_type,
                data_id=data_id,
            )
            return None

        # Run archive handler
        handler = self._archive_handlers.get(data_type)
        if handler:
            try:
                if asyncio.iscoroutinefunction(handler):
                    storage_location = await handler(data_id, data)
                else:
                    storage_location = handler(data_id, data)
            except Exception as e:
                logger.error(
                    "archive_handler_failed",
                    data_type=data_type,
                    data_id=data_id,
                    error=str(e),
                )
                return None
        else:
            storage_location = f"archive/{data_type}/{data_id}"

        # Calculate expiration
        total_retention = self._parse_duration(policy.total_retention)
        expires_at = datetime.now(UTC) + total_retention

        # Create archive record
        import hashlib
        import json

        record = ArchiveRecord(
            id=f"archive_{data_type}_{data_id}",
            data_type=data_type,
            original_id=data_id,
            expires_at=expires_at,
            storage_location=storage_location,
            size_bytes=len(json.dumps(data, default=str)),
            checksum=hashlib.sha256(json.dumps(data, default=str).encode()).hexdigest()[:16],
            policy_name=policy.name,
            metadata=metadata or {},
        )

        self._archives[record.id] = record

        # Update stats
        self._stats.total_archived += 1
        self._stats.total_size_bytes += record.size_bytes
        self._stats.by_data_type[data_type] = self._stats.by_data_type.get(data_type, 0) + 1
        self._stats.by_status["archived"] = self._stats.by_status.get("archived", 0) + 1

        logger.info(
            "data_archived",
            data_type=data_type,
            data_id=data_id,
            expires_at=expires_at.isoformat(),
        )

        return record

    async def delete_expired(self) -> int:
        """
        Delete expired archived data.

        Returns count of deleted records.
        """
        now = datetime.now(UTC)
        deleted = 0

        for record_id, record in list(self._archives.items()):
            if record.expires_at and record.expires_at < now:
                # Check for legal hold
                policy = self._policies.get(record.policy_name)
                if policy and policy.legal_hold:
                    continue

                # Run delete handler
                handler = self._delete_handlers.get(record.data_type)
                if handler:
                    try:
                        if asyncio.iscoroutinefunction(handler):
                            await handler(record.original_id, record.storage_location)
                        else:
                            handler(record.original_id, record.storage_location)
                    except Exception as e:
                        logger.error(
                            "delete_handler_failed",
                            record_id=record_id,
                            error=str(e),
                        )
                        continue

                record.status = ArchiveStatus.DELETED
                self._stats.total_deleted += 1
                self._stats.by_status["deleted"] = self._stats.by_status.get("deleted", 0) + 1

                logger.info(
                    "archived_data_deleted",
                    record_id=record_id,
                    data_type=record.data_type,
                    original_id=record.original_id,
                )

                deleted += 1

        self._stats.last_cleanup_run = datetime.now(UTC)
        return deleted

    async def process_archival(self, data_type: str, cutoff_date: datetime) -> int:
        """
        Process archival for data older than cutoff date.

        This should be called by a scheduled job.
        Returns count of items archived.
        """
        # This would be implemented with actual data source queries
        # For now, just log and return 0
        logger.info(
            "archival_processing_started",
            data_type=data_type,
            cutoff_date=cutoff_date.isoformat(),
        )

        self._stats.last_archive_run = datetime.now(UTC)
        return 0

    def set_legal_hold(self, policy_name: str, enabled: bool) -> None:
        """Set legal hold status for a policy."""
        policy = self._policies.get(policy_name)
        if policy:
            policy.legal_hold = enabled

            logger.warning(
                "legal_hold_changed",
                policy_name=policy_name,
                enabled=enabled,
            )

    def get_compliance_report(self) -> dict[str, Any]:
        """Generate compliance report for auditing."""
        gdpr_policies = [p for p in self._policies.values() if p.gdpr_applicable]
        hipaa_policies = [p for p in self._policies.values() if p.hipaa_applicable]
        pii_policies = [
            p for p in self._policies.values() if p.classification == DataClassification.PII
        ]

        return {
            "generated_at": datetime.now(UTC).isoformat(),
            "total_policies": len(self._policies),
            "total_archived_records": len(self._archives),
            "gdpr": {
                "applicable_policies": len(gdpr_policies),
                "policy_names": [p.name for p in gdpr_policies],
            },
            "hipaa": {
                "applicable_policies": len(hipaa_policies),
                "policy_names": [p.name for p in hipaa_policies],
            },
            "pii_data": {
                "policies": len(pii_policies),
                "policy_names": [p.name for p in pii_policies],
            },
            "legal_holds": [p.name for p in self._policies.values() if p.legal_hold],
            "stats": self._stats.model_dump(),
        }

    def get_data_subject_records(self, subject_id: str) -> list[ArchiveRecord]:
        """Get all archived records for a data subject (GDPR)."""
        return [r for r in self._archives.values() if r.metadata.get("subject_id") == subject_id]

    async def delete_data_subject(self, subject_id: str) -> int:
        """Delete all data for a subject (GDPR right to erasure)."""
        records = self.get_data_subject_records(subject_id)
        deleted = 0

        for record in records:
            # Check for legal hold
            policy = self._policies.get(record.policy_name)
            if policy and policy.legal_hold:
                logger.warning(
                    "legal_hold_prevents_deletion",
                    subject_id=subject_id,
                    record_id=record.id,
                )
                continue

            handler = self._delete_handlers.get(record.data_type)
            if handler:
                try:
                    if asyncio.iscoroutinefunction(handler):
                        await handler(record.original_id, record.storage_location)
                    else:
                        handler(record.original_id, record.storage_location)
                except Exception as e:
                    logger.error(
                        "subject_deletion_failed",
                        subject_id=subject_id,
                        record_id=record.id,
                        error=str(e),
                    )
                    continue

            record.status = ArchiveStatus.DELETED
            deleted += 1

        logger.info(
            "data_subject_deleted",
            subject_id=subject_id,
            records_deleted=deleted,
        )

        return deleted


# Default retention policies
DEFAULT_POLICIES = [
    RetentionPolicy(
        name="tickets",
        data_type="ticket",
        classification=DataClassification.INTERNAL,
        archive_after_days=180,
        delete_after_days=2555,
    ),
    RetentionPolicy(
        name="audit_logs",
        data_type="audit_log",
        classification=DataClassification.CONFIDENTIAL,
        archive_after_days=365,
        delete_after_days=2555,
        gdpr_applicable=True,
    ),
    RetentionPolicy(
        name="user_data",
        data_type="user",
        classification=DataClassification.PII,
        archive_after_days=90,
        delete_after_days=365,
        gdpr_applicable=True,
    ),
    RetentionPolicy(
        name="billing_data",
        data_type="billing",
        classification=DataClassification.PCI,
        archive_after_days=365,
        delete_after_days=2555,
    ),
]

# Global retention manager
retention_manager = RetentionManager()

# Register default policies
for policy in DEFAULT_POLICIES:
    retention_manager.register_policy(policy)
