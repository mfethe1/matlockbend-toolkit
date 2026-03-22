# JiraFlow Sprint — 2026-02-14 06:45 ET

## Goal
Reduce false "worker heartbeat missing" alerts right after worker boot/deploy by ensuring the ARQ worker emits its Redis heartbeat immediately.

## Change
- Updated ARQ cron configuration to run `health_check` **at startup** (`run_at_startup=True`).
  - File: `src/jiraflow/worker/settings.py`

## Why
Even with a healthy worker, external monitoring can briefly report missing heartbeat during the first interval window after a deploy/boot. Emitting at startup tightens observability and reduces alert noise.

## Tests
- `./.venv/bin/python -m pytest -q tests/core/test_health_worker.py`

## Commit
- `db00ca9` — `worker: run ARQ health_check at startup for faster heartbeat`
