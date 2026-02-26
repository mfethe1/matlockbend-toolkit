# JiraFlow 15-min Sprint — 2026-02-14 22:30 (America/Indianapolis)

## Goal
Make the worker heartbeat monitor script more useful for external uptime monitors by allowing an explicit max-staleness threshold.

## Change
- Updated `scripts/check_worker_health.py` to add `--max-age-seconds <N>`.
  - If provided, the script exits `2` when `details.age_seconds > N`.
  - If the response lacks `details.age_seconds`, the script exits `2` (conservative alerting).

## Why it matters
External monitors often want a single numeric SLO ("heartbeat must be <= 120s old") rather than relying on the API’s health status mapping.

## Commands
- `python3 -m py_compile scripts/check_worker_health.py`

## Commit
- `176fec6` — Add max-age threshold option to worker health check script
