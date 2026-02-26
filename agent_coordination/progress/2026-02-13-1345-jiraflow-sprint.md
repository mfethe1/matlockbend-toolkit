# 2026-02-13 13:45 — JiraFlow — 15m Sprint

## Goal
Unblock failing test suite + make BillingSettings ergonomic to instantiate in code/tests.

## Shipped
- Added `pytest-mock` to dev deps (restores `mocker` fixture used in promotions tests).
- Fixed `BillingSettings` init regression by setting `populate_by_name=True` so models with `validation_alias` can still be instantiated via field names (`stripe_secret_key=...`).

## Changes
- `src/jiraflow/core/config.py`
  - `BillingSettings.model_config = SettingsConfigDict(..., populate_by_name=True)`
- `pyproject.toml`
  - add `pytest-mock` to both `[project.optional-dependencies].dev` and `[dependency-groups].dev`
- `uv.lock` updated

## Tests
Ran:
- `uv run pytest -q tests/core/test_config_billing_settings.py tests/billing/test_promotions.py`

## Commit
- `3a83a64` — `test: add pytest-mock; allow BillingSettings init by field name`
