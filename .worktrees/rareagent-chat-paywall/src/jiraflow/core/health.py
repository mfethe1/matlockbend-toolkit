"""
Comprehensive health check system for all dependencies.
Supports Kubernetes liveness/readiness probes and detailed status reporting.
"""

import asyncio
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any

import httpx
import structlog

from jiraflow.core.config import settings

logger = structlog.get_logger()


class HealthStatus(str, Enum):
    """Health check status values."""

    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


@dataclass
class HealthCheckResult:
    """Result of a single health check."""

    name: str
    status: HealthStatus
    message: str = ""
    latency_ms: float = 0.0
    details: dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.now(UTC).isoformat())


@dataclass
class SystemHealth:
    """Overall system health status."""

    status: HealthStatus
    checks: list[HealthCheckResult]
    timestamp: str = field(default_factory=lambda: datetime.now(UTC).isoformat())
    version: str = "0.1.0"
    instance_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON response."""
        return {
            "status": self.status.value,
            "timestamp": self.timestamp,
            "version": self.version,
            "instance_id": self.instance_id,
            "checks": {
                check.name: {
                    "status": check.status.value,
                    "message": check.message,
                    "latency_ms": check.latency_ms,
                    "details": check.details,
                }
                for check in self.checks
            },
        }


class HealthChecker:
    """
    Comprehensive health check system.

    Features:
    - Multiple dependency checks (database, Redis, external APIs)
    - Configurable timeouts and thresholds
    - Caching to prevent thundering herd
    - Kubernetes probe support (liveness, readiness)
    - Detailed diagnostics
    """

    def __init__(self):
        self._checks: dict[str, Callable] = {}
        self._critical_checks: set[str] = set()
        self._cached_result: SystemHealth | None = None
        self._cache_ttl = 5  # seconds
        self._last_check: datetime | None = None
        self._instance_id: str = ""

    def set_instance_id(self, instance_id: str) -> None:
        """Set the instance identifier."""
        self._instance_id = instance_id

    def register_check(
        self,
        name: str,
        check_func: Callable[[], HealthCheckResult],
        critical: bool = True,
    ) -> None:
        """
        Register a health check function.

        Args:
            name: Check name
            check_func: Async function that returns HealthCheckResult
            critical: If True, failure marks overall status as unhealthy
        """
        self._checks[name] = check_func
        if critical:
            self._critical_checks.add(name)
        else:
            self._critical_checks.discard(name)

    async def check_all(self, use_cache: bool = True) -> SystemHealth:
        """
        Run all health checks.

        Args:
            use_cache: Use cached result if available

        Returns:
            SystemHealth with all check results
        """
        # Check cache
        if use_cache and self._cached_result and self._last_check:
            cache_age = (datetime.now(UTC) - self._last_check).total_seconds()
            if cache_age < self._cache_ttl:
                return self._cached_result

        # Run all checks concurrently
        results = await asyncio.gather(
            *[check() for check in self._checks.values()],
            return_exceptions=True,
        )

        check_results = []
        for name, result in zip(self._checks.keys(), results, strict=False):
            if isinstance(result, Exception):
                check_results.append(
                    HealthCheckResult(
                        name=name,
                        status=HealthStatus.UNHEALTHY,
                        message=str(result),
                    )
                )
            else:
                check_results.append(result)

        # Determine overall status
        # Critical failure: any critical check is UNHEALTHY or UNKNOWN
        critical_results = [r for r in check_results if r.name in self._critical_checks]
        non_critical_results = [r for r in check_results if r.name not in self._critical_checks]

        critical_statuses = [r.status for r in critical_results]
        non_critical_statuses = [r.status for r in non_critical_results]

        if any(s == HealthStatus.UNHEALTHY for s in critical_statuses):
            overall_status = HealthStatus.UNHEALTHY
        elif any(s == HealthStatus.UNKNOWN for s in critical_statuses):
            overall_status = HealthStatus.UNHEALTHY  # Treat unknown critical as unhealthy
        elif any(s == HealthStatus.DEGRADED for s in critical_statuses):
            overall_status = HealthStatus.DEGRADED
        elif any(s != HealthStatus.HEALTHY for s in non_critical_statuses):
            # Optional checks failing only makes the app "DEGRADED", not "UNHEALTHY"
            # This prevents 503 errors while still signaling issues.
            overall_status = HealthStatus.DEGRADED
        else:
            overall_status = HealthStatus.HEALTHY

        health = SystemHealth(
            status=overall_status,
            checks=check_results,
            instance_id=self._instance_id,
        )

        # Update cache
        self._cached_result = health
        self._last_check = datetime.now(UTC)

        return health

    async def liveness_check(self) -> bool:
        """
        Kubernetes liveness probe.

        Returns True if the application is running (not deadlocked).
        """
        # Simple check - can the event loop respond?
        try:
            await asyncio.wait_for(asyncio.sleep(0), timeout=1.0)
            return True
        except Exception:
            return False

    async def readiness_check(self) -> bool:
        """
        Kubernetes readiness probe.

        Returns True if the application is ready to serve traffic.
        """
        health = await self.check_all()
        return health.status in (HealthStatus.HEALTHY, HealthStatus.DEGRADED)

    async def startup_check(self) -> bool:
        """Kubernetes startup probe.

        Startup probes should answer: "Is the API process *ready to come up*?"

        In JiraFlow, some checks are intentionally *non-blocking* for API startup
        (e.g., background worker heartbeat, external APIs). Those can be degraded
        without preventing the API container from starting.

        Therefore, startup returns True when all *critical* checks are HEALTHY.
        """
        health = await self.check_all(use_cache=False)

        # Require only critical checks to be healthy for startup.
        critical = [c for c in health.checks if c.name in self._critical_checks]
        if not critical:
            return health.status == HealthStatus.HEALTHY

        for check in critical:
            if check.status != HealthStatus.HEALTHY:
                return False
        return True


# Default health check implementations
async def check_database() -> HealthCheckResult:
    """Check database connectivity."""
    from jiraflow.core.database import db

    start = datetime.now(UTC)
    try:
        result = await db.health_check()
        latency = (datetime.now(UTC) - start).total_seconds() * 1000

        if result["status"] == "healthy":
            return HealthCheckResult(
                name="database",
                status=HealthStatus.HEALTHY,
                message="Database connection pool active",
                latency_ms=latency,
                details=result,
            )
        else:
            return HealthCheckResult(
                name="database",
                status=HealthStatus.UNHEALTHY,
                message=result.get("error", "Unknown error"),
                latency_ms=latency,
            )
    except Exception as e:
        latency = (datetime.now(UTC) - start).total_seconds() * 1000
        return HealthCheckResult(
            name="database",
            status=HealthStatus.UNHEALTHY,
            message=str(e),
            latency_ms=latency,
        )


async def check_redis() -> HealthCheckResult:
    """Check Redis connectivity."""
    from jiraflow.core.cache import cache

    start = datetime.now(UTC)
    try:
        result = await cache.health_check()
        latency = (datetime.now(UTC) - start).total_seconds() * 1000

        if result["status"] == "healthy":
            return HealthCheckResult(
                name="redis",
                status=HealthStatus.HEALTHY,
                message="Redis connection active",
                latency_ms=latency,
                details=result,
            )
        else:
            return HealthCheckResult(
                name="redis",
                status=HealthStatus.UNHEALTHY,
                message=result.get("error", "Unknown error"),
                latency_ms=latency,
            )
    except Exception as e:
        latency = (datetime.now(UTC) - start).total_seconds() * 1000
        return HealthCheckResult(
            name="redis",
            status=HealthStatus.UNHEALTHY,
            message=str(e),
            latency_ms=latency,
        )


async def check_jira() -> HealthCheckResult:
    """Check Jira API connectivity (if configured)."""
    start = datetime.now(UTC)

    if not settings.jira.client_id:
        return HealthCheckResult(
            name="jira",
            status=HealthStatus.UNKNOWN,
            message="Jira integration not configured",
            latency_ms=0,
        )

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://api.atlassian.com/oauth/token/accessible-resources",
                timeout=5.0,
            )
            latency = (datetime.now(UTC) - start).total_seconds() * 1000

            # We expect 401 without auth, but that means API is reachable
            if response.status_code in (200, 401, 403):
                return HealthCheckResult(
                    name="jira",
                    status=HealthStatus.HEALTHY,
                    message="Jira API reachable",
                    latency_ms=latency,
                )
            else:
                return HealthCheckResult(
                    name="jira",
                    status=HealthStatus.DEGRADED,
                    message=f"Jira API returned {response.status_code}",
                    latency_ms=latency,
                )
    except Exception as e:
        latency = (datetime.now(UTC) - start).total_seconds() * 1000
        return HealthCheckResult(
            name="jira",
            status=HealthStatus.UNHEALTHY,
            message=str(e),
            latency_ms=latency,
        )


async def check_github() -> HealthCheckResult:
    """Check GitHub API connectivity (if configured)."""
    start = datetime.now(UTC)

    if not settings.github.app_id:
        return HealthCheckResult(
            name="github",
            status=HealthStatus.UNKNOWN,
            message="GitHub integration not configured",
            latency_ms=0,
        )

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://api.github.com/zen",
                timeout=5.0,
            )
            latency = (datetime.now(UTC) - start).total_seconds() * 1000

            if response.status_code == 200:
                return HealthCheckResult(
                    name="github",
                    status=HealthStatus.HEALTHY,
                    message="GitHub API reachable",
                    latency_ms=latency,
                )
            else:
                return HealthCheckResult(
                    name="github",
                    status=HealthStatus.DEGRADED,
                    message=f"GitHub API returned {response.status_code}",
                    latency_ms=latency,
                )
    except Exception as e:
        latency = (datetime.now(UTC) - start).total_seconds() * 1000
        return HealthCheckResult(
            name="github",
            status=HealthStatus.UNHEALTHY,
            message=str(e),
            latency_ms=latency,
        )


async def check_anthropic() -> HealthCheckResult:
    """Check Anthropic API connectivity (if configured)."""
    start = datetime.now(UTC)

    if not settings.ai.anthropic_api_key:
        return HealthCheckResult(
            name="anthropic",
            status=HealthStatus.UNKNOWN,
            message="Anthropic integration not configured",
            latency_ms=0,
        )

    try:
        async with httpx.AsyncClient() as client:
            # Use a minimal request to check API availability
            response = await client.get(
                "https://api.anthropic.com/v1/models",
                headers={
                    "x-api-key": settings.ai.anthropic_api_key.get_secret_value(),
                    "anthropic-version": "2023-06-01",
                },
                timeout=5.0,
            )
            latency = (datetime.now(UTC) - start).total_seconds() * 1000

            if response.status_code in (200, 401):  # 401 means API key invalid but reachable
                return HealthCheckResult(
                    name="anthropic",
                    status=HealthStatus.HEALTHY,
                    message="Anthropic API reachable",
                    latency_ms=latency,
                )
            else:
                return HealthCheckResult(
                    name="anthropic",
                    status=HealthStatus.DEGRADED,
                    message=f"Anthropic API returned {response.status_code}",
                    latency_ms=latency,
                )
    except Exception as e:
        latency = (datetime.now(UTC) - start).total_seconds() * 1000
        return HealthCheckResult(
            name="anthropic",
            status=HealthStatus.UNHEALTHY,
            message=str(e),
            latency_ms=latency,
        )


async def check_stripe() -> HealthCheckResult:
    """Check Stripe API connectivity (if configured)."""
    start = datetime.now(UTC)

    if not settings.billing.stripe_secret_key:
        return HealthCheckResult(
            name="stripe",
            status=HealthStatus.UNKNOWN,
            message="Stripe integration not configured",
            latency_ms=0,
        )

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://api.stripe.com/v1/balance",
                headers={
                    "Authorization": f"Bearer {settings.billing.stripe_secret_key.get_secret_value()}",
                },
                timeout=5.0,
            )
            latency = (datetime.now(UTC) - start).total_seconds() * 1000

            if response.status_code in (200, 401):
                return HealthCheckResult(
                    name="stripe",
                    status=HealthStatus.HEALTHY,
                    message="Stripe API reachable",
                    latency_ms=latency,
                )
            else:
                return HealthCheckResult(
                    name="stripe",
                    status=HealthStatus.DEGRADED,
                    message=f"Stripe API returned {response.status_code}",
                    latency_ms=latency,
                )
    except Exception as e:
        latency = (datetime.now(UTC) - start).total_seconds() * 1000
        return HealthCheckResult(
            name="stripe",
            status=HealthStatus.UNHEALTHY,
            message=str(e),
            latency_ms=latency,
        )


async def check_worker() -> HealthCheckResult:
    """Check ARQ worker status.

    We treat worker liveness as a *degraded* signal rather than a hard-unhealthy
    dependency: the API can still serve reads even if the background worker is
    down, but automation features will be impacted.

    The worker periodically writes a TTL'd JSON heartbeat payload into Redis.
    This check surfaces the payload (host/pid/queue/timestamp) to make it easy
    to debug "worker stalled" incidents.
    """

    from jiraflow.core.cache import cache
    from jiraflow.worker.settings import WorkerSettings

    # Ensure Redis cache is initialized for standalone health checks.
    # In production the API startup hook initializes it, but this endpoint can be
    # called during early boot or in isolated scripts/tests.
    try:
        _ = cache.client
    except RuntimeError:
        try:
            cache.init()
        except Exception as e:
            # Don't crash the health endpoint if Redis isn't configured yet.
            # Surface as a degraded worker signal (Redis health is reported by
            # the separate redis check).
            return HealthCheckResult(
                name="worker",
                status=HealthStatus.DEGRADED,
                message="Unable to initialize Redis cache for worker heartbeat check",
                details={"init_error": str(e)},
            )

    start = datetime.now(UTC)
    try:
        worker_keys = WorkerSettings.health_check_keys()
        worker_key_used: str | None = None
        worker_info = None
        ttl: int | None = None

        # Redis calls can hang indefinitely if the socket is half-open.
        # Wrap GET/TTL in a short timeout so `/health/worker` stays responsive.
        async def _redis_call(coro, *, timeout_seconds: float = 2.0):
            return await asyncio.wait_for(coro, timeout=timeout_seconds)

        # Try env-scoped key first, then the legacy key.
        for candidate in worker_keys:
            try:
                worker_info = await _redis_call(cache.client.get(candidate))
            except Exception as e:
                # Treat as missing heartbeat (Redis health is checked elsewhere).
                worker_info = None
                logger.warning("worker_healthcheck_redis_get_failed", key=candidate, error=str(e))

            if worker_info:
                worker_key_used = candidate
                try:
                    ttl_fn = getattr(cache.client, "ttl", None)
                    if callable(ttl_fn):
                        ttl = await _redis_call(ttl_fn(candidate))
                        # Redis semantics: -2 = key missing, -1 = no expiry.
                        # Those aren't useful as "seconds remaining" in status output.
                        if isinstance(ttl, (int, float)) and ttl < 0:
                            ttl = None
                except Exception:
                    ttl = None
                break

        if worker_key_used is None:
            # No heartbeat found under any key; best-effort TTL on the primary key.
            try:
                ttl_fn = getattr(cache.client, "ttl", None)
                if callable(ttl_fn) and worker_keys:
                    ttl = await _redis_call(ttl_fn(worker_keys[0]))
                    if isinstance(ttl, (int, float)) and ttl < 0:
                        ttl = None
            except Exception:
                ttl = None

        latency = (datetime.now(UTC) - start).total_seconds() * 1000

        if not worker_info:
            details: dict[str, Any] = {
                "redis_keys_tried": worker_keys,
            }
            if ttl is not None:
                details["redis_ttl_seconds"] = ttl

            # Fallback: the worker also writes a local timestamp file.
            # This is useful when Redis is briefly unavailable but the worker
            # is still running.
            try:
                import os

                hb_path = getattr(WorkerSettings, "health_check_file", None)
                if hb_path and os.path.exists(hb_path):
                    try:
                        with open(hb_path) as f:
                            hb_ts = f.read().strip()
                        details["local_heartbeat_path"] = hb_path
                        details["local_heartbeat_ts"] = hb_ts

                        # Best-effort age check (similar to Redis heartbeat staleness).
                        last = datetime.fromisoformat(hb_ts.replace("Z", "+00:00"))
                        if last.tzinfo is None:
                            last = last.replace(tzinfo=UTC)
                        age_seconds = (datetime.now(UTC) - last).total_seconds()
                        details["local_age_seconds"] = round(age_seconds, 3)

                        interval = float(getattr(WorkerSettings, "health_check_interval", 30) or 30)
                        max_age = interval * 4
                        details["local_max_age_seconds"] = max_age

                        if age_seconds < max_age:
                            return HealthCheckResult(
                                name="worker",
                                status=HealthStatus.DEGRADED,
                                message=(
                                    "No worker heartbeat in Redis; local heartbeat file is fresh "
                                    f"({round(age_seconds, 1)}s < {round(max_age, 1)}s)"
                                ),
                                latency_ms=latency,
                                details=details,
                            )
                    except Exception as e:
                        details["local_heartbeat_error"] = str(e)
            except Exception:
                # Never let a debug fallback break the health check.
                pass

            return HealthCheckResult(
                name="worker",
                status=HealthStatus.DEGRADED,
                message=f"No worker heartbeat detected (tried: {', '.join(worker_keys)})",
                latency_ms=latency,
                details=details,
            )

        # Decode JSON payload. If we can't parse it (or it has no timestamp),
        # treat the worker as degraded: the key exists, but we can't reason about
        # freshness.
        details: dict[str, Any] = {"redis_key": worker_key_used, "redis_keys_tried": worker_keys}
        if ttl is not None:
            details["redis_ttl_seconds"] = ttl

        age_seconds: float | None = None
        ts_ok = False
        try:
            import json

            raw = worker_info.decode("utf-8") if isinstance(worker_info, (bytes, bytearray)) else str(worker_info)
            payload = json.loads(raw)
            details.update(payload)

            ts = payload.get("ts")
            if ts:
                try:
                    last = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                    # If producer wrote a naive timestamp (no tzinfo), assume UTC.
                    if last.tzinfo is None:
                        last = last.replace(tzinfo=UTC)
                    age_seconds = (datetime.now(UTC) - last).total_seconds()
                    details["age_seconds"] = round(age_seconds, 3)
                    ts_ok = True
                except Exception:
                    details["ts_parse_error"] = True
            else:
                details["ts_missing"] = True
        except Exception:
            details["payload_unparseable"] = True
            details["payload_bytes"] = len(worker_info) if isinstance(worker_info, (bytes, bytearray)) else None

        if not ts_ok:
            return HealthCheckResult(
                name="worker",
                status=HealthStatus.DEGRADED,
                message="Worker heartbeat payload missing/invalid timestamp",
                latency_ms=latency,
                details=details,
            )

        # Even if the Redis key exists, treat an old heartbeat as degraded.
        # TTL should normally prevent this, but explicit age checking avoids
        # false-healthy cases if Redis expiry is misconfigured.
        # Staleness threshold: be tolerant of brief stalls, but still flag
        # a worker that has stopped updating even if the Redis TTL is generous.
        #
        # We intentionally keep the Redis TTL higher than the write interval
        # (see `health_check_ttl_factor`) to avoid false "missing heartbeat"
        # alerts due to deploy jitter / GC pauses.
        #
        # For *staleness*, we want a tighter bound so a wedged worker doesn't
        # look healthy for the full TTL window.
        interval = float(getattr(WorkerSettings, "health_check_interval", 30) or 30)
        ttl_seconds = float(WorkerSettings.health_check_ttl_seconds())

        # Staleness threshold: we want this to be *more tolerant* than the raw
        # write interval (to avoid false alerts during deploy jitter / pauses),
        # but still less than the Redis TTL so a totally wedged worker can be
        # flagged before the key expires.
        stale_factor = float(getattr(WorkerSettings, "health_check_stale_factor", 0.9) or 0.9)
        # Cap max_age to ~4x the heartbeat interval so we still flag a wedged
        # worker quickly, but avoid false "stale" alerts during deploy jitter /
        # occasional pauses.
        max_age = min(ttl_seconds * stale_factor, interval * 4)

        details["max_age_seconds"] = max_age
        details["ttl_seconds"] = ttl_seconds
        details["interval_seconds"] = interval
        details["stale_factor"] = stale_factor
        if age_seconds is not None and age_seconds >= max_age:
            return HealthCheckResult(
                name="worker",
                status=HealthStatus.DEGRADED,
                message=f"Worker heartbeat is stale ({round(age_seconds, 1)}s > {round(max_age, 1)}s)",
                latency_ms=latency,
                details=details,
            )

        return HealthCheckResult(
            name="worker",
            status=HealthStatus.HEALTHY,
            message="Worker heartbeat present",
            latency_ms=latency,
            details=details,
        )

    except Exception as e:
        latency = (datetime.now(UTC) - start).total_seconds() * 1000
        return HealthCheckResult(
            name="worker",
            status=HealthStatus.UNHEALTHY,
            message=str(e),
            latency_ms=latency,
        )


def create_health_checker() -> HealthChecker:
    """Create and configure the health checker with all checks."""
    checker = HealthChecker()

    # Register core dependency checks (blocking)
    checker.register_check("database", check_database, critical=True)
    checker.register_check("redis", check_redis, critical=True)

    # The worker heartbeat is important for automation, but should NOT block
    # API startup (k8s startup probe) or hard-fail the service.
    checker.register_check("worker", check_worker, critical=False)

    # Register external API checks (non-blocking)
    # Failure in these results in 200 OK + "degraded" status.
    checker.register_check("jira", check_jira, critical=False)
    checker.register_check("github", check_github, critical=False)
    checker.register_check("anthropic", check_anthropic, critical=False)
    checker.register_check("stripe", check_stripe, critical=False)

    return checker


# Global health checker instance
health_checker = create_health_checker()
