# 2026-02-14 16:54 — JiraFlow — 15m Sprint

## Goal
Quick win to improve JiraFlow reliability + testability:
- Fix broken ARQ RedisSettings configuration (tests failing due to arq 0.26 API change)
- Add missing unit test coverage for worker health check’s local heartbeat fallback

## Changes Shipped
1) **Fix ARQ RedisSettings kwargs (arq>=0.26)**
- File: `src/jiraflow/worker/settings.py`
- Replaced deprecated/unsupported kwargs:
  - Removed: `socket_timeout`, `socket_connect_timeout`
  - Added: `conn_timeout=5`
- Result: `WorkerSettings` imports cleanly under arq 0.26.3 (unblocks pytest)

2) **Add test: Redis miss + fresh local heartbeat file**
- File: `tests/core/test_health_worker.py`
- New test: `test_check_worker_missing_redis_but_fresh_local_file`
  - Verifies degraded-but-informative status when Redis key is missing but `/tmp/...` heartbeat file is fresh

## Test Run
- `uv run pytest -q tests/core/test_health_worker.py`
- Result: **6 passed**

## Commit
- `0e82b6c` — `Fix arq RedisSettings kwargs + test local worker heartbeat fallback`

## Impact
- Restores CI/local testability for worker modules on arq 0.26.x
- Improves confidence in worker heartbeat diagnostics used by `/api/v1/health/worker`
