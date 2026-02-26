# JiraFlow 15-min Sprint — 2026-02-13 01:01 (America/Indianapolis)

## Focus
Add coverage to guarantee **request_id** is consistent across:
- response header `X-Request-ID`
- standardized error body (422 validation errors)

This helps customers/support correlate failures with logs using a single ID.

## Changes
- Added test asserting that a 422 `RequestValidationError` response body includes the same `error.request_id` as the inbound/safe `X-Request-ID`.
  - File: `tests/api/test_request_id_middleware.py`

## Test
- `uv run pytest -q tests/api/test_request_id_middleware.py`

## Commit
- `cdbfbdf` — `test(api): ensure request_id included in 422 validation errors`
