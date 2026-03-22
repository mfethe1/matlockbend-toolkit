import json
from datetime import UTC, datetime, timedelta

import pytest


class _FakeRedis:
    """Minimal async redis stub for worker heartbeat tests.

    Supports either a single value returned for all keys *or* a per-key mapping.
    Captures which keys were requested so tests can assert key priority.
    """

    def __init__(
        self,
        value: bytes | None = None,
        *,
        values_by_key: dict[str, bytes] | None = None,
        ttl_seconds: int | None = 30,
    ):
        self._value = value
        self._values_by_key = values_by_key or {}
        self._ttl_seconds = ttl_seconds
        self.keys_requested: list[str] = []

    async def get(self, key: str):
        self.keys_requested.append(key)
        if key in self._values_by_key:
            return self._values_by_key[key]
        return self._value

    async def ttl(self, key: str):
        # Mirror redis-py semantics loosely:
        # -2 = key does not exist, -1 = no expiry
        val = self._values_by_key.get(key, self._value)
        return -2 if val is None else (self._ttl_seconds if self._ttl_seconds is not None else -1)


class _FakeCache:
    def __init__(
        self,
        value: bytes | None = None,
        *,
        values_by_key: dict[str, bytes] | None = None,
        ttl_seconds: int | None = 30,
    ):
        self.client = _FakeRedis(value, values_by_key=values_by_key, ttl_seconds=ttl_seconds)


@pytest.mark.asyncio
async def test_check_worker_missing_heartbeat(monkeypatch):
    from jiraflow.core import health as health_mod
    import jiraflow.core.cache as cache_mod

    # When the key is missing, Redis TTL typically returns -2.
    # The health check should omit that instead of reporting a confusing negative.
    monkeypatch.setattr(cache_mod, "cache", _FakeCache(None))

    result = await health_mod.check_worker()

    assert result.name == "worker"
    assert result.status.value == "degraded"
    assert "No worker heartbeat" in result.message
    assert not result.details or "redis_ttl_seconds" not in result.details


@pytest.mark.asyncio
async def test_check_worker_stale_heartbeat_is_degraded(monkeypatch):
    from jiraflow.core import health as health_mod
    from jiraflow.worker.settings import WorkerSettings

    # Stale threshold is capped at min(ttl*stale_factor, interval*4).
    # Use an age comfortably beyond that cap.
    ts = (datetime.now(UTC) - timedelta(seconds=WorkerSettings.health_check_interval * 5)).isoformat()
    payload = json.dumps({"ts": ts, "host": "test", "pid": 123, "queue": "q"}).encode("utf-8")

    import jiraflow.core.cache as cache_mod

    monkeypatch.setattr(cache_mod, "cache", _FakeCache(payload))

    result = await health_mod.check_worker()

    assert result.name == "worker"
    assert result.status.value == "degraded"
    assert "stale" in result.message
    assert result.details and result.details.get("age_seconds") is not None


@pytest.mark.asyncio
async def test_check_worker_fresh_heartbeat_is_healthy(monkeypatch):
    from jiraflow.core import health as health_mod

    ts = datetime.now(UTC).isoformat()
    payload = json.dumps({"ts": ts, "host": "test", "pid": 123, "queue": "q"}).encode("utf-8")

    import jiraflow.core.cache as cache_mod

    monkeypatch.setattr(cache_mod, "cache", _FakeCache(payload))

    result = await health_mod.check_worker()

    assert result.name == "worker"
    assert result.status.value == "healthy"


@pytest.mark.asyncio
async def test_check_worker_naive_timestamp_assumes_utc(monkeypatch):
    """Regression: allow worker heartbeats that omit timezone info.

    Some producers (or manual debugging writes) may emit an ISO timestamp
    without a timezone suffix. We should treat it as UTC instead of marking the
    worker degraded due to a tz-aware subtraction error.
    """

    from jiraflow.core import health as health_mod

    # Naive ISO timestamp (no 'Z' or offset).
    ts = datetime.utcnow().replace(microsecond=0).isoformat()
    payload = json.dumps({"ts": ts, "host": "test", "pid": 123, "queue": "q"}).encode("utf-8")

    import jiraflow.core.cache as cache_mod

    monkeypatch.setattr(cache_mod, "cache", _FakeCache(payload))

    result = await health_mod.check_worker()

    assert result.name == "worker"
    assert result.status.value == "healthy"


@pytest.mark.asyncio
async def test_check_worker_missing_timestamp_is_degraded(monkeypatch):
    from jiraflow.core import health as health_mod

    payload = json.dumps({"host": "test", "pid": 123, "queue": "q"}).encode("utf-8")

    import jiraflow.core.cache as cache_mod

    monkeypatch.setattr(cache_mod, "cache", _FakeCache(payload))

    result = await health_mod.check_worker()

    assert result.name == "worker"
    assert result.status.value == "degraded"
    assert "timestamp" in result.message.lower()


@pytest.mark.asyncio
async def test_check_worker_prefers_env_scoped_key_over_legacy(monkeypatch):
    """Regression test: env-scoped heartbeat key should win when both exist."""

    from jiraflow.core import health as health_mod
    from jiraflow.worker.settings import WorkerSettings

    ts = datetime.now(UTC).isoformat()
    env_payload = json.dumps({"ts": ts, "host": "env", "pid": 1, "queue": "q"}).encode("utf-8")
    legacy_payload = json.dumps({"ts": ts, "host": "legacy", "pid": 2, "queue": "q"}).encode("utf-8")

    keys = WorkerSettings.health_check_keys()
    assert len(keys) >= 2

    import jiraflow.core.cache as cache_mod

    fake_cache = _FakeCache(values_by_key={keys[0]: env_payload, keys[1]: legacy_payload})
    monkeypatch.setattr(cache_mod, "cache", fake_cache)

    result = await health_mod.check_worker()

    assert result.status.value == "healthy"
    assert result.details
    assert result.details.get("redis_key") == keys[0]
    assert result.details.get("host") == "env"

    # Also assert the code tried the env key first.
    assert fake_cache.client.keys_requested[0] == keys[0]


@pytest.mark.asyncio
async def test_check_worker_missing_redis_but_fresh_local_file(monkeypatch, tmp_path):
    """If Redis heartbeat is missing but the worker wrote a recent local file,
    we should surface that as *degraded* (not missing) to aid debugging.
    """

    from jiraflow.core import health as health_mod
    from jiraflow.worker.settings import WorkerSettings

    hb_path = tmp_path / "jiraflow_worker_heartbeat"
    hb_path.write_text(datetime.now(UTC).isoformat())

    # Force Redis miss.
    import jiraflow.core.cache as cache_mod

    monkeypatch.setattr(cache_mod, "cache", _FakeCache(None))

    # Point the health check at our temp heartbeat file.
    monkeypatch.setattr(WorkerSettings, "health_check_file", str(hb_path), raising=False)

    result = await health_mod.check_worker()

    assert result.name == "worker"
    assert result.status.value == "degraded"
    assert "local heartbeat file is fresh" in result.message.lower()
    assert result.details
    assert result.details.get("local_heartbeat_path") == str(hb_path)
    assert result.details.get("local_age_seconds") is not None


@pytest.mark.asyncio
async def test_check_worker_redis_get_timeout_is_degraded(monkeypatch):
    """Regression: Redis GET should not be allowed to hang the health endpoint."""

    from jiraflow.core import health as health_mod

    class _SlowRedis:
        async def get(self, key: str):
            import asyncio

            await asyncio.sleep(10)
            return None

        async def ttl(self, key: str):
            return -2

    class _SlowCache:
        def __init__(self):
            self.client = _SlowRedis()

    import jiraflow.core.cache as cache_mod

    monkeypatch.setattr(cache_mod, "cache", _SlowCache())

    # The implementation wraps GET in a short asyncio.wait_for timeout.
    result = await health_mod.check_worker()

    assert result.name == "worker"
    assert result.status.value == "degraded"
    assert "no worker heartbeat" in result.message.lower()
