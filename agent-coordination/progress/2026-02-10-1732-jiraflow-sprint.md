# JiraFlow 15-min sprint (2026-02-10 17:32 ET)

## Goal
Make billing plan overrides actually reflect `BillingSettings` limits/prices at runtime.

## Change shipped
- Updated `apply_plan_overrides()` to:
  - Apply Starter/Pro/Team ticket + repo limit overrides from `BillingSettings`.
  - Use `is not None` checks for numeric overrides (safer if ever set to 0).
  - Keep Stripe price-id overrides intact.

## Tests
- Ran: `uv run pytest -q tests/billing`
- Result: **250 passed**, **6 errors** (pre-existing: `fixture 'mocker' not found` in `tests/billing/test_promotions.py` — missing pytest-mock plugin).

## Commit
- `e2074a3` — `billing: apply plan limit overrides from BillingSettings`

## Notes / next
- Push blocked: `origin` (EDrive repo) has newer commits; `git pull --rebase` hit conflict in `tests/core/test_config_allowed_origins.py` (commit `43c91e0`). I aborted the rebase to keep the sprint change isolated.
- Next step to ship: re-run `git pull --rebase`, resolve that conflict, then `git push` (this will trigger Railway deploy).
- If we want `tests/billing/test_promotions.py` to pass locally/CI, add `pytest-mock` (or refactor tests to use `monkeypatch`).
