# JiraFlow 15-min Sprint — 2026-02-15 01:45 (ET)

## Goal
Prevent webhook health check responses from being cached by proxies/CDNs (uptime monitors + reliability).

## Change shipped
- Added `Cache-Control: no-store, max-age=0` header to `/api/v1/webhooks/health`.
- Updated/extended existing test to assert the header.

## Tests
- `uv run pytest -q tests/api/test_webhooks.py::TestWebhookHealth::test_webhook_health_check`

## Commit
- `d961feb` — Add no-store cache header to webhooks health endpoint
