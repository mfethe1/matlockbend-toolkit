# JiraFlow — 15-min sprint (2026-02-12 23:45 ET)

## Goal
Add quick, regression-proof coverage for the **X-Request-ID** middleware behavior (echo safe inbound IDs; sanitize unsafe input).

## What shipped
- Added tests covering:
  - Safe inbound `X-Request-ID` is echoed back in response headers
  - Unsafe inbound values (e.g. newline injection) are rejected and replaced with a generated UUID

## Why it matters
Request IDs are foundational for tracing/debugging across services. This locks in behavior and prevents accidental loosening that could reintroduce header/log injection vectors.

## Tests
- `uv run pytest -q tests/api/test_request_id_middleware.py`

## Commit
- `752ad47` — `test(api): cover X-Request-ID middleware echo/sanitize`

## Files
- `tests/api/test_request_id_middleware.py`
