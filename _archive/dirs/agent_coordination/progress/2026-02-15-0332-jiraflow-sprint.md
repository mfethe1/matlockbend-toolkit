# JiraFlow — 15m Sprint (2026-02-15 03:32 AM EST)

## Goal
Reduce risk of Redis heartbeat key collisions / surprises by normalizing the `environment` name used in worker heartbeat keys.

## Change shipped
- **Sanitize env names** used in `WorkerSettings.health_check_keys()`:
  - lowercase
  - trim
  - replace any non `[a-z0-9_-]` run with `_`
  - fallback to `unknown`
- Added regression test covering weird env strings (e.g. `"Production !!! "` → `production`).

## Why it matters
Heartbeat keys are used for worker health monitoring. If env names include spaces/punctuation (or come from misconfigured config), we can end up writing to unexpected Redis keys and falsely report missing/degraded workers.

## Tests
- `uv run pytest -q tests/worker/test_worker_settings.py::test_health_check_keys_sanitize_environment_name`

## Commit
- `fee0ec0` — `worker: sanitize env name for heartbeat redis key`
