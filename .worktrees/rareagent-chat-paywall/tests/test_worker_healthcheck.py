import pytest
from unittest.mock import AsyncMock


@pytest.mark.asyncio
async def test_worker_healthcheck_sets_heartbeat_key():
    from jiraflow.worker.settings import WorkerSettings

    mock_cache = AsyncMock()
    mock_cache.client = AsyncMock()

    ctx = {"cache": mock_cache}

    await WorkerSettings.on_health_check(ctx)

    # key + payload + TTL set (writes to all health keys)
    assert mock_cache.client.set.await_count == len(WorkerSettings.health_check_keys())

    # Validate first call payload structure + TTL.
    first_call = mock_cache.client.set.await_args_list[0]
    args, kwargs = first_call.args, first_call.kwargs
    assert args[0] in WorkerSettings.health_check_keys()
    assert isinstance(args[1], (bytes, bytearray))

    # Payload should be JSON with a timestamp for debugging.
    import json

    payload = json.loads(args[1].decode("utf-8"))
    assert "ts" in payload
    assert "host" in payload
    assert "pid" in payload
    assert payload["queue"] == WorkerSettings.queue_name

    assert "ex" in kwargs
    assert kwargs["ex"] >= WorkerSettings.health_check_interval


@pytest.mark.asyncio
async def test_worker_healthcheck_does_not_raise_on_redis_errors():
    """Regression: heartbeat writes should be best-effort.

    If Redis blips during the periodic health_check hook, we should log and
    continue rather than crashing the worker loop (which causes a sustained
    missing-heartbeat outage).
    """

    from jiraflow.worker.settings import WorkerSettings

    mock_cache = AsyncMock()
    mock_cache.client = AsyncMock()

    # First write fails, second write succeeds.
    mock_cache.client.set.side_effect = [RuntimeError("redis down"), None]

    ctx = {"cache": mock_cache}

    await WorkerSettings.on_health_check(ctx)

    assert mock_cache.client.set.await_count == len(WorkerSettings.health_check_keys())


@pytest.mark.asyncio
async def test_worker_healthcheck_writes_local_heartbeat_file(tmp_path, monkeypatch):
    """The worker should always emit a local heartbeat file (best-effort).

    This is an additional robustness signal used for debugging when Redis is
    flaky/unavailable.
    """

    from jiraflow.worker.settings import WorkerSettings

    hb_file = tmp_path / "jiraflow_worker_heartbeat"
    monkeypatch.setattr(WorkerSettings, "health_check_file", str(hb_file))

    mock_cache = AsyncMock()
    mock_cache.client = AsyncMock()

    ctx = {"cache": mock_cache}

    await WorkerSettings.on_health_check(ctx)

    assert hb_file.exists()
    ts = hb_file.read_text().strip()
    # on_health_check uses an explicit Z suffix.
    assert ts.endswith("Z")


@pytest.mark.asyncio
async def test_worker_healthcheck_file_write_failures_do_not_raise(tmp_path, monkeypatch):
    """Regression: local heartbeat is best-effort and must not crash the hook."""

    from jiraflow.worker.settings import WorkerSettings

    # Point the heartbeat file at a directory, so open(..., 'w') fails.
    bad_path = tmp_path / "hb_dir"
    bad_path.mkdir()
    monkeypatch.setattr(WorkerSettings, "health_check_file", str(bad_path))

    mock_cache = AsyncMock()
    mock_cache.client = AsyncMock()

    ctx = {"cache": mock_cache}

    await WorkerSettings.on_health_check(ctx)

    # Redis writes still attempted
    assert mock_cache.client.set.await_count == len(WorkerSettings.health_check_keys())
