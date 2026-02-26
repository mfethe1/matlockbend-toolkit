# JiraFlow Sprint (2026-02-13 01:45 ET)

## Goal
Make Stripe config validation script more CI-friendly + testable.

## Shipped
- Refactored `check_stripe.py` into a small CLI:
  - `--json` for machine-readable output
  - `--require-mode {live|test}` to fail fast if wrong key mode is used
  - safer standalone execution (auto-adds `./src` to `sys.path`)
- Added reusable library module: `src/jiraflow/utils/stripe_config_check.py`
  - env parsing, missing-key detection, key prefix warnings, mode detection
  - Stripe API validation via lightweight `stripe.Account.retrieve()`
- Added unit tests with Stripe API call mocked:
  - `tests/test_stripe_config_check.py`

## Tests
- `uv run pytest -q tests/test_stripe_config_check.py`

## Commit
- `ec2bf2c` — Add reusable Stripe config checker + CI-friendly output

## Notes
This improves deploy/debug workflow by making Stripe env validation script usable in CI logs and as a reusable internal utility.
