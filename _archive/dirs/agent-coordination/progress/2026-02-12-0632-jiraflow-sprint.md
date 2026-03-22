# JiraFlow 15-minute sprint — 2026-02-12 06:32 ET

## Goal
Harden billing plan overrides so config/env values passed as strings don’t silently break Stripe pricing/limits.

## Change shipped
- Added best-effort numeric coercion (`_to_int`) in `apply_plan_overrides()` so monthly prices + limits accept numeric strings (and ignore invalid/bool inputs).
- Added unit test coverage for numeric-string overrides.

## Files changed
- `src/jiraflow/billing/models.py`
- `tests/billing/test_plan_overrides.py`

## Tests
- `uv run pytest -q tests/billing/test_plan_overrides.py`

## Commit
- `4316fd2 billing: coerce numeric string overrides for plans`
