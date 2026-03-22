import json

import pytest


def test_worker_settings_expose_cron_jobs_for_healthcheck():
    """Regression test for the "missing worker heartbeat" outage.

    The worker heartbeat is emitted via an ARQ periodic hook. If `cron_jobs`
    isn't bound on the settings class, workers can run but never refresh the
    Redis heartbeat key after the initial TTL expires.
    """

    from jiraflow.worker.settings import WorkerSettings

    assert hasattr(WorkerSettings, "functions")
    assert hasattr(WorkerSettings, "cron_jobs")
    assert WorkerSettings.cron_jobs, "Expected at least one cron job configured"

    names = {job.name for job in WorkerSettings.cron_jobs}
    assert "health_check" in names


@pytest.mark.asyncio
async def test_worker_healthcheck_writes_json_payload_to_redis_cache(init_cache):
    from jiraflow.core.cache import cache
    from jiraflow.worker.settings import WorkerSettings

    # Simulate an ARQ ctx without ctx['redis'] so we exercise the fallback
    # that uses the global CacheManager.
    await WorkerSettings.on_health_check({})

    for key in WorkerSettings.health_check_keys():
        payload = await cache.client.get(key)
        assert payload is not None, f"Expected heartbeat payload in redis key: {key}"
        data = json.loads(payload)
        assert "ts" in data
        assert "pid" in data
        assert data.get("queue") == WorkerSettings.queue_name
