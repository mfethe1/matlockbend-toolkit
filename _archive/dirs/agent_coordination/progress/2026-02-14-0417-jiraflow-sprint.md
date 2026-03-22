# JiraFlow 15-min sprint (Worker heartbeat debugging)

**When:** 2026-02-14 04:15 ET

## Goal
Ship a concrete ops/debugging improvement for the recurring "worker heartbeat missing" issue.

## Change shipped
- Added `scripts/check_worker_heartbeat.py`
  - Connects to Redis using JiraFlow settings (same as API/worker)
  - Checks both env-scoped and legacy heartbeat keys (from `WorkerSettings.health_check_keys()`)
  - Prints key presence, TTL, and decoded JSON payload (ts/host/pid/queue)

## How to use
From repo root:

```bash
python3 scripts/check_worker_heartbeat.py
python3 scripts/check_worker_heartbeat.py --raw
```

## Verification
- `python3 -m py_compile scripts/check_worker_heartbeat.py`

## Commit
- `7f37780` — Add script to inspect worker heartbeat keys in Redis
