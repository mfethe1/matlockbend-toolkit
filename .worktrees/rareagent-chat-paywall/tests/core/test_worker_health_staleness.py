from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest


class _MockRedis:
    def __init__(self, value: bytes, ttl_seconds: int = 120):
        self._value = value
        self._ttl_seconds = ttl_seconds

    async def get(self, key: str) -> bytes | None:  # noqa: ARG002
        return self._value

    async def ttl(self, key: str) -> int:  # noqa: ARG002
        return self._ttl_seconds


@pytest.mark.asyncio
async def test_worker_health_is_not_false_stale(monkeypatch: pytest.MonkeyPatch) -> None:
    """Regression: avoid false 'stale' worker heartbeats.

    Historically we capped worker staleness at ~3x the heartbeat interval, which
    could trigger false 503s during deploy jitter/GC pauses.

    This test simulates a heartbeat ~95s old with:
      interval=30s, ttl_factor=4 => ttl=120s
      stale_factor=0.9 => stale after 108s

    Expected: heartbeat is still HEALTHY (95s < 108s).
    """

    import json

    from jiraflow.core.cache import cache
    from jiraflow.core.health import HealthStatus, check_worker
    from jiraflow.worker.settings import WorkerSettings

    # Arrange: tune settings to a known window.
    monkeypatch.setattr(WorkerSettings, "health_check_interval", 30)
    monkeypatch.setattr(WorkerSettings, "health_check_ttl_factor", 4)
    monkeypatch.setattr(WorkerSettings, "health_check_stale_factor", 0.9)

    ts = (datetime.now(UTC) - timedelta(seconds=95)).isoformat().replace("+00:00", "Z")
    payload = json.dumps({"ts": ts}).encode("utf-8")

    # Patch global cache client to our mock.
    mock = _MockRedis(payload, ttl_seconds=120)
    monkeypatch.setattr(cache, "_client", mock, raising=False)

    # Act
    result = await check_worker()

    # Assert
    assert result.status == HealthStatus.HEALTHY
    assert result.details is not None
    assert result.details.get("age_seconds") is not None
