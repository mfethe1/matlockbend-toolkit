"""Tests for health checker configuration defaults."""

import pytest


@pytest.mark.asyncio
async def test_worker_is_not_critical_and_does_not_block_startup(monkeypatch):
    """Worker heartbeat should not block startup when degraded.

    Rationale: the API can come up and serve reads even if the background
    worker is temporarily down; startup probe should only require DB + Redis.
    """

    from jiraflow.core.health import HealthCheckResult, HealthStatus, create_health_checker

    async def ok_db() -> HealthCheckResult:
        return HealthCheckResult(name="database", status=HealthStatus.HEALTHY, message="ok")

    async def ok_redis() -> HealthCheckResult:
        return HealthCheckResult(name="redis", status=HealthStatus.HEALTHY, message="ok")

    async def degraded_worker() -> HealthCheckResult:
        return HealthCheckResult(name="worker", status=HealthStatus.DEGRADED, message="missing hb")

    # Patch the module-level functions used by create_health_checker.
    monkeypatch.setattr("jiraflow.core.health.check_database", ok_db)
    monkeypatch.setattr("jiraflow.core.health.check_redis", ok_redis)
    monkeypatch.setattr("jiraflow.core.health.check_worker", degraded_worker)

    checker = create_health_checker()

    # Private attribute, but we want to assert config intent.
    assert "worker" not in checker._critical_checks

    # Startup should succeed when critical deps are healthy.
    assert await checker.startup_check() is True
