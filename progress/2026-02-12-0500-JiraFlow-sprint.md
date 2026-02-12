# JiraFlow – 15-minute sprint (2026-02-12 05:00 EST)

## Goal
Small revenue-critical hardening: ensure checkout redirect URL validator explicitly supports common localhost IP variants during local testing.

## Change shipped
- Expanded billing redirect URL tests to allow `http://` redirects for:
  - `localhost`
  - `127.0.0.1`
  - `::1`

Why: billing/checkout flows are frequently tested locally; we already *intend* to allow localhost over plain HTTP, and these are the most common hostnames devs actually use.

## Tests
- `uv run pytest -q tests/test_billing.py::test_validate_public_redirect_url_allows_http_for_localhost`

## Commit
- `68dd6ec` — "Test: allow http redirect URLs for localhost IPs"

## Notes / follow-up
- If we ever change the localhost allowlist in `_validate_public_redirect_url`, this test will fail fast.
