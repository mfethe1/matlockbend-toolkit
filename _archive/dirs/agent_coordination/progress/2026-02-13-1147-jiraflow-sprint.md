# JiraFlow 15-minute sprint — 2026-02-13 11:47 ET

## Goal
Unblock/standardize running the test suite locally (dev deps + `mocker` fixture).

## Changes shipped
- Added `pytest-mock` to dev dependencies (`pyproject.toml`) so `mocker` fixture is available.
- Added `./scripts/test.sh` which runs `uv sync --dev` then `uv run pytest`.
- Updated README to recommend `./scripts/test.sh`.
- Updated `uv.lock`.

## Verification
- `uv run pytest -q tests/billing/test_promotions.py::TestStripeIntegration::test_create_stripe_coupon_percent`

## Commit
- `1095159` — `test: add pytest-mock + uv test script`
