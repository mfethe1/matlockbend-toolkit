"""
Health checks and readiness probes for system monitoring.
"""

import asyncio
import time
from collections.abc import Callable
from datetime import UTC, datetime
from enum import Enum
from typing import Any

import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger()


class HealthStatus(str, Enum):
    """Health check status."""

    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


class CheckResult(BaseModel):
    """Result of a health check."""

    name: str
    status: HealthStatus
    message: str = ""
    duration_ms: float = 0
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: dict[str, Any] = Field(default_factory=dict)


class HealthCheck:
    """
    A single health check.

    Usage:
        check = HealthCheck("database", check_database_connection)
        result = await check.run()
    """

    def __init__(
        self,
        name: str,
        check_func: Callable[[], Any],
        timeout: float = 5.0,
        critical: bool = True,
        interval: float = 30.0,
    ):
        self.name = name
        self.check_func = check_func
        self.timeout = timeout
        self.critical = critical
        self.interval = interval
        self._last_result: CheckResult | None = None
        self._last_check: datetime | None = None
        self._consecutive_failures = 0

    async def run(self) -> CheckResult:
        """Execute the health check."""
        start_time = time.time()

        try:
            if asyncio.iscoroutinefunction(self.check_func):
                result = await asyncio.wait_for(
                    self.check_func(),
                    timeout=self.timeout,
                )
            else:
                result = await asyncio.wait_for(
                    asyncio.get_event_loop().run_in_executor(None, self.check_func),
                    timeout=self.timeout,
                )

            duration_ms = (time.time() - start_time) * 1000

            # Determine status from result
            if isinstance(result, bool):
                status = HealthStatus.HEALTHY if result else HealthStatus.UNHEALTHY
                message = ""
            elif isinstance(result, tuple):
                status = result[0] if isinstance(result[0], HealthStatus) else HealthStatus.HEALTHY
                message = result[1] if len(result) > 1 else ""
            elif isinstance(result, dict):
                status = result.get("status", HealthStatus.HEALTHY)
                message = result.get("message", "")
            else:
                status = HealthStatus.HEALTHY
                message = str(result) if result else ""

            self._consecutive_failures = 0
            check_result = CheckResult(
                name=self.name,
                status=status,
                message=message,
                duration_ms=duration_ms,
            )

        except TimeoutError:
            duration_ms = (time.time() - start_time) * 1000
            self._consecutive_failures += 1

            check_result = CheckResult(
                name=self.name,
                status=HealthStatus.UNHEALTHY,
                message=f"Check timed out after {self.timeout}s",
                duration_ms=duration_ms,
            )

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            self._consecutive_failures += 1

            check_result = CheckResult(
                name=self.name,
                status=HealthStatus.UNHEALTHY,
                message=str(e),
                duration_ms=duration_ms,
            )

        self._last_result = check_result
        self._last_check = datetime.now(UTC)

        return check_result

    @property
    def last_result(self) -> CheckResult | None:
        """Get the last check result."""
        return self._last_result

    def is_stale(self) -> bool:
        """Check if the last result is stale."""
        if self._last_check is None:
            return True
        return (datetime.now(UTC) - self._last_check).total_seconds() > self.interval * 2


class HealthCheckRegistry:
    """
    Registry for managing multiple health checks.

    Features:
    - Register/unregister checks
    - Run all checks
    - Aggregate status
    - Kubernetes probe support
    """

    def __init__(self):
        self._checks: dict[str, HealthCheck] = {}
        self._startup_complete = False
        self._startup_time: datetime | None = None

    def register(
        self,
        name: str,
        check_func: Callable[[], Any],
        timeout: float = 5.0,
        critical: bool = True,
        interval: float = 30.0,
    ) -> HealthCheck:
        """Register a health check."""
        check = HealthCheck(
            name=name,
            check_func=check_func,
            timeout=timeout,
            critical=critical,
            interval=interval,
        )
        self._checks[name] = check

        logger.info("health_check_registered", name=name, critical=critical)
        return check

    def unregister(self, name: str) -> None:
        """Unregister a health check."""
        self._checks.pop(name, None)

    def mark_startup_complete(self) -> None:
        """Mark startup as complete."""
        self._startup_complete = True
        self._startup_time = datetime.now(UTC)
        logger.info("startup_complete")

    async def run_all(self, include_non_critical: bool = True) -> dict[str, CheckResult]:
        """Run all health checks."""
        results = {}

        tasks = []
        for name, check in self._checks.items():
            if check.critical or include_non_critical:
                tasks.append((name, check.run()))

        # Run checks concurrently
        for name, task in tasks:
            results[name] = await task

        return results

    async def get_health(self) -> tuple[HealthStatus, dict[str, Any]]:
        """
        Get overall health status.

        Returns tuple of (status, details).
        """
        results = await self.run_all()

        # Aggregate status
        critical_unhealthy = any(
            r.status == HealthStatus.UNHEALTHY
            for name, r in results.items()
            if self._checks[name].critical
        )

        any_degraded = any(r.status == HealthStatus.DEGRADED for r in results.values())

        if critical_unhealthy:
            overall_status = HealthStatus.UNHEALTHY
        elif any_degraded:
            overall_status = HealthStatus.DEGRADED
        else:
            overall_status = HealthStatus.HEALTHY

        details = {
            "status": overall_status.value,
            "timestamp": datetime.now(UTC).isoformat(),
            "checks": {
                name: {
                    "status": r.status.value,
                    "message": r.message,
                    "duration_ms": r.duration_ms,
                    "critical": self._checks[name].critical,
                }
                for name, r in results.items()
            },
        }

        return overall_status, details

    async def liveness_probe(self) -> tuple[bool, dict[str, Any]]:
        """
        Kubernetes liveness probe.

        Returns True if the application is running and not deadlocked.
        """
        # Basic liveness - just check we can respond
        return True, {
            "status": "alive",
            "timestamp": datetime.now(UTC).isoformat(),
        }

    async def readiness_probe(self) -> tuple[bool, dict[str, Any]]:
        """
        Kubernetes readiness probe.

        Returns True if the application is ready to receive traffic.
        """
        if not self._startup_complete:
            return False, {
                "status": "not_ready",
                "reason": "startup_incomplete",
            }

        status, details = await self.get_health()

        is_ready = status in (HealthStatus.HEALTHY, HealthStatus.DEGRADED)

        return is_ready, details

    async def startup_probe(self) -> tuple[bool, dict[str, Any]]:
        """
        Kubernetes startup probe.

        Returns True once startup is complete.
        """
        return self._startup_complete, {
            "startup_complete": self._startup_complete,
            "startup_time": self._startup_time.isoformat() if self._startup_time else None,
        }


# Common health check implementations
async def check_database(connection_pool: Any) -> tuple[HealthStatus, str]:
    """Check database connectivity."""
    try:
        async with connection_pool.acquire() as conn:
            await conn.execute("SELECT 1")
        return HealthStatus.HEALTHY, "Database connection OK"
    except Exception as e:
        return HealthStatus.UNHEALTHY, f"Database error: {e}"


async def check_redis(redis_client: Any) -> tuple[HealthStatus, str]:
    """Check Redis connectivity."""
    try:
        await redis_client.ping()
        return HealthStatus.HEALTHY, "Redis connection OK"
    except Exception as e:
        return HealthStatus.UNHEALTHY, f"Redis error: {e}"


def check_disk_space(min_free_gb: float = 1.0) -> tuple[HealthStatus, str]:
    """Check available disk space."""
    import shutil

    total, used, free = shutil.disk_usage("/")
    free_gb = free / (1024**3)

    if free_gb < min_free_gb:
        return HealthStatus.UNHEALTHY, f"Low disk space: {free_gb:.1f}GB free"
    elif free_gb < min_free_gb * 2:
        return HealthStatus.DEGRADED, f"Disk space warning: {free_gb:.1f}GB free"
    return HealthStatus.HEALTHY, f"Disk space OK: {free_gb:.1f}GB free"


def check_memory(max_percent: float = 90.0) -> tuple[HealthStatus, str]:
    """Check memory usage."""
    try:
        import psutil

        memory = psutil.virtual_memory()

        if memory.percent > max_percent:
            return HealthStatus.UNHEALTHY, f"High memory usage: {memory.percent:.1f}%"
        elif memory.percent > max_percent * 0.8:
            return HealthStatus.DEGRADED, f"Memory warning: {memory.percent:.1f}%"
        return HealthStatus.HEALTHY, f"Memory OK: {memory.percent:.1f}%"
    except ImportError:
        return HealthStatus.UNKNOWN, "psutil not available"


# Global health check registry
health_registry = HealthCheckRegistry()
