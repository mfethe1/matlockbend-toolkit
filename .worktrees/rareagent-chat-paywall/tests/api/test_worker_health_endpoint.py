import pytest


@pytest.mark.asyncio
async def test_worker_health_endpoint_200_when_heartbeat_present(async_client):
    from jiraflow.core.cache import cache
    from jiraflow.worker.settings import WorkerSettings

    class CacheWrapper:
        client = cache.client

    await WorkerSettings.on_health_check({"cache": CacheWrapper()})

    resp = await async_client.get("/health/worker")
    assert resp.status_code == 200
    data = resp.json()

    assert data["status"] == "healthy"
    assert "heartbeat" in data["message"].lower()
    assert "redis_keys_tried" in data["details"]
    # The worker writes heartbeats to an env-scoped key first, then the legacy key.
    assert data["details"]["redis_key"] in WorkerSettings.health_check_keys()
    assert data["details"]["queue"] == WorkerSettings.queue_name


@pytest.mark.asyncio
async def test_worker_health_endpoint_503_when_missing(async_client):
    resp = await async_client.get("/health/worker")
    assert resp.status_code == 503
    data = resp.json()
    assert data["status"] in ("degraded", "unhealthy")
