# JiraFlow Sprint — 2026-02-10 21:30 (15 min)

## Goal
Add fast, isolated test coverage for revenue-critical billing config behavior: `apply_plan_overrides()` mutates the global `PLANS` table and is driven by env/config.

## Shipped
- Added unit tests covering `apply_plan_overrides()`:
  - Verifies Stripe price IDs are applied for free/starter/pro/team.
  - Verifies monthly price overrides recompute annual price as `monthly * 10`.
  - Verifies limits overrides (tickets/repos) are applied.
  - Includes fixture to snapshot + restore global `PLANS` to keep tests isolated.

## Tests
- Ran: `./.venv/bin/python -m pytest -q tests/billing/test_plan_overrides.py`

## Commit
- `test(billing): cover apply_plan_overrides mutations`

## Notes / Next
- `apply_plan_overrides()` is correct but mutates global state; the new tests make that explicit and protect against regressions.
- Next quick win: add optional annual price override fields in `BillingSettings` (if needed), and extend tests accordingly.
