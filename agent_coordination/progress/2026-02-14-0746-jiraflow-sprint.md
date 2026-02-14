# JiraFlow 15-minute sprint (2026-02-14 07:46 ET)

## Goal
Fix a false-healthy case in the worker heartbeat health check so monitoring flags a wedged ARQ worker sooner.

## Change shipped
- Tightened `check_worker()` staleness threshold logic:
  - `max_age` is now capped at `min(ttl_seconds * stale_factor, interval * 3)`
  - heartbeat is considered stale when `age_seconds >= max_age` (previously `>`)

This aligns behavior with our intended semantics: TTL can be generous (avoid flapping), but staleness should trip quickly (~3 missed intervals).

## Tests
- `uv run pytest tests/core/test_health_worker.py`

## Commit
- `dda619d` — Tighten worker heartbeat staleness threshold
