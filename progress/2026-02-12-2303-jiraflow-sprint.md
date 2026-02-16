# JiraFlow 15-min sprint — 2026-02-12 23:03 (America/Indianapolis)

## Goal
Add missing test coverage for the subscription expiry soft-check so regressions don’t silently remove the warning signal.

## Changes shipped
- Added unit tests for `check_subscription_expiry` (warns when `current_period_end` is in the past; no warn when unset)
- Updated existing gating test imports accordingly

## Commands
- `uv run pytest -q tests/billing/test_gating.py tests/billing/test_gating_expiry.py`

## Results
- ✅ 37 tests passed

## Commit
- `3b9cda3` — `test(billing): cover subscription expiry soft-check`

## Notes / next quick win
- If we want stronger observability, we could route this warning into a metric/counter so it can be surfaced on the dashboard.
