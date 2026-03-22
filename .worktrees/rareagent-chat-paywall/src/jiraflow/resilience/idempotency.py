"""
Idempotency layer for safe request retries.
"""

import asyncio
import hashlib
import json
import time
from collections.abc import Callable
from datetime import UTC, datetime
from enum import Enum
from functools import wraps
from typing import Any, TypeVar
from uuid import UUID

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()

T = TypeVar("T")


class IdempotencyStatus(str, Enum):
    """Status of an idempotent operation."""

    PENDING = "pending"  # Operation in progress
    COMPLETED = "completed"  # Operation completed successfully
    FAILED = "failed"  # Operation failed


class IdempotencyRecord(BaseModel):
    """Record of an idempotent operation."""

    idempotency_key: str
    status: IdempotencyStatus = IdempotencyStatus.PENDING
    request_hash: str
    response: Any = None
    error: str | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None
    ttl_seconds: int = 86400  # 24 hours default
    request_path: str | None = None
    request_method: str | None = None


class IdempotencyConflictError(Exception):
    """Raised when idempotency key is reused with different request."""

    def __init__(self, key: str, original_hash: str, new_hash: str):
        self.key = key
        self.original_hash = original_hash
        self.new_hash = new_hash
        super().__init__(f"Idempotency key '{key}' already used with different request")


class IdempotencyInProgressError(Exception):
    """Raised when same idempotent request is already in progress."""

    def __init__(self, key: str, started_at: datetime):
        self.key = key
        self.started_at = started_at
        super().__init__(f"Idempotent request '{key}' already in progress since {started_at}")


class IdempotencyManager:
    """
    Manager for idempotent operations.

    Ensures that retried requests with the same idempotency key
    return the same result without re-executing the operation.

    Features:
    - Request deduplication
    - In-progress detection
    - Result caching
    - Request hash verification
    - TTL-based expiration
    """

    def __init__(
        self,
        default_ttl: int = 86400,  # 24 hours
        lock_timeout: int = 30,  # seconds
    ):
        self.default_ttl = default_ttl
        self.lock_timeout = lock_timeout
        self._records: dict[str, IdempotencyRecord] = {}
        self._locks: dict[str, asyncio.Lock] = {}

    def _get_lock(self, key: str) -> asyncio.Lock:
        """Get or create a lock for a key."""
        if key not in self._locks:
            self._locks[key] = asyncio.Lock()
        return self._locks[key]

    def _compute_request_hash(self, request_data: Any) -> str:
        """Compute hash of request data for verification."""
        serialized = json.dumps(request_data, sort_keys=True, default=str)
        return hashlib.sha256(serialized.encode()).hexdigest()

    async def check_and_lock(
        self,
        idempotency_key: str,
        request_data: Any,
        ttl: int | None = None,
    ) -> IdempotencyRecord | None:
        """
        Check if operation already exists and lock for new execution.

        Returns:
            Existing record if operation was completed/failed,
            None if operation should proceed (lock acquired)

        Raises:
            IdempotencyConflictError: If key used with different request
            IdempotencyInProgressError: If same request already in progress
        """
        lock = self._get_lock(idempotency_key)
        request_hash = self._compute_request_hash(request_data)

        async with lock:
            # Check existing record
            record = self._records.get(idempotency_key)

            if record:
                # Verify request hash matches
                if record.request_hash != request_hash:
                    raise IdempotencyConflictError(
                        idempotency_key,
                        record.request_hash,
                        request_hash,
                    )

                # Check if expired
                age = (datetime.now(UTC) - record.created_at).total_seconds()
                if age > record.ttl_seconds:
                    # Expired, allow new operation
                    del self._records[idempotency_key]
                    record = None

                elif record.status == IdempotencyStatus.PENDING:
                    # Still in progress
                    raise IdempotencyInProgressError(
                        idempotency_key,
                        record.created_at,
                    )

                elif record.status in [IdempotencyStatus.COMPLETED, IdempotencyStatus.FAILED]:
                    # Return cached result
                    logger.info(
                        "idempotency_cache_hit",
                        key=idempotency_key,
                        status=record.status.value,
                    )
                    return record

            # Create new pending record
            new_record = IdempotencyRecord(
                idempotency_key=idempotency_key,
                status=IdempotencyStatus.PENDING,
                request_hash=request_hash,
                ttl_seconds=ttl or self.default_ttl,
            )
            self._records[idempotency_key] = new_record

            logger.info(
                "idempotency_operation_started",
                key=idempotency_key,
            )

            return None

    async def complete(
        self,
        idempotency_key: str,
        response: Any,
    ) -> IdempotencyRecord:
        """Mark operation as completed with response."""
        lock = self._get_lock(idempotency_key)

        async with lock:
            record = self._records.get(idempotency_key)
            if not record:
                raise ValueError(f"No record found for key: {idempotency_key}")

            record.status = IdempotencyStatus.COMPLETED
            record.response = response
            record.completed_at = datetime.now(UTC)

            logger.info(
                "idempotency_operation_completed",
                key=idempotency_key,
            )

            return record

    async def fail(
        self,
        idempotency_key: str,
        error: str,
    ) -> IdempotencyRecord:
        """Mark operation as failed with error."""
        lock = self._get_lock(idempotency_key)

        async with lock:
            record = self._records.get(idempotency_key)
            if not record:
                raise ValueError(f"No record found for key: {idempotency_key}")

            record.status = IdempotencyStatus.FAILED
            record.error = error
            record.completed_at = datetime.now(UTC)

            logger.info(
                "idempotency_operation_failed",
                key=idempotency_key,
                error=error,
            )

            return record

    async def execute(
        self,
        idempotency_key: str,
        request_data: Any,
        func: Callable[..., T],
        *args,
        **kwargs,
    ) -> T:
        """
        Execute a function with idempotency guarantees.

        If the same idempotency key was used before with the same request,
        returns the cached response without re-executing.
        """
        # Check for existing result
        existing = await self.check_and_lock(idempotency_key, request_data)

        if existing:
            if existing.status == IdempotencyStatus.COMPLETED:
                return existing.response
            elif existing.status == IdempotencyStatus.FAILED:
                raise Exception(existing.error)

        # Execute operation
        try:
            if asyncio.iscoroutinefunction(func):
                result = await func(*args, **kwargs)
            else:
                result = func(*args, **kwargs)

            await self.complete(idempotency_key, result)
            return result

        except Exception as e:
            await self.fail(idempotency_key, str(e))
            raise

    def cleanup_expired(self) -> int:
        """Remove expired records. Returns count of removed records."""
        now = datetime.now(UTC)
        expired_keys = []

        for key, record in self._records.items():
            age = (now - record.created_at).total_seconds()
            if age > record.ttl_seconds:
                expired_keys.append(key)

        for key in expired_keys:
            del self._records[key]
            self._locks.pop(key, None)

        if expired_keys:
            logger.info(
                "idempotency_cleanup",
                removed_count=len(expired_keys),
            )

        return len(expired_keys)

    def get_stats(self) -> dict[str, Any]:
        """Get idempotency statistics."""
        by_status = {}
        for record in self._records.values():
            by_status[record.status.value] = by_status.get(record.status.value, 0) + 1

        return {
            "total_records": len(self._records),
            "by_status": by_status,
            "active_locks": len(self._locks),
        }


def idempotent(
    key_func: Callable[..., str] | None = None,
    ttl: int = 86400,
):
    """
    Decorator to make a function idempotent.

    Usage:
        @idempotent(key_func=lambda ticket_id: f"create_pr:{ticket_id}")
        async def create_pr(ticket_id: str):
            ...
    """

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> T:
            # Generate idempotency key
            if key_func:
                key = key_func(*args, **kwargs)
            else:
                # Default: use function name and args hash
                args_hash = hashlib.md5(
                    json.dumps([args, kwargs], sort_keys=True, default=str).encode()
                ).hexdigest()[:16]
                key = f"{func.__name__}:{args_hash}"

            # Build request data for hash verification
            request_data = {
                "function": func.__name__,
                "args": args,
                "kwargs": kwargs,
            }

            return await idempotency_manager.execute(
                key,
                request_data,
                func,
                *args,
                **kwargs,
            )

        return wrapper

    return decorator


def generate_idempotency_key(
    user_id: str | UUID,
    action: str,
    resource_id: str | None = None,
) -> str:
    """
    Generate a standardized idempotency key.

    Format: {user_id}:{action}:{resource_id}:{timestamp_bucket}
    """
    # 5-minute bucket to allow reasonable retry window
    bucket = int(time.time() / 300)

    parts = [str(user_id), action]
    if resource_id:
        parts.append(resource_id)
    parts.append(str(bucket))

    return ":".join(parts)


# Global idempotency manager
idempotency_manager = IdempotencyManager()
