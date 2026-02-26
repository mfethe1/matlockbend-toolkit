# 2026-02-13 10:45 — JiraFlow 15-min sprint

## Goal
Make local dev/test workflow more reliable + unblock contributors from the common failure mode where `pytest` uses system Python and is missing dev deps.

## Changes shipped
- Cleaned `README.md` (removed stray NUL/binary trailer + stale `Built:` line).
- Added `uv`-based quick dev/test instructions to `README.md`.
- Added `scripts/test.sh` helper that runs the test suite via `uv run pytest` (and errors clearly if `uv` isn’t installed).

## Verification
- Ran `./scripts/test.sh -q` (suite executes; current baseline still reports existing failures/errors unrelated to this change):
  - `3 failed, 1155 passed, 447 skipped, 32 errors` (~46s)

## Commit
- `7b53b08 docs: add uv-based test instructions and helper script`

## Notes / next
- Follow-up opportunity: fix the failing workflow/promotion/config tests (likely require service mocks/fixtures for FastAPI deps + Stripe). This sprint intentionally focused on the dev-experience unblock.
