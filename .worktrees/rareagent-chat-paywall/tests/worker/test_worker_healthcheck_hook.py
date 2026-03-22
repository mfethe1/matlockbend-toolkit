import json

import pytest


class _FakeRedis:
    def __init__(self):
        self.set_calls = []
        self.client = self

    async def set(self, key: str, value: bytes, ex: int | None = None):
        self.set_calls.append({"key": key, "value": value, "ex": ex})


class _FakeCache:
    def __init__(self):
        self.client = _FakeRedis()

    def init(self):
        # Match CacheManager API
        return None


@pytest.mark.asyncio
async def test_worker_health_check_hook_writes_heartbeat_when_ctx_missing_cache(monkeypatch):
    from jiraflow.worker.settings import WorkerSettings

    fake_cache = _FakeCache()

    import jiraflow.core.cache as cache_mod

    monkeypatch.setattr(cache_mod, "cache", fake_cache)

    await WorkerSettings.on_health_check({})

    assert fake_cache.client.set_calls

    # We write to an env-scoped key (preferred) and a legacy key (compat).
    keys_written = {c["key"] for c in fake_cache.client.set_calls}
    assert WorkerSettings.health_check_key in keys_written

    # Validate the payload shape on one of the calls.
    call = fake_cache.client.set_calls[0]
    payload = json.loads(call["value"].decode("utf-8"))
    assert payload.get("queue") == WorkerSettings.queue_name
    assert isinstance(call["ex"], int)
    assert call["ex"] >= int(WorkerSettings.health_check_interval)


@pytest.mark.asyncio
async def test_worker_health_check_hook_prefers_ctx_redis(monkeypatch):
    from jiraflow.worker.settings import WorkerSettings

    # If ctx provides a raw redis connection, we should write to that instead of
    # falling back to the global cache manager.
    fake_redis = _FakeRedis()

    # Make the global cache path explode if used (proves we're using ctx["redis"]).
    import jiraflow.core.cache as cache_mod

    class _BoomCache:
        @property
        def client(self):
            raise AssertionError("global cache should not be used when ctx['redis'] is present")

    monkeypatch.setattr(cache_mod, "cache", _BoomCache())

    await WorkerSettings.on_health_check({"redis": fake_redis})

    assert fake_redis.set_calls
    keys_written = {c["key"] for c in fake_redis.set_calls}
    assert WorkerSettings.health_check_key in keys_written

    call = fake_redis.set_calls[0]
    payload = json.loads(call["value"].decode("utf-8"))
    assert payload.get("queue") == WorkerSettings.queue_name
