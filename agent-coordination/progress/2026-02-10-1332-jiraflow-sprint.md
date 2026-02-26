# JiraFlow 15-min sprint — 2026-02-10 13:32 ET

## Goal
Make `ALLOWED_ORIGINS` more operator-friendly by supporting JSON-list env var formats (in addition to comma-separated strings).

## Change shipped
- Updated `Settings.parse_origins` to:
  - Detect JSON-style list strings like `['http://a.com', 'http://b.com']` / `[...]` and parse via `json.loads`
  - Fall back to comma-splitting if JSON decode fails
  - Continue trimming + filtering blank entries
- Added unit test to cover JSON-list env var input.

## Tests
Ran:
- `BILLING_STRIPE_SECRET_KEY=sk_test BILLING_STRIPE_PUBLISHABLE_KEY=pk_test BILLING_STRIPE_WEBHOOK_SECRET=whsec_test uv run pytest tests/core/test_config_allowed_origins.py -q`

## Commit
- `config: support JSON list in ALLOWED_ORIGINS` (34003d1)

## Notes
Pytest required installing missing plugins locally (`pytest-asyncio`, `pytest-cov`) to satisfy repo pytest config.
