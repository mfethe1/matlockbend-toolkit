# 2026-02-14 23:00 — JiraFlow — 15m Sprint

## Goal
Make the worker heartbeat check script usable in more production setups (where `/health/worker` sits behind an auth proxy / requires headers).

## Change shipped
Updated `scripts/check_worker_health.py` to support authenticated requests:
- `--header 'Name: Value'` (repeatable)
- `--bearer-token` (defaults to env `JIRAFLOW_BEARER_TOKEN`)

This enables cron/CI/monitoring to hit `/health/worker` even when protected.

## Tests / validation
- Syntax check: `python3 -m py_compile scripts/check_worker_health.py`
- Targeted unit test run via uv/pytest:
  - `./scripts/run_tests_uv.sh -q tests/worker/test_worker_heartbeat_settings.py::test_worker_settings_health_check_keys_include_legacy_fallback`

## Commit
- `ops: allow auth headers in worker health check script`
