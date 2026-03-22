"""
ARQ worker settings for distributed task processing.
Configures Redis connection, job timeouts, and retry policies.
"""

from datetime import timedelta
from typing import Any

try:
    from arq.connections import RedisSettings
except ImportError:

    class RedisSettings:
        def __init__(self, **kwargs):
            pass


from redis.connection import parse_url

from jiraflow.core.config import settings


class WorkerSettings:
    """
    ARQ worker configuration.

    Features:
    - Redis connection with pooling
    - Job timeout and retry configuration
    - Health check integration
    - Graceful shutdown handling
    """

    # Redis connection settings
    _redis_conf = parse_url(settings.redis.url.get_secret_value())

    redis_settings = RedisSettings(
        host=_redis_conf.get("host", "localhost"),
        port=_redis_conf.get("port", 6379),
        database=_redis_conf.get("db", 0),
        password=_redis_conf.get("password"),
        ssl=_redis_conf.get("ssl", False),
        # Prevent indefinite hangs if Redis is unreachable but TCP is open.
        # arq>=0.26 uses `conn_timeout` (seconds) instead of redis-py socket timeouts.
        conn_timeout=5,
    )

    # Worker identification
    queue_name = "jiraflow:tasks"

    # Job execution settings
    max_jobs = 10  # Concurrent jobs per worker
    job_timeout = timedelta(minutes=30)  # Default job timeout
    max_tries = 3  # Retry attempts for failed jobs

    # Health check settings
    health_check_interval = 30  # Seconds between health checks

    # How long the Redis heartbeat key should live relative to the interval.
    # We intentionally keep this generous to avoid false "missing heartbeat"
    # alerts during brief CPU spikes / GC pauses / deploy jitter.
    # UPDATED 2026-02-14: Increased to 10x (5m) to tolerate heavy agent tasks.
    health_check_ttl_factor = 10

    # Separate from TTL: how old a heartbeat can be before we call it "stale"
    # (and mark the worker as degraded). Expressed as a fraction of the TTL.
    #
    # Example: interval=30s, ttl_factor=10 -> TTL=300s.
    # stale_factor=0.9 -> stale after ~270s (still before key expiry).
    health_check_stale_factor = 0.9

    # Legacy key (kept for backwards compatibility with older deploys)
    health_check_key = "jiraflow:worker:health"

    # Local file heartbeat for debugging/monitoring without Redis dependency
    health_check_file = "/tmp/jiraflow_worker_heartbeat"

    @classmethod
    def health_check_ttl_seconds(cls) -> int:
        """Compute the heartbeat TTL in seconds."""
        interval = int(getattr(cls, "health_check_interval", 30) or 30)
        factor = int(getattr(cls, "health_check_ttl_factor", 10) or 10)
        # Keep TTL comfortably above the write interval; minimum 30s.
        return max(interval * factor, 30)

    @classmethod
    def health_check_keys(cls) -> list[str]:
        """Return Redis keys to write worker heartbeats to.

        We write to an env-scoped key first to avoid collisions when multiple
        environments share a Redis instance (or when staging/prod are miswired).

        Keep the legacy key as a fallback so mixed-version deployments still
        report a heartbeat.
        """

        import re

        def _sanitize_env(value: object) -> str:
            """Normalize environment names for Redis key safety.

            We keep this intentionally conservative: lowercase, replace any
            run of non [a-z0-9_-] with a single underscore.
            """

            raw = str(value or "unknown").strip().lower()
            raw = re.sub(r"[^a-z0-9_-]+", "_", raw)
            return raw.strip("_") or "unknown"

        try:
            from jiraflow.core.config import settings

            env = _sanitize_env(getattr(settings, "environment", None))
        except Exception:
            env = "unknown"

        return [
            f"jiraflow:{env}:worker:health",
            cls.health_check_key,
        ]

    # Graceful shutdown
    allow_abort_jobs = True

    # Job-specific timeouts (override defaults)
    job_timeouts: dict[str, timedelta] = {
        "process_ticket": timedelta(minutes=60),
        "run_triage": timedelta(minutes=5),
        "process_ticket_created": timedelta(minutes=5),
        "run_autonomous_agent": timedelta(minutes=30),  # BLOCKER-002 Step 6
        "sync_jira_project": timedelta(minutes=30),
        "send_notification": timedelta(seconds=30),
        "process_webhook": timedelta(minutes=2),
    }

    # Retry delays (exponential backoff)
    retry_delays: dict[str, list[timedelta]] = {
        "process_ticket": [
            timedelta(seconds=30),
            timedelta(minutes=2),
            timedelta(minutes=10),
        ],
        "run_triage": [
            timedelta(seconds=10),
            timedelta(seconds=30),
            timedelta(minutes=1),
        ],
        "process_ticket_created": [
            timedelta(seconds=10),
            timedelta(seconds=30),
            timedelta(minutes=1),
        ],
        "run_autonomous_agent": [
            timedelta(minutes=1),
            timedelta(minutes=5),
            timedelta(minutes=15),
        ],
        "sync_jira_project": [
            timedelta(minutes=1),
            timedelta(minutes=5),
            timedelta(minutes=15),
        ],
    }

    @classmethod
    def get_functions(cls) -> list:
        """Get list of worker functions."""
        # Import stubs/placeholders for missing tasks
        from jiraflow.worker.framework_stubs import (
            process_webhook,
            send_notification,
        )
        from jiraflow.worker.tasks import (
            process_ticket,
            process_ticket_created,
            run_autonomous_agent,
            run_triage,
            sync_jira_project,
        )

        return [
            process_ticket,
            run_triage,
            process_ticket_created,
            run_autonomous_agent,
            sync_jira_project,
            send_notification,
            process_webhook,
        ]

    @staticmethod
    async def on_startup(ctx: dict[str, Any]) -> None:
        """Initialize worker resources on startup.

        Note: ARQ expects hook callables that accept a single `ctx` argument.
        Using `@staticmethod` avoids descriptor/classmethod binding quirks that
        can cause hooks to silently not run depending on the worker bootstrap.
        """
        import structlog

        from jiraflow.core.cache import cache
        from jiraflow.core.database import db

        logger = structlog.get_logger()
        logger.info("worker_starting")

        # Log worker context
        try:
            from jiraflow.core.config import settings
            env = getattr(settings, "environment", "unknown")
            logger.info("worker_config", env=env, keys=WorkerSettings.health_check_keys())
        except Exception:
            logger.warning("worker_config_failed")

        # Initialize database connection
        db.init()
        ctx["db"] = db

        # Initialize cache connection
        cache.init()
        ctx["cache"] = cache

        # Best-effort initial heartbeat so health checks don’t flap right after boot.
        try:
            await WorkerSettings.on_health_check(ctx)
        except Exception:
            logger.warning("worker_initial_healthcheck_failed")

        logger.info("worker_started")

    @staticmethod
    async def on_shutdown(ctx: dict[str, Any]) -> None:
        """Cleanup worker resources on shutdown."""
        import structlog

        logger = structlog.get_logger()
        logger.info("worker_shutting_down")

        # Close database connections
        if "db" in ctx:
            await ctx["db"].close()

        # Close cache connections
        if "cache" in ctx:
            await ctx["cache"].close()

        logger.info("worker_shutdown_complete")

    @staticmethod
    async def on_job_start(ctx: dict[str, Any]) -> None:
        """Called when a job starts."""
        import structlog

        logger = structlog.get_logger()
        logger.info(
            "job_started",
            job_id=ctx.get("job_id"),
            job_try=ctx.get("job_try"),
        )

    @staticmethod
    async def on_job_end(ctx: dict[str, Any]) -> None:
        """Called when a job ends."""
        import structlog

        logger = structlog.get_logger()
        # ARQ jobs commonly return None on success, so using result!=None
        # incorrectly marks successful jobs as failures in logs/metrics.
        exc = ctx.get("exception") or ctx.get("error")
        success = exc is None

        logger.info(
            "job_completed",
            job_id=ctx.get("job_id"),
            job_try=ctx.get("job_try"),
            success=success,
            error=str(exc) if exc else None,
        )

    @staticmethod
    async def on_health_check(ctx: dict[str, Any]) -> None:
        """Emit a worker heartbeat for API health endpoints.

        JiraFlow exposes a `/health/worker` probe that looks for `jiraflow:worker:health`.

        IMPORTANT: ARQ expects the periodic hook to be named `health_check`.
        We implement the logic in `on_health_check` (clearer intent), then call it
        from `health_check` below so the hook reliably runs in production.
        """
        from datetime import UTC, datetime

        # ARQ typically provides a raw Redis connection as ctx["redis"].
        # Some internal scripts/tests may provide a CacheManager as ctx["cache"].
        redis = ctx.get("redis")
        cache = ctx.get("cache")

        if redis is None and not cache:
            # In some ARQ entrypoints ctx may not include an initialized cache.
            # Fall back to the global CacheManager used by the API so the worker
            # heartbeat reliably updates Redis in production.
            from jiraflow.core.cache import cache as global_cache

            try:
                _ = global_cache.client
            except RuntimeError:
                global_cache.init()

            cache = global_cache

        import json
        import os
        import socket

        ttl_seconds = WorkerSettings.health_check_ttl_seconds()

        # JSON payload makes it much easier to debug worker stalls in Redis.
        # Use an explicit Z suffix for easier parsing in dashboards.
        ts = datetime.now(UTC).isoformat().replace("+00:00", "Z")

        payload_obj = {
            "ts": ts,
            "host": socket.gethostname(),
            "pid": os.getpid(),
            "queue": WorkerSettings.queue_name,
            # Extra debugging context (safe to expose):
            "env": getattr(settings, "environment", None),
            "version": getattr(settings, "app_version", None),
            "build_sha": getattr(settings, "build_sha", None),
        }
        payload = json.dumps(payload_obj, separators=(",", ":")).encode("utf-8")

        # NOTE: We intentionally bypass CacheManager namespacing here because the
        # health key is treated as a raw Redis key across the codebase.
        #
        # Write to both the env-scoped key and the legacy key for compatibility.
        import structlog
        import asyncio

        logger = structlog.get_logger()

        ok_keys: list[str] = []
        for key in WorkerSettings.health_check_keys():
            try:
                # Wrap in timeout to prevent hangs
                if redis is not None:
                    coro = redis.set(key, payload, ex=ttl_seconds)
                else:
                    # CacheManager path
                    coro = cache.client.set(key, payload, ex=ttl_seconds)

                await asyncio.wait_for(coro, timeout=5)
                ok_keys.append(key)
            except Exception as e:
                # Never let heartbeat write failures crash the worker loop.
                # A transient Redis hiccup shouldn’t turn into a permanent
                # "worker heartbeat missing" outage.
                logger.warning("worker_healthcheck_write_failed", key=key, error=str(e))

        # --- Local file heartbeat (robustness) ---
        try:
            with open(WorkerSettings.health_check_file, "w") as f:
                f.write(ts)
        except Exception as e:
            logger.warning("worker_healthcheck_file_failed", path=WorkerSettings.health_check_file, error=str(e))

        if ok_keys:
            # Info-level on success so production logs can confirm liveness.
            logger.info(
                "worker_healthcheck_emitted",
                keys=ok_keys,
                ttl_seconds=ttl_seconds,
                queue=WorkerSettings.queue_name,
                local_hb=WorkerSettings.health_check_file,
            )
        else:
            # If every key failed, that’s a stronger signal than individual warnings.
            logger.error(
                "worker_healthcheck_failed_all_keys",
                keys=list(WorkerSettings.health_check_keys()),
                ttl_seconds=ttl_seconds,
                queue=WorkerSettings.queue_name,
                local_hb=WorkerSettings.health_check_file,
            )

    @staticmethod
    async def health_check(ctx: dict[str, Any]) -> None:
        """ARQ periodic hook.

        ARQ expects a callable named exactly `health_check` that accepts `ctx`.
        Using a staticmethod ensures the worker bootstrap always sees a 1-arg
        callable (some ARQ boot paths read from the class dict directly).
        """

        await WorkerSettings.on_health_check(ctx)


# Export for ARQ CLI: arq jiraflow.worker.settings.WorkerSettings

# ARQ expects `functions` and `cron_jobs` to be plain attributes on the settings
# object. We bind both attributes at import time so production workers reliably:
#   - know which task functions they can execute
#   - run the periodic `health_check` hook on schedule

from arq import cron

def _build_cron_jobs():
    interval = int(getattr(WorkerSettings, "health_check_interval", 30))
    # Best-effort support for second-based intervals that evenly divide a minute.
    if 1 <= interval <= 60 and 60 % interval == 0:
        # arq normalizes iterables to a set internally (job.second becomes a set).
        # Use a set here to match arq's semantics and our unit tests.
        seconds = {s for s in range(0, 60, interval)}
        return [
            cron(
                WorkerSettings.health_check,
                name="health_check",
                second=seconds,
                run_at_startup=True,
            )
        ]

    # Fallback: run once per minute.
    return [cron(WorkerSettings.health_check, name="health_check", second={0})]

WorkerSettings.functions = WorkerSettings.get_functions()
WorkerSettings.cron_jobs = _build_cron_jobs()
