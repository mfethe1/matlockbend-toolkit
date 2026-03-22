"""Tests for worker health check local-heartbeat fallback.

These tests ensure that when Redis is temporarily unavailable (or the worker
heartbeat key is missing), the health check can still surface useful debug
signal from the worker's local heartbeat file.

This prevents false "worker missing" alerts during brief Redis outages.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest


class _FakeRedis:
    def __init__(self):
        self._data: dict[str, bytes] = {}
        self._ttl: dict[str, int] = {}

    async def get(self, key: str):  # pragma: no cover
        return self._data.get(key)

    async def ttl(self, key: str):  # pragma: no cover
        # Return -2 like Redis when key is missing.
        return self._ttl.get(key, -2)


@pytest.mark.asyncio
async def test_check_worker_uses_local_heartbeat_when_redis_missing(tmp_path: Path, monkeypatch):
    """If Redis has no heartbeat key, but the local heartbeat file is fresh,
    `check_worker` should return a degraded (not unhealthy) result with details.
    """

    from jiraflow.core.cache import cache
    from jiraflow.core.health import HealthStatus, check_worker
    from jiraflow.worker import settings as worker_settings

    # Write a fresh local heartbeat timestamp.
    hb_path = tmp_path / "worker_heartbeat"
    hb_ts = datetime.now(UTC).isoformat().replace("+00:00", "Z")
    hb_path.write_text(hb_ts)

    # Ensure check_worker sees our file.
    monkeypatch.setattr(worker_settings.WorkerSettings, "health_check_file", str(hb_path), raising=False)
    monkeypatch.setattr(worker_settings.WorkerSettings, "health_check_interval", 30, raising=False)

    # Provide a fake Redis client to avoid needing a real Redis instance.
    fake_redis = _FakeRedis()
    monkeypatch.setattr(cache, "_client", fake_redis, raising=False)

    result = await check_worker()

    assert result.status == HealthStatus.DEGRADED
    assert "local heartbeat file" in result.message.lower()
    assert result.details
    assert result.details.get("local_heartbeat_path") == str(hb_path)
    assert result.details.get("local_heartbeat_ts") == hb_ts
