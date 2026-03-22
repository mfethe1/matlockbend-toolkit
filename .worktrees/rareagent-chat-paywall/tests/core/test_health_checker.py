import asyncio
from datetime import UTC, datetime

import pytest


@pytest.mark.asyncio
async def test_health_checker_critical_unhealthy_marks_overall_unhealthy():
    from jiraflow.core.health import HealthChecker, HealthCheckResult, HealthStatus

    hc = HealthChecker()

    async def ok():
        return HealthCheckResult(name="db", status=HealthStatus.HEALTHY)

    async def bad():
        return HealthCheckResult(name="redis", status=HealthStatus.UNHEALTHY, message="down")

    hc.register_check("db", ok, critical=True)
    hc.register_check("redis", bad, critical=True)

    health = await hc.check_all(use_cache=False)

    assert health.status == HealthStatus.UNHEALTHY
    assert {c.name: c.status for c in health.checks} == {
        "db": HealthStatus.HEALTHY,
        "redis": HealthStatus.UNHEALTHY,
    }


@pytest.mark.asyncio
async def test_health_checker_non_critical_failure_marks_overall_degraded():
    from jiraflow.core.health import HealthChecker, HealthCheckResult, HealthStatus

    hc = HealthChecker()

    async def ok():
        return HealthCheckResult(name="db", status=HealthStatus.HEALTHY)

    async def optional_bad():
        return HealthCheckResult(name="sentry", status=HealthStatus.UNHEALTHY, message="boom")

    hc.register_check("db", ok, critical=True)
    hc.register_check("sentry", optional_bad, critical=False)

    health = await hc.check_all(use_cache=False)

    assert health.status == HealthStatus.DEGRADED


@pytest.mark.asyncio
async def test_health_checker_unknown_critical_treated_as_unhealthy():
    from jiraflow.core.health import HealthChecker, HealthCheckResult, HealthStatus

    hc = HealthChecker()

    async def unknown():
        return HealthCheckResult(name="db", status=HealthStatus.UNKNOWN, message="?")

    hc.register_check("db", unknown, critical=True)

    health = await hc.check_all(use_cache=False)

    assert health.status == HealthStatus.UNHEALTHY


@pytest.mark.asyncio
async def test_health_checker_caches_within_ttl(monkeypatch):
    from jiraflow.core.health import HealthChecker, HealthCheckResult, HealthStatus

    hc = HealthChecker()
    calls = {"n": 0}

    async def ok():
        calls["n"] += 1
        # ensure timestamp changes if called twice
        await asyncio.sleep(0)
        return HealthCheckResult(
            name="db",
            status=HealthStatus.HEALTHY,
            timestamp=datetime.now(UTC).isoformat(),
        )

    hc.register_check("db", ok, critical=True)

    # Make TTL large so cache is guaranteed to hit.
    monkeypatch.setattr(hc, "_cache_ttl", 999)

    h1 = await hc.check_all(use_cache=True)
    h2 = await hc.check_all(use_cache=True)

    assert calls["n"] == 1
    assert h2 is h1
